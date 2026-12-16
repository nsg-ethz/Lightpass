import sys
import random
import math
import numpy as np



scenario = str(sys.argv[1])
latest_time = 0.5

random.seed(1)

server_per_rack = int(sys.argv[2])
rack_per_pod = 8
pod_num = 8
nserver = server_per_rack * rack_per_pod * pod_num
nrack = rack_per_pod*pod_num
base_BW = int(sys.argv[3])*1e9
ratio = int(sys.argv[3])//100
path = sys.argv[4]
if len(sys.argv) > 5:
    traffic_time = float(sys.argv[5])
if len(sys.argv) > 6:
    no_flows = int(sys.argv[6])

flows = []


if scenario == "shuffle":

    for i in range(0,nserver):

        src = i

        for j in range(8):
                flow_id = len(flows)
                dst = (i+(j*2+1)*server_per_rack)%nserver
                flow_size = random.uniform(10**4,12*10**5)*ratio
                start_time = random.uniform(0,latest_time*0.1)
                flows.append((flow_id, start_time, src, dst, flow_size))
                #flows.append((flow_id+1, start_time, dst, src, flow_size))

elif scenario == "stride":

    for i in range(0,nserver):

        src = i
        dst = (i+(server_per_rack+1))%nserver
        for j in range(10):
            flow_id = len(flows)
            flow_size = random.uniform(10**4,1*10**6)*ratio
            start_time = random.uniform(0,latest_time*0.1)
            flows.append((flow_id, start_time, src, dst, flow_size))


elif scenario == "fast":

    cycles = int(4*(0.8/traffic_time))
    latest_time = cycles * traffic_time

    for time in range(0, cycles):
        for i in range(0, nserver):
            for j in range(0,server_per_rack*2-1,4):
                for k in range(1):
                    src = i
                    if time % 2 == 0:
                        dst = (i+server_per_rack*(j+1)+1)%nserver
                    else:
                        dst = ((i//server_per_rack)*server_per_rack+(i+j+1)%server_per_rack)%nserver
                        if src == dst:
                            continue
                    flow_id = len(flows)
                    flow_size = 3*10**6 * traffic_time * ratio / 8
                    start_time = time * traffic_time + random.uniform(0,0.2) * traffic_time
                    flows.append((flow_id, start_time, src, dst, flow_size))


elif scenario == "flows":

    for i in range(0, nserver//2):
        sources = list(range(nserver))
        random.shuffle(sources)
        for j in range(no_flows):
            src = sources[i*2]
            dst = sources[(i*2+j+1)%nserver]
            if src == dst:
                continue

            flow_size = random.uniform(10*10**6/no_flows,70*10**6/no_flows)
            flows.append((len(flows), random.uniform(0,0.1), src, dst, flow_size))
            flows.append((len(flows), random.uniform(0,0.1), dst, src, flow_size))

    """flows = []
    for i in range(0, nserver):
        for j in range(no_flows):
            src = i
            dst = int(i+1+j*(server_per_rack/no_flows)) %nserver
            if src == dst:
                continue
            flow_size = random.uniform(1*10**7/no_flows,7*10**7/no_flows)
            flows.append((len(flows), random.uniform(0,0.1), src, dst, flow_size))"""


elif scenario == "ml_ring":
    latest_time = 1.5
    group_size = 16
    for time in range(0,3):
            sources = list(range(nserver))
            random.shuffle(sources)

            for i in range(0,nserver,group_size):
                flow_size = random.choice([8,16]) * 10**5 * ratio
                for j in range(group_size):
                    src = sources[i+j%group_size]
                    dst = sources[i+(j+1)%group_size]
                    for k in range(4):
                        flow_id = len(flows)
                        start_time = time * 0.5 + random.uniform(0,0.1)
                        flows.append((flow_id, start_time, src, dst, flow_size))

elif scenario == "ml_tree":
    latest_time = 1.5
    group_size = 16
    for time in range(0,3):
            sources = list(range(nserver))
            random.shuffle(sources)

            for i in range(0,nserver,group_size):
                flow_size = random.choice([4,8]) * 10**5 * ratio
                level_size = group_size
                offset = 0
                start_time = time * 0.5 + random.uniform(0,0.01)

                while level_size > 1:
                    level_size = level_size // 2
                    for j in range(level_size):
                        src = sources[i + offset + j]
                        dst = sources[i + offset + level_size + j//2]
                        for k in range(4):
                            flow_id = len(flows)
                            flows.append((flow_id, start_time, src, dst, flow_size))
                            flow_id += 1
                            flows.append((flow_id, start_time + 0.25 , dst, src, flow_size))
                    offset += level_size


output = []
total_traffic = 0
flows = sorted(flows,key=lambda x: x[1])

for flow in flows:
    output.append(f"({int(flow[1]*10**6)},{flow[2]+96},{flow[3]+96},{int(flow[4])});")
    total_traffic += int(flow[4])

bisec = float(nserver)*float(base_BW)
interim = total_traffic*8/bisec
load = interim/(latest_time/1000)

#print(output)
print(load)

with open(path,"w") as f:
    f.write("\n".join(output))