import scipy
import numpy as np
import time, sys
from fast_matching import fast_matching


def main():
    ports = int(sys.argv[1])
    asic = int(sys.argv[2])
    iterations = int(sys.argv[3])
    algorithm = sys.argv[4]
    if algorithm == "algo_n":
        algo_n(ports,asic,iterations,verbose=True)
    else:
        algo_2(ports,asic,iterations,verbose=True)


def generate_TM(ports,asic,iterations):
    np.random.seed(1000)
    TM_list = []
    for i in range(iterations):
        TM_list.append(np.random.randint(1000000,size=(ports,asic)))

    return TM_list

def phoenix_vector(TM,ports, asic):
    TM = np.repeat(TM,ports/asic).reshape((ports,ports))
    out = ""
    for i in range(ports):
        for j in range(ports):
            out += "{" + f"{i},{j},{TM[i,j]}" + "},"
            if (i*ports + j+1) % 10000 == 0:
                out += "\n"
    with open("./test.txt","w") as f:
        f.write(out)

def no_algo(ports,asic,iterations,verbose=False):
    port_per_asic = ports // asic
    TM_list = generate_TM(ports,asic,iterations)
    mappings = []
    for k in range(iterations):
        mappings.append([(int(i),int(i//port_per_asic)) for i in range(ports)])
    return 0, calculate_interasic(TM_list,mappings)
    

def algo_n(ports,asic,iterations,verbose=False):
    port_per_asic = ports // asic
    TM_list = generate_TM(ports,asic,iterations)
    mappings = []
    cost_matrix = []
    phoenix_vector(TM_list[0], ports,asic)
    for TM in TM_list:
        cost_matrix.append(np.repeat(-TM,ports/asic).reshape((ports,ports)))
    start = time.time_ns()

    for i in range(iterations):
        row, col = scipy.optimize.linear_sum_assignment(cost_matrix[i])
        mappings.append((row,col))
    end = time.time_ns()
    
    mapping_processed = []
    for row,col in mappings:
        mapping_processed.append([(int(row[i]), int(col[i]//port_per_asic)) for i in range(len(row))])

    if verbose:
        print("Scipy Algorithm")
        print(mapping_processed[-1])
        print(f"Ports: {ports}")
        print(f"# of ASICs: {asic}")
        print(f"# Iterations: {iterations}")
        print(f"Total time: {end-start:.2f}s")
        print(f"time per iteration: {(end-start)/(iterations*10**3):.2f}us")
    return (end-start)/iterations, calculate_interasic(TM_list,mapping_processed)

def algo_2(ports,asic,iterations,verbose=False):
    port_per_asic = ports // asic
    mappings = []
    TM_list = generate_TM(ports,asic,iterations)

    new_TM = []
    for TM in TM_list:
        TM = TM.flatten()
        new_TM.append(np.empty((ports*asic),dtype=np.int32))

        for i, element in enumerate(TM):
            new_TM[-1][i] = element
            update = 0
            for j in range(asic):
                if (i//asic)*asic + j == i:
                    continue
                update += TM[(i//asic)*asic + j]
            new_TM[-1][i] = element - update

    start = time.time_ns()
    #sort = []
    for i in range(iterations):
        #start_sort = time.time_ns()
        TM_sort = np.argsort(-new_TM[i],kind="quicksort").astype(np.int32)
        #end_sort = time.time_ns()
        #sort.append(end_sort-start_sort)
        mappings.append(fast_matching(TM_sort,ports,asic,port_per_asic))
        
    end = time.time_ns()
    #print(f"Sort %: {sum(sort)/len(sort)/((end-start)/iterations)*100}")
    mapping_processed = []
    for mapping in mappings:
        mapping_processed.append([(int(i),int(ele)) for i,ele in enumerate(mapping)])

    if verbose:
        print(sorted(mapping_processed[-1],key=lambda x: x[0]))
        print(f"Ports: {ports}")
        print(f"# of ASICs: {asic}")
        print(f"# Iterations: {iterations}")
        print(f"Total time: {end-start:.2f}s")
        print(f"time per iteration: {(end-start)/(iterations*10**3):.2f}us")
    return (end-start)/iterations, calculate_interasic(TM_list,mapping_processed)


def calculate_interasic(TM_list,matchings):
    sum_inter = 0
    maximum = 0
    for k, TM in enumerate(TM_list):
        mapping = matchings[k]
        total = sum(sum(TM))
        inside = 0
        for port,asic in mapping:
            inside += TM[port][asic]
        if total-inside > maximum:
            maximum = total-inside
    return maximum


if __name__ == "__main__":
    main()
