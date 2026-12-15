from lightpass_algo import algo_n, algo_2, no_algo
import pickle
import subprocess

results = {}
iterations = 1000

for testcase in ["2","4","8","Heur. 2","Heur. 4","Heur. 8"]:
       
    results[testcase] = []
    
    if "Heur." in testcase:
        algo = algo_2
        asic = int(testcase.split()[1])
    elif "NoAlgo" in testcase:
        algo = no_algo
        asic = 2
    else:
        algo = algo_n
        asic = int(testcase.split(" ")[0])

    for i in range(50,1,-1):
        step = max(16//asic,1)
        ports = asic*step*i*2
        if ports > 512:
            continue
        print(f"{testcase}, ports {ports}")
        algo(ports,asic,1)
        results[testcase].append((ports, asic, algo(ports,asic,iterations)))

print(results)
with open('algo_results.pickle', 'wb') as f:
    pickle.dump(results, f)




results_rdc = {}

for testcase in ["RDC 2","RDC 4","RDC 8"]:
    results_rdc[testcase] = []
    
    asic = int(testcase.split()[1])

    for i in range(50,1,-1):
        step = max(16//asic,1)
        ports = asic*step*i*2

        if ports > 512:
            continue

        time = []
        for i in range(10):
            out = subprocess.check_output(f"OMP_NUM_THREADS=1 ./phoenix/phoenix_hc_multiocs --ocs 1 --rack {asic} --server {ports//asic}",shell=True, text=True).split()
            for i,ele in enumerate(out):
                if ele == "elapsed_seconds:":
                    time.append(float(out[i+1]) * 10**9)
                    break

        results_rdc[testcase].append((ports, asic, (sum(time)/len(time),0)))

print(results_rdc)

with open('algo_results_rdc.pickle', 'wb') as f:
    pickle.dump(results_rdc, f)

