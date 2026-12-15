import sys
import random
import math

output_file = sys.argv[1]
scenario = sys.argv[2]
hot_rack_frac = float(sys.argv[3])
traffic_frac = float(sys.argv[4])
flow_num = int(sys.argv[5])
server_per_rack = int(sys.argv[6])

random.seed(1)

base_BW = int(sys.argv[7])*10**9
nrack = int(sys.argv[8])
if len(sys.argv) > 9:
    cust_in_rack = float(sys.argv[9])
nserver = server_per_rack * nrack

total_rack_pair = nrack*(nrack-1)   # not considering intra-rack pair (same rack src and dest)
total_hot = nrack*hot_rack_frac
total_cold = (nrack - total_hot)

frac_hot_cold = float(total_hot)*float(total_cold)/float(total_rack_pair)
frac_cold_hot = frac_hot_cold
frac_cold_cold = float(total_cold)*float(total_cold-1)/float(total_rack_pair)
frac_hot_hot = 1- frac_hot_cold - frac_cold_hot - frac_cold_cold

frac_cold = frac_hot_cold + frac_cold_cold + frac_cold_hot

p_hot_cold = frac_hot_cold / frac_cold
p_cold_hot = frac_cold_hot / frac_cold
p_cold_cold = frac_cold_cold / frac_cold

flows = []


if scenario == "web":
    in_rack = 0.177 
    in_pod = 0.823 
    in_cluster = 0.0

    rack_points = [0.0, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.91, 0.92, 0.93, 0.94, 0.95, 0.96, 0.97, 0.98, 0.99, 1.0]
    rack_traf = [1, 1.7, 2.4, 3.8, 5.8, 9.5, 30, 40, 52, 75, 100, 140, 220, 400, 650, 1000, 10000]

    pod_points = [0.0, 0.4, 0.5, 0.6, 0.7, 0.8, 0.825, 0.9, 0.99, 1.0]
    pod_traf = [1, 1.9, 3.2, 6, 15, 68, 150, 260, 500, 1000]

    cluster_points = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.86, 0.9, 0.99, 1.0]
    cluster_traf = [0, 0.4, 0.5, 0.85, 1.1, 1.2, 1.4, 1.8, 2.1, 3, 4.5, 100, 300]

    arrival_points = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.97, 1.0]
    arrival_data = [0, 22, 37, 230, 690, 1600, 2800, 4000, 6400, 12000, 21000, 40000]

elif scenario == "hadoop":
    in_rack = 0.14 
    in_pod = 0.86
    in_cluster = 0.0

    rack_points = [0.0, 0.04, 0.1, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.96, 1.0]
    rack_traf = [1, 25, 40, 45, 50, 70, 80, 105, 150, 230, 380, 200000]

    pod_points = [0.0, 0.5, 0.9, 0.95, 0.96, 0.98, 1.0]
    pod_traf = [1, 1.5, 2, 10, 600, 1000, 2000]

    cluster_points = [0.0, 0.1, 0.2, 0.6, 0.63, 0.76, 0.78, 0.9, 0.92, 0.96, 0.98, 1.0]
    cluster_traf = [0, 0.3, 0.4, 0.42, 0.58, 0.72, 2.2, 3, 10, 24, 100, 130]

    arrival_points = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.97, 0.99, 1.0]
    arrival_data = [0, 60, 185, 450, 900, 1300, 2150, 4500, 8000, 18500, 47000, 80000, 200000]

elif scenario == "web_custom":
    in_rack = cust_in_rack 
    in_pod = 1-in_rack
    in_cluster = 0.0

    rack_points = [0.0, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.91, 0.92, 0.93, 0.94, 0.95, 0.96, 0.97, 0.98, 0.99, 1.0]
    rack_traf = [1, 1.7, 2.4, 3.8, 5.8, 9.5, 30, 40, 52, 75, 100, 140, 220, 400, 650, 1000, 10000]

    pod_points = [0.0, 0.4, 0.5, 0.6, 0.7, 0.8, 0.825, 0.9, 0.99, 1.0]
    pod_traf = [1, 1.9, 3.2, 6, 15, 68, 150, 260, 500, 1000]

    cluster_points = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.86, 0.9, 0.99, 1.0]
    cluster_traf = [0, 0.4, 0.5, 0.85, 1.1, 1.2, 1.4, 1.8, 2.1, 3, 4.5, 100, 300]

    arrival_points = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.97, 1.0]
    arrival_data = [0, 22, 37, 230, 690, 1600, 2800, 4000, 6400, 12000, 21000, 40000]

elif scenario == "hadoop_custom":
    in_rack = cust_in_rack 
    in_pod = 1-in_rack
    in_cluster = 0.0

    rack_points = [0.0, 0.04, 0.1, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.96, 1.0]
    rack_traf = [1, 25, 40, 45, 50, 70, 80, 105, 150, 230, 380, 200000]

    pod_points = [0.0, 0.5, 0.9, 0.95, 0.96, 0.98, 1.0]
    pod_traf = [1, 1.5, 2, 10, 600, 1000, 2000]

    cluster_points = [0.0, 0.1, 0.2, 0.6, 0.63, 0.76, 0.78, 0.9, 0.92, 0.96, 0.98, 1.0]
    cluster_traf = [0, 0.3, 0.4, 0.42, 0.58, 0.72, 2.2, 3, 10, 24, 100, 130]

    arrival_points = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.97, 0.99, 1.0]
    arrival_data = [0, 60, 185, 450, 900, 1300, 2150, 4500, 8000, 18500, 47000, 80000, 200000]


def sample(x_list, y_list):
  rand = random.random()
  while rand == 0.0:
    rand = random.random()

  more_id = -1
  for i in range(len(x_list)):
    if x_list[i] >= rand:
      more_id = i
      break

  if x_list[more_id] == rand:
    return y_list[more_id]

  if more_id == 1:
    return y_list[more_id]

  less_id = more_id-1

  log_less = math.log10(y_list[less_id])
  log_more = math.log10(y_list[more_id])

  delta_y = log_more - log_less
  delta_x = x_list[more_id] - x_list[less_id]

  micro_x = rand - x_list[less_id]
  micro_y = float(micro_x) * float(delta_y) / float(delta_x)

  value = micro_y + log_less

  return math.pow(10, value)


def diff(list1, list2):
    x = set(list1).union(set(list2))
    y = set(list1).intersection(set(list2))
    return list(x-y)

def rack_pair_db(theta, phi):
    num_hot_rack = int(nrack*theta)
    num_cold_rack = nrack - num_hot_rack

    all_rack = list(range(0,nrack))
    hot_rack = random.sample(range(0, nrack), num_hot_rack)
    cold_rack = diff(all_rack, hot_rack)

    #print (hot_rack)
    #print (cold_rack)

    hot_rack_prob = phi/float(num_hot_rack)
    cold_rack_prob = (1-phi)/float(num_cold_rack)

    rack_pair_prob = [[0 for i in range(nrack)] for j in range(nrack)]
    sum = 0.0
    intra_prob_hot = 0.0
    intra_prob_cold = 0.0
    inter_prob_hot_hot = 0.0
    inter_prob_hot_cold = 0.0
    inter_prob_cold_hot = 0.0
    inter_prob_cold_cold = 0.0

    #creating the joint prob matrix
    for i in range(nrack):
        for j in range(nrack):
            if (i in hot_rack) and (j in hot_rack):
                rack_pair_prob[i][j] = hot_rack_prob*hot_rack_prob
            if (i in hot_rack) and (j in cold_rack):
                rack_pair_prob[i][j] = hot_rack_prob*cold_rack_prob
            if (i in cold_rack) and (j in hot_rack):
                rack_pair_prob[i][j] = cold_rack_prob*hot_rack_prob
            if (i in cold_rack) and (j in cold_rack):
                rack_pair_prob[i][j] = cold_rack_prob*cold_rack_prob
            sum += rack_pair_prob[i][j]

    # normalizing the joint prob matrix
    for i in range(nrack):
        for j in range(nrack):
            rack_pair_prob[i][j] = rack_pair_prob[i][j]/sum

    # distinguising hot and cold rack for intra-rack commn probability        
    for i in range(nrack):
        if i in hot_rack:
            intra_prob_hot += rack_pair_prob[i][i]
        if i in cold_rack:
            intra_prob_cold += rack_pair_prob[i][i]

    sum_intra_prob = intra_prob_hot + intra_prob_cold
    intra_prob = [intra_prob_hot/sum_intra_prob, intra_prob_cold/sum_intra_prob]
    
    # distinguising rack pair type for inter-rack commn probability 
    for i in range(nrack):
        for j in range(nrack):
            if (i != j) and (i in hot_rack) and (j in hot_rack):
                inter_prob_hot_hot += rack_pair_prob[i][j]
            if (i != j) and (i in hot_rack) and (j in cold_rack):
                inter_prob_hot_cold += rack_pair_prob[i][j]
            if (i != j) and (i in cold_rack) and (j in hot_rack):
                inter_prob_cold_hot += rack_pair_prob[i][j]
            if (i != j) and (i in cold_rack) and (j in cold_rack):
                inter_prob_cold_cold += rack_pair_prob[i][j]

    #inter_prob = [inter_prob_hot_hot, inter_prob_hot_cold, inter_prob_cold_hot, inter_prob_cold_cold]
    sum_inter_prob = inter_prob_hot_hot + inter_prob_hot_cold + inter_prob_cold_hot + inter_prob_cold_cold
    inter_prob = [inter_prob_hot_hot/sum_inter_prob, inter_prob_hot_cold/sum_inter_prob, inter_prob_cold_hot/sum_inter_prob, inter_prob_cold_cold/sum_inter_prob]

    return [all_rack, hot_rack, cold_rack, intra_prob, inter_prob]


##### main

[all_rack, hot_rack, cold_rack, intra_prob, inter_prob] = rack_pair_db(hot_rack_frac, traffic_frac)

time = 0.0
total_flow = 0.0

count_hot_size = 0
count_hot_hot = 0
count_hot_cold = 0
count_cold_hot = 0
count_cold_cold = 0
count_in_rack = 0
count_out_rack = 0
flow_size_rack = 0
flow_size_pod = 0

for i in range(100000):
   flow_size_rack += float(sample(rack_points, rack_traf))
   flow_size_pod += float(sample(pod_points, pod_traf))

flow_ratio = flow_size_rack/flow_size_pod
if in_pod == 0:
   adapted_in_rack = 1
else: 
    adapted_in_rack = ((in_rack/in_pod) / flow_ratio) / ((in_rack/in_pod) / flow_ratio + 1)
adapted_in_pod = 1-adapted_in_rack

for flow in range(flow_num):
  location_prob = random.random()

  flow_size = 0.0
  src_server = 0
  dest_server = 0

  arrival_time = sample(arrival_points, arrival_data)/1000

  if (location_prob < adapted_in_rack):
    rand_rack = random.choice(all_rack)
    src_rack = rand_rack
    dest_rack = rand_rack
    if rand_rack in hot_rack:
       count_hot_hot += 1
    else:
       count_cold_cold += 1
    
    src_server = int(random.random()*server_per_rack) + rand_rack*server_per_rack
    dest_server = int(random.random()*server_per_rack) + rand_rack*server_per_rack
    while dest_server == src_server:
      dest_server = int(random.random()*server_per_rack) + rand_rack*server_per_rack

    flow_size = float(sample(rack_points, rack_traf))
    count_in_rack += flow_size
    total_flow += flow_size

  elif (location_prob < (adapted_in_pod + adapted_in_rack)):
    rack_prob = random.random()
    
    if (rack_prob < (1-traffic_frac)):
        toss = random.random()
        if (toss < float(p_hot_cold)):
            src_rack = random.choice(hot_rack)
            dest_rack = random.choice(cold_rack)
            count_hot_cold += 1
        if (toss >= float(p_hot_cold)) and (toss < float(p_hot_cold + p_cold_hot)):
            src_rack = random.choice(cold_rack)
            dest_rack = random.choice(hot_rack)
            count_cold_hot += 1
        if (toss >= float(p_hot_cold + p_cold_hot)) and (toss < 1):
            src_rack = random.choice(cold_rack)
            dest_rack = random.choice(cold_rack)
            count_cold_cold += 1
            while dest_rack == src_rack:
                dest_rack = random.choice(cold_rack)

    if (rack_prob >=(1-traffic_frac)):
        src_rack = random.choice(hot_rack)
        dest_rack = random.choice(hot_rack)
        count_hot_hot += 1
        while dest_rack == src_rack:
            dest_rack = random.choice(hot_rack)

    

    src_server = int(random.random()*server_per_rack) + src_rack*server_per_rack
    dest_server = int(random.random()*server_per_rack) + dest_rack*server_per_rack

    flow_size = float(sample(pod_points, pod_traf))
    count_out_rack += flow_size
    total_flow += flow_size

  else:
    pass

  flows.append((flow+1,time/1000,src_server,dest_server,flow_size/1000.0))
  time = time + arrival_time


#print (hot_rack)
#print (cold_rack)
#print(flow_ratio)
#print (str(server_per_rack*nrack) + ' ' + str(flow_num))
#print(f"Within rack: {count_in_rack/(total_flow)*100}% Across rack: {count_out_rack/(total_flow)*100}%")
#print ("rack pair percentage check")
#print (frac_hot_hot, frac_hot_cold, frac_cold_hot, frac_cold_cold)
#print (count_hot_hot/float(flow_num), count_hot_cold/float(flow_num), count_cold_hot/float(flow_num), count_cold_cold/float(flow_num))

#print ("latest time: " + str(time/1000) + " msec, total flow size " + str(total_flow/1000) + " MB")

#bisec = float(nserver)*float(base_BW)/2
bisec = float(nserver)*float(base_BW)
interim = total_flow*1000*8/bisec
load = interim/(time/1000000) # original time is in microsec
#print ("load " + str(load))

print(output_file)
with open(output_file,"w+") as f:

    f.write(f"{server_per_rack*nrack} {flow_num}\n")

    for flow in flows:
        f.write(f"{flow[0]} {flow[1]} 1 {flow[2]} 1 {flow[3]}:{flow[4]}\n")

    f.write(f"load {load}\n")

