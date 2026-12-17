import subprocess, time

for i in range(1,9):
    if i%2 == 0:
        interface="enp9s0np1"
    else:
        interface="enp9s0np0"

    subprocess.call(f"ssh rank{i} 'sudo tc qdisc del dev {interface} root handle 1: htb default 1 offload'",shell=True)
    subprocess.call(f"ssh rank{i} 'sudo ethtool -K {interface} hw-tc-offload off'",shell=True)
