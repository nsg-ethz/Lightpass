import sys, time, os, socket

#sys.path.append('/data/bf-sde-9.13.0/install/lib/python3.8/site-packages/')
sys.path.append('/data/bf-sde-9.13.0/install/lib/python3.8/site-packages/tofino/')

sys.path.append('/home/nsg/.local/lib/python3.8/site-packages/')


from bfrt_grpc_helper import BfRtAPI
import numpy as np
import bfrt_grpc.client as gc


filename = sys.argv[1]

Registersize = 256

ports = [128,136,144,152,160,168,176,184]
ports.extend([132,140,148,156,164,172,180,188])

global sock_send
sock_send = [socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for i in range(len(ports))]

address = ("192.168.1.11", 5000)

for i in range(len(ports)):
    sock_send[i].setblocking(False)
    sock_send[i].connect(address)
    sock_send[i].setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 1048576*16)
    

global sock

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
server_address = ("192.168.1.10", 5000)
sock.bind(server_address)

global msg
msg = '\x00\x00\x00\x00\x00\x00'.encode()

recv_buffer = bytearray(256)
send_buffer = bytearray(9)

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
        result[i] = int.from_bytes(recv_buffer[:9][4:-1],"big")
    return result




#grpc_addr = 'localhost:50052'
#client_id = 2
#dev_id = 0
#interface = gc.ClientInterface(grpc_addr, client_id=client_id,
#                device_id=dev_id, notifications=None)

#bfrt_info = interface.bfrt_info_get()
#print(bfrt_info.table_get("$PORT_STAT"))

time.sleep(1)

prev = {}
now = {}

for port in ports:
    prev[port] = 0
    now[port] = 0

#interface = BfRtAPI()
#print(interface.entry_get("$PORT_STAT",keys=[("$DEV_PORT",port)]))

dirname = os.path.dirname(__file__)

start_time = time.time_ns()

with open(f"{dirname}/logs/log_{filename}.csv","w") as f:
    while (time.time_ns()-start_time) < 80*10**9:
        start = time.time_ns()
        result = get_TM(ports)
        for i, port in enumerate(ports):
            now[port] = result[i]
        total_time = time.time_ns()-start
        if total_time > 100*10**5:
            print("skip")
            continue
        time.sleep(0.01-total_time/10**9)
        thrp_sum = 0
        for key in now.keys():
            now[key] = now[key]*8/(100*10**5)
            thrp_sum += now[key]
        print([now[key] for key in now.keys()])
        f.write(f"{time.time()},{now}\n")

