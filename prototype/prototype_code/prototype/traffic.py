import argparse, subprocess, json

parser = argparse.ArgumentParser(prog='PROG')

parser.add_argument("client", type=str)
parser.add_argument("server", type=str)
parser.add_argument("time", type=str)
parser.add_argument('test', type=str)
parser.add_argument('--rdma', action='store_true')
args = parser.parse_args()

rdma = args.rdma
test = args.test
client = args.client
server = args.server
time = args.time

flows_client = json.load(open(client))
flows_server = json.load(open(server))

server = ["","rank1","rank2","rank3","rank4","rank5","rank6","rank7","rank8"]
interface = ["", "mlx5_0","mlx5_0","mlx5_0","mlx5_0","mlx5_0","mlx5_0","mlx5_0","mlx5_0"]

subprocess.call("sudo rm ./logs/*",shell=True)

for i, flow in enumerate(flows_client):
    flowid = flow["id"]
    src = flow["src"]
    dst = flow["dst"]
    start = flow["start"]
    dur = flow["duration"]
    bidi = flow["bidi"]
    if rdma:
        subprocess.call(f'screen -S flow_{flowid} -L -Logfile ./logs/send_{flowid} -dm bash -c "sleep $(echo "$(date -d "{time}" +%s.%N) - $(date +%s.%N)+{round(start)}"|bc) && sudo ib_{test}_bw -d {interface[src]} -i 1 -D {dur} -F --report_gbits -p {18000+flowid} -m 4096 -N {"-b" if bidi else ""} -n 20000 -t 2048 -r 16384 -q 5 10.0.0.{dst} && sleep 5 "',shell=True)
    else:
        subprocess.call(f'screen -S flow_{flowid} -L -Logfile ./logs/send_{flowid} -dm bash -c "sleep $(echo "$(date -d "{time}" +%s.%N) - $(date +%s.%N)+{round(start)}"|bc) && sudo iperf3 -c 10.0.0.{dst} -p {18000+flowid} -t {dur} -P 8 -w 1M -Z && sleep 5"',shell=True)

for i, flow in enumerate(flows_server):
    flowid = flow["id"]
    src = flow["src"]
    dst = flow["dst"]
    start = flow["start"]
    dur = flow["duration"]
    bidi = flow["bidi"]
    if rdma:
        subprocess.call(f'screen -S server_{flowid} -L -Logfile ./logs/recv_{flowid} -dm bash -c "sleep $(echo "$(date -d "{time}" +%s.%N) - $(date +%s.%N)+{round(start-5)}"|bc) && sudo ib_{test}_bw -d {interface[dst]} -i 1 -D {dur} -F --report_gbits -p {18000+flowid} -m 4096 -N {"-b" if bidi else ""} -n 20000 -t 2048 -r 16384 -q 5 && sleep 5 "', shell=True) 
    else:
        subprocess.call(f'screen -S server_{flowid} -L -Logfile ./logs/recv_{flowid} -dm bash -c "sleep $(echo "$(date -d "{time}" +%s.%N) - $(date +%s.%N)+{round(start-5)}"|bc) && sudo iperf3 -s -p {18000+flowid} && sleep 5"', shell=True)
