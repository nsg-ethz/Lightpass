import subprocess, time, datetime, json

#subprocess.call("killall screen",shell=True)
subprocess.call(f"rm ./logs/*",shell=True)

test = "send"
rdma = True



for srv in [f"rank{i}" for i in range(1,9)]:
    for cmd in ["screen",f"ib_{test}_bw","iperf3"]:

        subprocess.call(f"ssh roellinl@{srv} sudo killall {cmd}",shell=True)

current_time = datetime.datetime.now() + datetime.timedelta(seconds=30)
target = f"{current_time.hour-2}:{current_time.minute:02d}:{current_time.second:02d}"
print(target)

flows=[]
phase=4

## needs to be updated with the VM and interface names
server = ["","rank1","rank2","rank3","rank4","rank5","rank6","rank7","rank8"]
interface = ["", "mlx5_0","mlx5_0","mlx5_0","mlx5_0","mlx5_0","mlx5_0","mlx5_0","mlx5_0"]

for iteration in range(0,4):

    for i in range(1,5):
        flows.append({"id":len(flows), "src": 1+(i)%4, "dst": 1+(i+1)%4, "start": 5 + iteration*phase, "duration": phase//2-1, "bidi": False})

    for i in range(1,5):
        flows.append({"id":len(flows), "src": 5+(i)%4,"dst": 5+(i+1)%4,"start": 5 + iteration*phase, "duration": phase//2-1,"bidi": False})

for iteration in range(0,4):

    for i in range(1,5):
        print(i,i+4)
        flows.append({"id":len(flows), "src": i,"dst": i+4,"start": 5 + phase/2 + iteration*phase, "duration": phase//2-1,"bidi": False})
        flows.append({"id":len(flows), "src": i+4,"dst": i,"start": 5 + phase/2 + iteration*phase, "duration": phase//2-1,"bidi": False})


#print(flows)
for i in range(1,9):
    client_flows = []
    server_flows = []

    for flow in flows:
        if flow["src"] == i:
            client_flows.append(flow)
        if flow["dst"] == i:
            server_flows.append(flow)
    out = json.dumps(client_flows).replace('"','\\"')
    subprocess.call(f'ssh roellinl@{server[i]} "echo \'{out}\' > client_{i}.json "',shell=True)
    out = json.dumps(server_flows).replace('"','\\"')
    subprocess.call(f'ssh roellinl@{server[i]} "echo  \'{out}\' > server_{i}.json "',shell=True)

for i in range(1,9):
    subprocess.call(f'ssh roellinl@{server[i]} "python3 traffic.py client_{i}.json server_{i}.json {target} {test} {"--rdma" if rdma else ""}"',shell=True)

time.sleep(55)


def read_output(lines):
    bw = 0
    if rdma:
        for i,line in enumerate(lines):
            if "BW average" in line:
                #print(lines[i+1].split())
                bw = lines[i+1].split()[3]
    else:
        if len(lines)>3:
            if len(lines[-3].split()) >= 6 and "SUM" in lines[-3]:
                bw = lines[-3].split()[5]
    return bw

time.sleep(1)

for i in range(1,9):
    subprocess.call(f'ssh roellinl@{server[i]} "sudo chown roellinl ./logs/*"',shell=True)

time.sleep(1)

for i in range(1,9):
    subprocess.call(f'scp roellinl@{server[i]}:~/logs/*  ./logs/',shell=True, stderr=subprocess.DEVNULL,stdout=subprocess.DEVNULL)

average = []

for i, flow in enumerate(flows):
    src = flow["src"]
    dst = flow["dst"]
    with open(f"./logs/send_{i}") as f:
        with open(f"./logs/recv_{i}") as f_recv:
            bw = read_output(f.readlines())
            bw_recv = read_output(f_recv.readlines())
            if rdma:
                average.append(float(bw_recv))
            else:
                average.append(float(bw))
            print(f"Flow: {i}, Start: {flow['start']} \t Source: {src}, Dest: {dst}, Bandwidth: {bw},{bw_recv}")

half = len(average)//2
print(f"First 8 flows {sum(average[0:half])/half}")
print(f"Second 8 flows {sum(average[half:])/half}")
print(f"All flows {sum(average)}")
