import subprocess, time


subprocess.call(f'screen -S tofino6 -L -Logfile ./tofino6 -dm bash -c "ssh nsg@tofino6 python3 lightpass-prototype/tofino6/extract.py normal"',shell=True)

time.sleep(5)

subprocess.call(f'screen -S test -L -Logfile ./perflog -dm bash -c "python3 test.py"',shell=True)

time.sleep(120)

subprocess.call("killall screen",shell=True)

time.sleep(5)

subprocess.call(f'screen -S tofino6 -L -Logfile ./tofino6 -dm bash -c "ssh nsg@tofino6 python3 lightpass-prototype/tofino6/extract.py lightpass"',shell=True)

subprocess.call(f'screen -S tofino3 -L -Logfile ./tofino3 -dm bash -c "ssh nsg@tofino3 python3 lightpass-prototype/extract.py"',shell=True)

time.sleep(5)

subprocess.call(f'screen -S test -L -Logfile ./perflog -dm bash -c "python3 test.py"',shell=True)

time.sleep(120)

subprocess.call("killall screen",shell=True)


