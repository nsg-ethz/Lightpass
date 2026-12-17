import sys, time, socket
import numpy as np
import gc
import sys
sys.setswitchinterval(0.000001)
print(sys.getswitchinterval())

time.sleep(1)
gc.disable() # Disable automatic collection

#from bfrt_grpc_helper import BfRtAPI
#import bfrt_grpc.client as gc

total_time = []

Registersize = 256

ports = [128,136,144,152,160,168,176,184]
pipelines = 2
ASIC_port = {0:[188,172,148,132], 1:[180,164,156,140]}
ASIC_mapping = {0:[128,136,144,152], 1:[160,168,176,184]}

prev = {}
now = {}

for port in ports:
    prev[port] = 0
    now[port] = 0


global sock_send
sock_send = [socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for i in range(len(ports)*2)]

address = ("192.168.1.11", 5000)

for i in range(len(ports)*2):
    sock_send[i].setblocking(False)
    sock_send[i].connect(address)
    sock_send[i].setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 1048576*16)
    

global sock

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_address = ("192.168.1.10", 5000)
sock.bind(server_address)

global msg
msg = '\x00\x00\x00\x00\x00\x01'.encode()

recv_buffer = bytearray(256)
send_buffer = bytearray(9)

#sys.path.append('/data/bf-sde-9.13.0/install/lib/python3.8/site-packages/')
sys.path.append('/data/bf-sde-9.13.0/install/lib/python3.8/site-packages/tofino/')

sys.path.append('/home/nsg/.local/lib/python3.8/site-packages/')



def get_TM(indizes):
    length = len(indizes)
    result = [0]*length

    for i, ind in enumerate(indizes):
        send_buffer = ind.to_bytes(4, "big") + msg
        #print(send_buffer)
        sock_send[i].send(send_buffer)
    
    for i in range(0,length):
        sock.recv_into(recv_buffer)
        #print(int.from_bytes(recv_buffer[:9][4:-1],"big"))
        key = int.from_bytes(recv_buffer[0:4], "big")
        result[indizes.index(key)] = int.from_bytes(recv_buffer[4:8], "big")
    return result

def set_map(mapping):
    
    for i, map in enumerate(mapping):
        data = int(ASIC_port[map[1]][count[map[1]]]) * 65536 + 2
        #print(map[0],int(ports[map[0]]),ASIC_port[map[1]][count[map[1]]])  
        send_buffer = int(ports[map[0]]).to_bytes(4,"big") + data.to_bytes(6, "big")
        sock_send[i].send(send_buffer)
        count[map[1]] += 1 
        
    
    for i in range(0,len(mapping)):
        sock.recv_into(recv_buffer)

def get_mapping(TM, pipelines=2, ports=8):
    TM = np.array(TM)
    matching = set()
    outport = [0]*pipelines
    argmax_cnt = 0

    for i in range(ports):
        argmax_cnt += pipelines*ports
        max = np.argmax(TM)
        max = [max//pipelines, max%pipelines]
        TM[max[0],:] = -1
        outport[max[1]] += 1
        if outport[max[1]] == ports//pipelines:
            TM[:,max[1]] = -1
        matching.add((max[0],max[1]))
    return matching

start_time = time.time_ns()

verbose=True

while (time.time_ns()-start_time) < 100*10**9:
    start_readTM = time.time_ns()
    TM = np.empty((len(ports),pipelines))
    

    data = get_TM([port for port in ports]+[port+255 for port in ports])
    for i, port in enumerate(ports):
        TM[i,:] = [data[i], data[i+len(ports)]]
    
    #print(TM)
    if TM.sum() == 0:
        verbose=False
    else:
        verbose=True
    
    if verbose:
        print(f"Time to read out TM: {(time.time_ns() - start_readTM)/10**3:.2f}us")
    start_algo = time.time_ns()
    mapping = get_mapping(TM, pipelines=2, ports=len(ports))
    if verbose:

        print(f"Time to get mapping: {(time.time_ns() - start_algo)/10**3:.2f}us")

    count = {0:0, 1:0}
    start_apply = time.time_ns()
    
    
    set_map(mapping)
    
    if verbose:
        print(f"Time to set Mapping: {(time.time_ns() - start_apply)/10**3:.2f}us")
        print(f"Mapping: {sorted(mapping, key=lambda x: x[0])}")
     
        print(f"total time: {(time.time_ns() - start_readTM)/10**3:.2f}us")

    total_time.append((time.time_ns()-start_readTM)/10**9)
    #time.sleep(0.05-total_time[-1])
    #print(0.05-total_time[-1])

print(sum(total_time)/len(total_time)*10**6)
print(np.median(total_time)*10**6)
print(max(total_time)*10**6)
# Run collection manually during a break/idle window
gc.collect()
gc.enable()
