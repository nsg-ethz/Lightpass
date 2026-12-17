import subprocess, time

subprocess.call(f"ssh nsg@tofino3 './run_switch.sh'",shell=True)
subprocess.call(f"ssh nsg@tofino6 './run_switch.sh'",shell=True)

time.sleep(40)

subprocess.call('./run_hosts.sh "killall python3"',shell=True)
subprocess.call('./run_hosts.sh "killall python"',shell=True)

subprocess.call("killall screen",shell=True)




# Start Oversubscription

print("Start Oversubscription")


subprocess.call(f"ssh nsg@tofino6 'source /data/set_sde_9.13.0.sh && $SDE/run_bfshell.sh -b ~/lightpass-prototype/llm_training/reset_bw.py && $SDE/run_bfshell.sh -b ~/lightpass-prototype/tofino6/simple_router_controller.py' > /dev/null",shell=True)
subprocess.call(f"python3 ./reset_bw_host.py",shell=True)

time.sleep(5)


subprocess.call(f'screen -S tofino6 -L -Logfile ./tofino6 -dm bash -c "ssh nsg@tofino6 python3 lightpass-prototype/tofino6/extract.py oversub"',shell=True)

subprocess.call(f'screen -S test -L -Logfile ./perflog -dm bash -c "./launch_jobs.sh"',shell=True)

time.sleep(120)

subprocess.call("killall screen",shell=True)





# Start Baseline

print("Start Baseline")

time.sleep(5)

subprocess.call(f"ssh nsg@tofino6 'source /data/set_sde_9.13.0.sh && $SDE/run_bfshell.sh -b ~/lightpass-prototype/llm_training/reduce_bw.py && $SDE/run_bfshell.sh -b ~/lightpass-prototype/llm_training/add_interASIC.py' > /dev/null",shell=True)

subprocess.call(f"python3 ./reduce_bw_host.py",shell=True)

#subprocess.call(f"ssh nsg@tofino3 'source /data/set_sde_9.13.0.sh && $SDE/run_bfshell.sh -b ~/lightpass-prototype/llm_training/reduce_bw.py' > /dev/null",shell=True)

time.sleep(5)

subprocess.call(f'screen -S tofino6 -L -Logfile ./tofino6 -dm bash -c "ssh nsg@tofino6 python3 lightpass-prototype/tofino6/extract.py baseline"',shell=True)

subprocess.call(f'screen -S test -L -Logfile ./perflog -dm bash -c "./launch_jobs.sh"',shell=True)

time.sleep(120)

subprocess.call("killall screen",shell=True)





# Start Ideal

print("Start Ideal")

time.sleep(5)


subprocess.call(f"ssh nsg@tofino6 'source /data/set_sde_9.13.0.sh && $SDE/run_bfshell.sh -b ~/lightpass-prototype/llm_training/reset_bw.py && $SDE/run_bfshell.sh -b ~/lightpass-prototype/llm_training/add_interASIC.py' > /dev/null",shell=True)

subprocess.call(f"python3 ./reset_bw_host.py",shell=True)

#subprocess.call(f"ssh nsg@tofino3 'source /data/set_sde_9.13.0.sh && $SDE/run_bfshell.sh -b ~/lightpass-prototype/llm_training/reset_bw.py' > /dev/null",shell=True)

time.sleep(5)

subprocess.call(f'screen -S tofino6 -L -Logfile ./tofino6 -dm bash -c "ssh nsg@tofino6 python3 lightpass-prototype/tofino6/extract.py ideal"',shell=True)

subprocess.call(f'screen -S test -L -Logfile ./perflog -dm bash -c "./launch_jobs.sh"',shell=True)

time.sleep(120)

subprocess.call("killall screen",shell=True)





# Start Lightpass

print("Start Lightpass")

time.sleep(5)

subprocess.call(f"ssh nsg@tofino6 'source /data/set_sde_9.13.0.sh && $SDE/run_bfshell.sh -b ~/lightpass-prototype/llm_training/reset_bw.py && $SDE/run_bfshell.sh -b ~/lightpass-prototype/tofino6/simple_router_controller.py' > /dev/null",shell=True)

subprocess.call(f"python3 ./reset_bw_host.py",shell=True)

subprocess.call(f'screen -S tofino3 -L -Logfile ./tofino3 -dm bash -c "ssh nsg@tofino3 python3 lightpass-prototype/extract.py"',shell=True)

time.sleep(5)


subprocess.call(f'screen -S tofino6 -L -Logfile ./tofino6 -dm bash -c "ssh nsg@tofino6 python3 lightpass-prototype/tofino6/extract.py lightpass"',shell=True)

subprocess.call(f'screen -S test -L -Logfile ./perflog -dm bash -c "./launch_jobs.sh"',shell=True)

time.sleep(120)

subprocess.call("killall screen",shell=True)


