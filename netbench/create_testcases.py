import os
import subprocess
import argparse


parser = argparse.ArgumentParser(
    description="Create Testcases"
)
parser.add_argument(
    "--lightweight",
    action="store_true",
    help="Lightweight mode",
)

args = parser.parse_args()


if args.lightweight:
    factor = 1
    experiment_folder = "./runs_lightweight"
    results_folder = "./temp_lightweight"
    flows_folder = "flows_lightweight"
else:
    factor = 8
    experiment_folder = "./runs"
    results_folder = "./temp"
    flows_folder = "flows"

default_flows = 5*10**5 * factor
default_runtime = 0.1
default_speed = 100 * factor
default_buffer = 5120000 * factor
default_bw = 1600 * factor
default_offset = 96


def scenario_file_base(path, base_folder, folder_name, scenario_file, run_time, topology="custom/twostage_k64.topology", servers=32, link_bw=default_speed, noecmp=False, no_cc=False, bigpacket=False):
    lines = ["# Topology", f"scenario_topology_file=example/topologies/{topology}", "scenario_topology_extend_with_servers=regular", f"scenario_topology_extend_servers_per_tl_node={servers}", "",
             "# Run info", "seed=8278897294", f"run_time_s={run_time}", f"run_folder_name={folder_name}", f"run_folder_base_dir={base_folder}", "analysis_command=python analysis/analyze.py", "",
             "# Network device", "transport_layer=dctcp", "network_device=ecmp_switch", "network_device_routing=ecmp", "network_device_intermediary=identity", "",
             "# Link & output port", "output_port=ecn_tail_drop", f"output_port_max_queue_size_bytes={int(320000*link_bw/100)}", f"output_port_ecn_threshold_k_bytes={int(80000*link_bw/100)}", 
             "link=perfect_simple", "link_delay_ns=1000", f"link_bandwidth_bit_per_ns={link_bw}", "",
             "# Traffic", "traffic=traffic_arrivals_string", f"traffic_arrivals_list={scenario_file}"]

    if no_cc:
        lines.append(f"TCP_MINIMUM_SSTHRESH=100000")
        lines.append(f"TCP_INITIAL_SLOW_START_THRESHOLD=100000")
        lines.append(f"TCP_LOSS_WINDOW_SIZE=10000")
        lines.append(f"TCP_INITIAL_WINDOW_SIZE=100000")
        lines.append(f"TCP_MAX_WINDOW_SIZE=10000000")
        lines.append(f"TCP_ROUND_TRIP_TIMEOUT_NS=300000")
    if bigpacket:
        lines.append(f"TCP_MAX_SEGMENT_SIZE=9000")

    lines.append("enable_generate_human_readable_flow_completion_log=false")
    lines.append("enable_log_flow_throughput=false")

    if noecmp:
        lines.append("no_ecmp=true")

    with open(f"{path}/{folder_name}.properties", "w") as file:
        file.writelines("\n".join(lines))
    return


def scenario_file_ocs(path, base_folder, folder_name, scenario_file, run_time, asic_conf="standard", topology="custom/twostage_k64.topology", servers=32, link_bw=default_speed, bw=default_bw, reconfdelay=1000, reconfinterval=100000, no_asic=2, backplanes=4, noecmp=False, no_cc=False, buffer=default_buffer, bundle=1, circuit_switches=1, bigpacket=False):
    lines = ["# Topology", f"scenario_topology_file=example/topologies/{topology}", "scenario_topology_extend_with_servers=regular", f"scenario_topology_extend_servers_per_tl_node={servers}", "",
             "# Run info", "seed=8278897294", f"run_time_s={run_time}", f"run_folder_name={folder_name}", f"run_folder_base_dir={base_folder}", "analysis_command=python analysis/analyze.py", "",
             "# Network device", "transport_layer=dctcp", "network_device=ocs_switch", "network_device_routing=ecmp", "network_device_intermediary=identity", "",
             "# OCS setting", f"asic_conf={asic_conf}", "no_reconf=false", f"ocs_reconf_interval_ns={reconfinterval}", f"ocs_reconf_delay_ns={reconfdelay}", f"backplane_bit_per_ns={bw}", "backplane_delay_ns=10", f"backplane_queue_size_bytes={buffer}", f"no_asic={no_asic}", f"backplanes={backplanes}", f"circuit_switches={circuit_switches}", "",
             "# Link & output port", "output_port=ecn_tail_drop", f"output_port_max_queue_size_bytes={int(320000*link_bw/100)}", f"output_port_ecn_threshold_k_bytes={int(80000*link_bw/100)}", "link=perfect_simple", "link_delay_ns=1000", f"link_bandwidth_bit_per_ns={link_bw}", "",
             "# Traffic", "traffic=traffic_arrivals_string", f"traffic_arrivals_list={scenario_file}"]

    if bundle > 1:
        lines.append(f"bundle={bundle}")

    if no_cc:
        lines.append("TCP_MINIMUM_SSTHRESH=100000")
        lines.append("TCP_INITIAL_SLOW_START_THRESHOLD=100000")
        lines.append("TCP_LOSS_WINDOW_SIZE=10000")
        lines.append("TCP_INITIAL_WINDOW_SIZE=100000")
        lines.append("TCP_MAX_WINDOW_SIZE=10000000")
        lines.append(f"TCP_ROUND_TRIP_TIMEOUT_NS=300000")
    if bigpacket:
        lines.append(f"TCP_MAX_SEGMENT_SIZE=9000")

    if noecmp:
        lines.append("no_ecmp=true")

    lines.append("enable_generate_human_readable_flow_completion_log=false")
    lines.append("enable_log_flow_throughput=false")

    with open(f"{path}/{folder_name}.properties", "w") as file:
        file.writelines("\n".join(lines))
    return


def scenario_file_static(path, base_folder, folder_name, scenario_file, run_time, asic_conf="standard", topology="custom/twostage_k64.topology", servers=32, link_bw=default_speed, bw=default_bw, no_asic=2, backplanes=4, noecmp=False, no_cc=False, buffer=default_buffer, bigpacket=False):
    lines = ["# Topology", f"scenario_topology_file=example/topologies/{topology}", "scenario_topology_extend_with_servers=regular", f"scenario_topology_extend_servers_per_tl_node={servers}", "",
             "# Run info", "seed=8278897294", f"run_time_s={run_time}", f"run_folder_name={folder_name}", f"run_folder_base_dir={base_folder}", "analysis_command=python analysis/analyze.py", "",
             "# Network device", "transport_layer=dctcp", "network_device=ocs_switch", "network_device_routing=ecmp", "network_device_intermediary=identity", "",
             "# OCS setting", f"asic_conf={asic_conf}", "no_reconf=true", "ocs_reconf_interval_ns=100000", "ocs_reconf_delay_ns=1000", f"backplane_bit_per_ns={bw}", "backplane_delay_ns=10", f"backplane_queue_size_bytes={buffer}", f"no_asic={no_asic}", f"backplanes={backplanes}", "",
             "# Link & output port", "output_port=ecn_tail_drop", f"output_port_max_queue_size_bytes={int(320000*link_bw/100)}", f"output_port_ecn_threshold_k_bytes={int(80000*link_bw/100)}", "link=perfect_simple", "link_delay_ns=1000", f"link_bandwidth_bit_per_ns={link_bw}", "",
             "# Traffic", "traffic=traffic_arrivals_string", f"traffic_arrivals_list={scenario_file}"]

    if no_cc:
        lines.append("TCP_MINIMUM_SSTHRESH=100000")
        lines.append("TCP_INITIAL_SLOW_START_THRESHOLD=100000")
        lines.append("TCP_LOSS_WINDOW_SIZE=10000")
        lines.append("TCP_INITIAL_WINDOW_SIZE=100000")
        lines.append("TCP_MAX_WINDOW_SIZE=10000000")
        lines.append(f"TCP_ROUND_TRIP_TIMEOUT_NS=300000")
    if bigpacket:
        lines.append(f"TCP_MAX_SEGMENT_SIZE=9000")

    if noecmp:
        lines.append("no_ecmp=true")

    lines.append("enable_generate_human_readable_flow_completion_log=false")
    lines.append("enable_log_flow_throughput=false")

    with open(f"{path}/{folder_name}.properties", "w") as file:
        file.writelines("\n".join(lines))
    return


def create_host(load_type, loads=[20, 40, 60, 80, 100]):
    path = "../trace_files/"
    run_time = default_runtime
    hot_frac = 50
    hot_load = 25
    bw = default_bw
    buffer = default_buffer

    link_bw = default_speed
    folder = "host"

    for radix in [48,64]:
        host = 2*(radix//2)**2
        servers_per_rack = radix//2
        nracks = radix
        flows = default_flows #int(default_flows * radix/64)
        intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_{folder}_{host}_inter.flows"
        subprocess.call(
            f"python3 {path}/meta_flows.py {intermediate_file} {load_type} {hot_frac/100} {hot_load/100} {flows} {servers_per_rack} {link_bw} {nracks}", shell=True)

    for load in loads:
        for radix in [48,64]:
            host = 2*(radix//2)**2
            servers_per_rack = radix//2
            scenario_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_load_{load}_{folder}_{host}.flows"
            intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_{folder}_{host}_inter.flows"
            offset = radix + radix//2
            scaling = 2048/host #64/radix
            subprocess.call(
                f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load*scaling/100} {offset}", shell=True)

            os.makedirs(f"./example/{experiment_folder}/{folder}", exist_ok=True)

            if radix == 64:
                scenario_file_base(f"./example/{experiment_folder}/{folder}", f"{results_folder}/{folder}", f"base_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                            scenario_file, run_time, servers=32, link_bw=link_bw, topology=f"custom/twostage_k64.topology")
                scenario_file_ocs(f"./example/{experiment_folder}/{folder}", f"{results_folder}/{folder}", f"ocs_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                            scenario_file, run_time, servers=32, link_bw=link_bw, topology=f"custom/twostage_k64.topology", bw=bw, buffer=buffer)
                scenario_file_static(f"./example/{experiment_folder}/{folder}", f"{results_folder}/{folder}", f"static_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                                scenario_file, run_time, servers=32, link_bw=link_bw, topology=f"custom/twostage_k64.topology", bw=bw, buffer=buffer)
            if radix == 48:
                scenario_file_static(f"./example/{experiment_folder}/{folder}", f"{results_folder}/{folder}", f"static_new_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                             scenario_file, run_time, servers=24, link_bw=link_bw, topology=f"custom/twostage_k48.topology", bw=19200, buffer=int(buffer*1.5))
        
    subprocess.call(f"rm {intermediate_file}", shell=True)


def create_load(load_type, oversubscription=1, loads=[20, 40, 60, 80, 100], oneone=False, failures=0, two_stage=True, nracks=64):
    servers = {1: 32, 3: 48, 7: 56, 15: 60}
    servers_three_stage = {1: 8, 3: 12, 7: 14, 15: 15}
    path = "../trace_files/"
    run_time = default_runtime
    hot_frac = 50
    hot_load = 25
    flows = default_flows

    if two_stage:
        servers_per_rack = servers[oversubscription]
        bw = default_bw
        buffer = default_buffer
    else:
        servers_per_rack = servers_three_stage[oversubscription]
        bw = default_bw//4
        buffer = default_buffer//4

    link_bw = default_speed
    if oversubscription == 1:
        if two_stage:
            topology = f"custom/twostage_k64.topology"
            folder = "base"
        else:
            topology = f"fat_tree/fat_tree_k16.topology"
            folder = "threestage_base"
            nracks = 128
        if failures != 0:
            folder = "fail"
            topology = f"custom/twostage_k64_fail_{failures}.topology"
    else:
        if two_stage:
            topology = f"custom/twostage_k64_o{oversubscription}.topology"
            folder = f"o{oversubscription}"
            flows = int(flows * servers_per_rack / servers[1])
        else:
            topology = f"fat_tree/fat_tree_k16_o{oversubscription}.topology"
            folder = f"threestage_o{oversubscription}"
            flows = int(flows * servers_per_rack / servers_three_stage[1])
            nracks = 128

    intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_{folder}_inter.flows"
    subprocess.call(
        f"python3 {path}/meta_flows.py {intermediate_file} {load_type} {hot_frac/100} {hot_load/100} {flows} {servers_per_rack} {link_bw} {nracks}", shell=True)

    for load in loads:
        scenario_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_load_{load}_{folder}.flows"

        if two_stage:
            subprocess.call(
            f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load/100} {default_offset}", shell=True)
        else:
            subprocess.call(
            f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load/100} 320", shell=True)

        if oneone:
            os.makedirs(f"./example/{experiment_folder}/{folder}/oneone_load/", exist_ok=True)
            scenario_file_static(f"./example/{experiment_folder}/{folder}/oneone_load/", f"{results_folder}/{folder}/oneone_load", f"static_oneone_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                                 scenario_file, run_time, asic_conf="oneone", servers=servers_per_rack, link_bw=link_bw, topology=topology, bw=bw, buffer=buffer)

        os.makedirs(f"./example/{experiment_folder}/{folder}/load/", exist_ok=True)

        scenario_file_base(f"./example/{experiment_folder}/{folder}/load/", f"{results_folder}/{folder}/load", f"base_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                           scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology)
        scenario_file_ocs(f"./example/{experiment_folder}/{folder}/load/", f"{results_folder}/{folder}/load", f"ocs_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                          scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology, bw=bw, buffer=buffer)
        scenario_file_static(f"./example/{experiment_folder}/{folder}/load/", f"{results_folder}/{folder}/load", f"static_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                             scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology, bw=bw, buffer=buffer)
        scenario_file_static(f"./example/{experiment_folder}/{folder}/load/", f"{results_folder}/{folder}/load", f"static_new_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                             scenario_file, run_time, servers=servers_per_rack, link_bw=int(link_bw*3/4), topology=topology, bw=int(bw*3/2), buffer=int(buffer*3/2))
        
    subprocess.call(f"rm {intermediate_file}", shell=True)


def create_skew(load_type, oversubscription=1, perc_hot_traffic=[20, 40, 60, 80, 100], oneone=False, nracks=64):
    servers = {1: 32, 3: 48, 7: 56, 15: 60}
    path = "../trace_files/"
    run_time = default_runtime
    load = 80
    hot_frac = 25
    flows = default_flows
    servers_per_rack = servers[oversubscription]
    link_bw = default_speed
    if oversubscription == 1:
        topology = f"custom/twostage_k64.topology"
        folder = "base"
    else:
        topology = f"custom/twostage_k64_o{oversubscription}.topology"
        folder = f"o{oversubscription}"
        flows = int(flows * servers_per_rack / servers[1])

    for hot_load in perc_hot_traffic:
        scenario_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_load_{load}_{folder}.flows"
        intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_{folder}_inter.flows"
        subprocess.call(
            f"python3 {path}/meta_flows.py {intermediate_file} {load_type} {hot_frac/100} {hot_load/100} {flows} {servers_per_rack} {link_bw} {nracks}", shell=True)
        subprocess.call(
            f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load/100} {default_offset}", shell=True)

        if oneone:
            os.makedirs(f"./example/{experiment_folder}/{folder}/oneone_skew/", exist_ok=True)
            scenario_file_static(f"./example/{experiment_folder}/{folder}/oneone_skew/", f"{results_folder}/{folder}/oneone_skew", f"static_oneone_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                                 scenario_file, run_time, asic_conf="oneone", servers=servers_per_rack, link_bw=link_bw, topology=topology)

        os.makedirs(f"./example/{experiment_folder}/{folder}/skew/", exist_ok=True)
        scenario_file_base(f"./example/{experiment_folder}/{folder}/skew/", f"{results_folder}/{folder}/skew", f"base_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                           scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology)
        scenario_file_ocs(f"./example/{experiment_folder}/{folder}/skew/", f"{results_folder}/{folder}/skew", f"ocs_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                          scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology, bw=default_bw, buffer=default_buffer)
        scenario_file_static(f"./example/{experiment_folder}/{folder}/skew/", f"{results_folder}/{folder}/skew", f"static_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                             scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology, bw=default_bw, buffer=default_buffer)
        scenario_file_static(f"./example/{experiment_folder}/{folder}/skew/", f"{results_folder}/{folder}/skew", f"static_new_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                             scenario_file, run_time, servers=servers_per_rack, link_bw=int(link_bw*3/4), topology=topology, bw=int(default_bw*3/2), buffer=int(default_buffer*3/2))

        subprocess.call(f"rm {intermediate_file}", shell=True)

def create_inrack(load_type="web_custom", inrack_values=[0, 25, 50, 75, 100], oneone=False, nracks=64):
    path = "../trace_files/"
    run_time = default_runtime
    load = 80
    hot_frac = 50
    hot_load = 25
    flows = default_flows

    servers_per_rack = 32
    bw = default_bw
    buffer = default_buffer
    link_bw = default_speed
    topology = f"custom/twostage_k64.topology"
    folder = "inrack"

    for inrack in inrack_values:
        intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_inrack_{inrack}_{folder}_inter.flows"
        subprocess.call(f"python3 {path}/meta_flows.py {intermediate_file} {load_type} {hot_frac/100} {hot_load/100} {flows} {servers_per_rack} {link_bw} {nracks} {inrack/100}",shell=True)
        scenario_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_inrack_{inrack}_{folder}.flows"
        subprocess.call(f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load/100} {default_offset}", shell=True)

        if oneone:
            os.makedirs(f"./example/{experiment_folder}/{folder}/oneone/", exist_ok=True)
            scenario_file_static(f"./example/{experiment_folder}/{folder}/oneone", f"{results_folder}/{folder}/oneone",
                                 f"static_oneone_{load_type}_{hot_frac}_{hot_load}_inrack_{inrack}", scenario_file, run_time, asic_conf="oneone", topology=topology)

        os.makedirs(f"./example/{experiment_folder}/{folder}/base/", exist_ok=True)
        scenario_file_base(f"./example/{experiment_folder}/{folder}/base/", f"{results_folder}/{folder}/base", f"base_{load_type}_{hot_frac}_{hot_load}_inrack_{inrack}",
                           scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology)
        scenario_file_ocs(f"./example/{experiment_folder}/{folder}/base/", f"{results_folder}/{folder}/base", f"ocs_{load_type}_{hot_frac}_{hot_load}_inrack_{inrack}",
                          scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology, bw=bw, buffer=buffer)
        scenario_file_static(f"./example/{experiment_folder}/{folder}/base/", f"{results_folder}/{folder}/base", f"static_{load_type}_{hot_frac}_{hot_load}_inrack_{inrack}",
                             scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology, bw=bw, buffer=buffer)
        scenario_file_static(f"./example/{experiment_folder}/{folder}/base/", f"{results_folder}/{folder}/base", f"static_new_{load_type}_{hot_frac}_{hot_load}_inrack_{inrack}",
                             scenario_file, run_time, servers=servers_per_rack, link_bw=int(link_bw*3/4), topology=topology, bw=int(bw*3/2), buffer=int(buffer*3/2))

    for inrack in inrack_values:
        intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_inrack_{inrack}_{folder}_inter.flows"
        subprocess.call(f"rm {intermediate_file}", shell=True)

def create_bw(load_type, oversubscription=1, bundles=[1], circuit_switches=[1], nracks=64, no_cc=False,bigpacket=False):
    topology = f"custom/twostage_k64.topology"
    path = "../trace_files/"
    servers = {1: 32, 3: 48, 7: 56, 15: 60}

    run_time = 0.12
    hot_frac = 50
    hot_load = 25
    load = 80
    flows = default_flows
    servers_per_rack = servers[oversubscription]
    link_bw = default_speed
    traffic = f"{load_type}_{hot_frac}_{hot_load}_load_{load}" if "ml_" not in load_type else f"{load_type}"

    bws = [default_bw//(2**i) for i in range(0, 5)]
    if "ml_" in load_type:
        subprocess.call(f"python3 {path}/special_flows.py {load_type} 32 {default_speed} {path}/{flows_folder}/{load_type}.flows", shell=True)
        scenario_file = f"{path}/{flows_folder}/{load_type}.flows"
    else:
        intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_bw_inter.flows"
        subprocess.call(
            f"python3 {path}/meta_flows.py {intermediate_file} {load_type} {hot_frac/100} {hot_load/100} {flows} {servers_per_rack} {link_bw} {nracks}", shell=True)
        scenario_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_load_{load}_bw.flows"
        subprocess.call(
            f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load/100} {default_offset}", shell=True)

    for bw in bws:

        for bundle in bundles:
            for cs in circuit_switches:
                if bundle == 1 and cs == 1:
                    os.makedirs(f"./example/{experiment_folder}/bw/", exist_ok=True)
                    scenario_file_base(f"./example/{experiment_folder}/bw", f"{results_folder}/bw", f"base_{traffic}",
                                       scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, no_cc=no_cc, bigpacket=bigpacket)
                    scenario_file_ocs(f"./example/{experiment_folder}/bw", f"{results_folder}/bw", f"ocs_{traffic}_bw_{bw}",
                                      scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, no_cc=no_cc, bigpacket=bigpacket)
                    scenario_file_static(f"./example/{experiment_folder}/bw", f"{results_folder}/bw", f"static_{traffic}_bw_{bw}",
                                         scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, no_cc=no_cc, bigpacket=bigpacket)
                    scenario_file_static(f"./example/{experiment_folder}/bw", f"{results_folder}/bw", f"static_oneone_{traffic}_bw_{bw}",
                                         scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, asic_conf="oneone", no_cc=no_cc, bigpacket=bigpacket)
                    scenario_file_static(f"./example/{experiment_folder}/bw", f"{results_folder}/bw", f"static_new_{traffic}_bw_{bw}",
                                         scenario_file, run_time, servers=servers_per_rack, link_bw=int(link_bw*3/4), topology=topology, bw=int(bw*3/2), buffer=int(default_buffer*3/2), no_cc=no_cc, bigpacket=bigpacket)
                elif bundle == 1 and cs != 1:
                    bw = 2*default_bw
                    os.makedirs(f"./example/{experiment_folder}/cs/cs-{cs}", exist_ok=True)
                    scenario_file_ocs(f"./example/{experiment_folder}/cs/cs-{cs}", f"{results_folder}/cs/cs-{cs}", f"ocs_{traffic}_bw_{bw}", scenario_file, run_time,
                                    servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, bundle=bundle, circuit_switches=cs, no_cc=no_cc, bigpacket=bigpacket)
                    scenario_file_ocs(f"./example/{experiment_folder}/cs/cs-{cs}", f"{results_folder}/cs/cs-{cs}", f"ocs_oneone_{traffic}_bw_{bw}", scenario_file, run_time,
                                    servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, bundle=bundle, circuit_switches=cs, asic_conf="oneone", no_cc=no_cc, bigpacket=bigpacket)
                else:
                    os.makedirs(
                        f"./example/{experiment_folder}/bundle/bundle-{bundle}", exist_ok=True)
                    scenario_file_ocs(f"./example/{experiment_folder}/bundle/bundle-{bundle}", f"{results_folder}/bundle/bundle-{bundle}", f"ocs_{traffic}_bw_{bw}",
                                      scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, bundle=bundle, no_cc=no_cc, bigpacket=bigpacket)
    if "ml_" not in load_type:
        subprocess.call(f"rm {intermediate_file}", shell=True)

def create_reconf(load_type, oversubscription=1, nracks=64):
    topology = f"custom/twostage_k64.topology"
    path = "../trace_files/"
    servers = {1: 32, 3: 48, 7: 56, 15: 60}

    run_time = 0.2
    hot_frac = 50
    hot_load = 25
    load = 80
    reconf_int = 100000
    servers_per_rack = servers[oversubscription]
    link_bw = default_speed
    flows = default_flows

    intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_reconf_inter.flows"
    subprocess.call(
        f"python3 {path}/meta_flows.py {intermediate_file} {load_type} {hot_frac/100} {hot_load/100} {flows} {servers_per_rack} {link_bw} {nracks}", shell=True)
    scenario_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_reconf_load_{load}.flows"
    subprocess.call(
        f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load/100} {default_offset}", shell=True)

    overheads = [0,1,5,10,20,50]
    for overhead in overheads:
        downtime = int(overhead * reconf_int / 100)
        os.makedirs(f"./example/{experiment_folder}/reconf", exist_ok=True)
        scenario_file_ocs(f"./example/{experiment_folder}/reconf", f"{results_folder}/reconf", f"ocs_{load_type}_{hot_frac}_{hot_load}_load_{load}_{downtime}",
                          scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, reconfdelay=downtime)

    subprocess.call(f"rm {intermediate_file}", shell=True)


def create_buffer(load_type, nracks=64):
    topology = f"custom/twostage_k64.topology"
    path = "../trace_files/"
    servers = {1: 32, 3: 48, 7: 56, 15: 60}
    servers_per_rack = servers[1]
    link_bw = default_speed

    exp_name = "buffer"
    run_time = default_runtime
    hot_frac = 50
    hot_load = 25
    load = 80
    flows = default_flows
    buffer_sizes = [default_buffer//(2**i)*2 for i in range(0, 5)]
    print(buffer_sizes)

    intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_inter.flows"
    subprocess.call(
        f"python3 {path}/meta_flows.py {intermediate_file} {load_type} {hot_frac/100} {hot_load/100} {flows} {servers_per_rack} {link_bw} {nracks}", shell=True)
    scenario_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_load_{load}.flows"

    subprocess.call(
        f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load/100} {default_offset}", shell=True)

    for buffer in buffer_sizes:

        os.makedirs(f"./example/{experiment_folder}/{exp_name}", exist_ok=True)
        scenario_file_base(f"./example/{experiment_folder}/{exp_name}", f"{results_folder}/{exp_name}", f"base_{load_type}_{hot_frac}_{hot_load}_load_{load}",
                           scenario_file, run_time, servers=servers_per_rack, link_bw=link_bw, topology=topology)
        scenario_file_ocs(f"./example/{experiment_folder}/{exp_name}", f"{results_folder}/{exp_name}", f"ocs_{load_type}_{hot_frac}_{hot_load}_load_{load}_buf_{buffer}",
                          scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, buffer=buffer)
        scenario_file_static(f"./example/{experiment_folder}/{exp_name}", f"{results_folder}/{exp_name}", f"static_{load_type}_{hot_frac}_{hot_load}_load_{load}_buf_{buffer}",
                             scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, buffer=buffer)
        scenario_file_static(f"./example/{experiment_folder}/{exp_name}", f"{results_folder}/{exp_name}", f"static_new_{load_type}_{hot_frac}_{hot_load}_load_{load}_buf_{buffer}",
                             scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=int(link_bw*3/4), bw=int(default_bw*3/2), buffer=int(buffer*3/2))
        scenario_file_static(f"./example/{experiment_folder}/{exp_name}", f"{results_folder}/{exp_name}", f"static_oneone_{load_type}_{hot_frac}_{hot_load}_load_{load}_buf_{buffer}",
                             scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, buffer=buffer, asic_conf="oneone")

    subprocess.call(f"rm {intermediate_file}", shell=True)

def create_special(exp_name, noecmp=True, no_cc=False, bw=default_bw):
    path = "../trace_files/"
    run_time = default_runtime
    if exp_name != "fast":
        subprocess.call(f"python3 {path}/special_flows.py {exp_name} 32 {default_speed} {path}/{flows_folder}/{exp_name}.flows", shell=True)
    scenario_file = f"{path}/{flows_folder}/{exp_name}.flows"
    os.makedirs(f"./example/{experiment_folder}/{exp_name}/base/", exist_ok=True)
    if "ml_" in exp_name:
        run_time = default_runtime * 4
        bws = [2*default_bw//(2**i) for i in range(0, 6)]
        print(bws)
        for bw in bws:
            scenario_file_base(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                               f"base_{exp_name}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, no_cc=no_cc,bigpacket=True)
            scenario_file_ocs(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                              f"ocs_{exp_name}_bw_{bw}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, bw=bw, no_cc=no_cc,bigpacket=True)
            scenario_file_static(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                                 f"static_{exp_name}_bw_{bw}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, bw=bw, no_cc=no_cc,bigpacket=True)
            scenario_file_static(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                                 f"static_new_{exp_name}_bw_{bw}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, link_bw=int(default_speed*3/4), bw=int(bw*3/2), buffer=int(default_buffer*3/2), no_cc=no_cc, bigpacket=True)
    elif exp_name == "fast":
        for traffic_time in [50, 100, 150, 200, 400, 800]:
            scenario_file = f"{path}/{flows_folder}/{exp_name}_time_{traffic_time}.flows"
            subprocess.call(f"python3 {path}/special_flows.py {exp_name} 32 {default_speed} {scenario_file} {traffic_time/1000}", shell=True)
            
            scenario_file_base(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                               f"base_{exp_name}_time_{traffic_time}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, no_cc=no_cc)
            scenario_file_ocs(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                              f"ocs_{exp_name}_time_{traffic_time}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, bw=bw, no_cc=no_cc)
            scenario_file_static(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                                 f"static_{exp_name}_time_{traffic_time}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, bw=bw, no_cc=no_cc)
            scenario_file_static(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                                 f"static_new_{exp_name}_time_{traffic_time}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp,link_bw=int(default_speed*3/4), bw=int(bw*3/2), buffer=int(default_buffer*3/2), no_cc=no_cc)

    else:
        scenario_file_base(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                           f"base_{exp_name}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, no_cc=no_cc)
        scenario_file_ocs(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                          f"ocs_{exp_name}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, no_cc=no_cc, bw=bw)
        scenario_file_static(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                                 f"static_{exp_name}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, no_cc=no_cc, bw=bw)
        scenario_file_static(f"./example/{experiment_folder}/{exp_name}/base", f"{results_folder}/{exp_name}/base",
                             f"static_new_{exp_name}{'_no_ecmp' if noecmp else ''}", scenario_file, run_time, noecmp=noecmp, link_bw=int(default_speed*3/4), no_cc=no_cc, bw=int(bw*3/2), buffer=int(default_buffer*3/2))



def create_multi_asic(load_type, oversubscription=1, nracks=64, skew=False, circuit_switches = [1] ):
    topology = f"custom/twostage_k64.topology"
    path = "../trace_files/"
    servers = {1: 32, 3: 48, 7: 56, 15: 60}
    exp = load_type

    run_time = 0.1
    hot_frac = 50
    hot_load = 25
    load = 80
    flows = default_flows
    servers_per_rack = servers[oversubscription]
    link_bw = default_speed

    asic_list = [2, 4, 6, 8]
    no_cc=False
    intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_multi_inter.flows"
    if load_type == "ml_ring":
        scenario_file = f"{path}/{flows_folder}/ml_ring_multi.flows"
        subprocess.call(f"python3 {path}/special_flows.py {load_type} 32 {default_speed} {scenario_file}", shell=True)
        no_cc = True
    elif load_type == "ml_tree":
        scenario_file = f"{path}/{flows_folder}/ml_tree_multi.flows"
        subprocess.call(f"python3 {path}/special_flows.py {load_type} 32 {default_speed} {scenario_file}", shell=True)
        no_cc = True
    else:
        if skew:
            hot_frac = 25
            hot_load = 80
        subprocess.call(
            f"python3 {path}/meta_flows.py {intermediate_file} {load_type} {hot_frac/100} {hot_load/100} {flows} {servers_per_rack} {link_bw} {nracks}", shell=True)
        scenario_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_load_{load}_multi.flows"
        subprocess.call(
            f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load/100} {default_offset}", shell=True)

    traffic = f"{load_type}_{hot_frac}_{hot_load}_load_{load}" if "ml_" not in load_type else f"{load_type}"

    bigpacket=False
    backplanes = 4
    for cs in circuit_switches:
        for no_asic in asic_list:
            bw = int(default_bw*4*(1-(1/no_asic))/(no_asic))
            buffer = int(default_buffer*4*(1-(1/no_asic))/(no_asic))
            if "ml_" in load_type:
                backplanes = 4
                bigpacket=True

            if cs == 1:
                os.makedirs(f"./example/{experiment_folder}/multi/{exp}/", exist_ok=True)
                scenario_file_base(f"./example/{experiment_folder}/multi/{exp}", f"{results_folder}/multi/{exp}", f"base_{traffic}",
                                scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw,no_cc=no_cc, bigpacket=bigpacket)
                scenario_file_ocs(f"./example/{experiment_folder}/multi/{exp}", f"{results_folder}/multi/{exp}", f"ocs_{traffic}_multi_{no_asic}",
                                scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, no_asic=no_asic, buffer=buffer, no_cc=no_cc, backplanes=backplanes, bigpacket=bigpacket)
                scenario_file_static(f"./example/{experiment_folder}/multi/{exp}", f"{results_folder}/multi/{exp}", f"static_{traffic}_multi_{no_asic}",
                                    scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, no_asic=no_asic, buffer=buffer, no_cc=no_cc, backplanes=backplanes, bigpacket=bigpacket)
                bw_static = int(default_bw*2*(1-0.5*(1/no_asic)))
                buffer_static = int(default_buffer*2*(1-0.5*(1/no_asic)))
                link_bw_static = int(default_speed*(1-0.5*(1/no_asic)))
                scenario_file_static(f"./example/{experiment_folder}/multi/{exp}", f"{results_folder}/multi/{exp}", f"static_new_{traffic}_multi_{no_asic}",
                                    scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw_static, bw=bw_static, no_asic=no_asic, buffer=buffer_static, no_cc=no_cc, backplanes=backplanes, bigpacket=bigpacket)
            elif cs != 1:
                os.makedirs(f"./example/{experiment_folder}/multi-cs/cs-{cs}", exist_ok=True)
                scenario_file_ocs(f"./example/{experiment_folder}/multi-cs/cs-{cs}", f"{results_folder}/multi-cs/cs-{cs}", f"ocs_{traffic}_multi_{no_asic}", scenario_file, run_time,
                                    servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, circuit_switches=cs, no_asic=no_asic, buffer=buffer, no_cc=no_cc, backplanes=backplanes, bigpacket=bigpacket)

    subprocess.call(f"rm {intermediate_file}", shell=True)


def create_multiadapt(load_type, oversubscription=1, nracks=64, skew=False):
    topology = f"custom/twostage_k64.topology"
    path = "../trace_files/"
    servers = {1: 32, 3: 48, 7: 56, 15: 60}
    exp = load_type

    run_time = 0.1
    hot_frac = 50
    hot_load = 25
    load = 80
    flows = default_flows
    servers_per_rack = servers[oversubscription]
    link_bw = default_speed

    asic_list = [2, 4, 6, 8]
    no_cc=False
    intermediate_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_multiadapt_inter.flows"
    if load_type == "ml_ring":
        scenario_file = f"{path}/{flows_folder}/ml_ring.flows"
        no_cc = True
    elif load_type == "ml_tree":
        scenario_file = f"{path}/{flows_folder}/ml_tree.flows"
        no_cc = True
    else:
        if skew:
            hot_frac = 25
            hot_load = 80
        subprocess.call(
            f"python3 {path}/meta_flows.py {intermediate_file} {load_type} {hot_frac/100} {hot_load/100} {flows} {servers_per_rack} {link_bw} {nracks}", shell=True)
        scenario_file = f"{path}/{flows_folder}/{load_type}_{hot_frac}_{hot_load}_load_{load}_multiadapt.flows"
        subprocess.call(
            f"python3 {path}/trace_scale_util.py {scenario_file} {intermediate_file} {load/100} {default_offset}", shell=True)
 

    for no_asic in asic_list:
        for interos in [2,1.5,1.33,1.2,1.14]:
            bw = int(((default_bw*2)//(no_asic))*(2/interos))
            buffer = int(((default_buffer*2))//(no_asic)*(2/interos))
            os.makedirs(f"./example/{experiment_folder}/multiadapt/{exp}/", exist_ok=True)
            scenario_file_base(f"./example/{experiment_folder}/multiadapt/{exp}", f"{results_folder}/multiadapt/{exp}", f"base_{load_type}_{hot_frac}_{hot_load}",
                            scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw,no_cc=no_cc)
            scenario_file_ocs(f"./example/{experiment_folder}/multiadapt/{exp}", f"{results_folder}/multiadapt/{exp}", f"ocs_{load_type}_{hot_frac}_{hot_load}_interos_{interos}_multi_{no_asic}",
                            scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, no_asic=no_asic, buffer=buffer,no_cc=no_cc)
            scenario_file_static(f"./example/{experiment_folder}/multiadapt/{exp}", f"{results_folder}/multiadapt/{exp}", f"static_{load_type}_{hot_frac}_{hot_load}_interos_{interos}_multi_{no_asic}",
                                 scenario_file, run_time, servers=servers_per_rack, topology=topology, link_bw=link_bw, bw=bw, no_asic=no_asic, buffer=buffer,no_cc=no_cc)


    subprocess.call(f"rm {intermediate_file}", shell=True)


print("Host Experiment")
create_host("web")

print("Load Experiment")
create_load("web", oneone=False)
create_load("hadoop", oneone=False)

print("Skew Experiment")
create_skew("web", oneone=False)
create_skew("hadoop", oneone=False)

print("Oversub. Two-Stage Experiment")
for oversub in [3, 7, 15]:
    create_load("web", oversubscription=oversub, loads=[80], oneone=False)
    create_load("hadoop", oversubscription=oversub, loads=[80], oneone=False)

print("Oversub. Three-Stage Experiment")
for oversub in [1, 3, 7, 15]:
    create_load("web", oversubscription=oversub, loads=[
                80], two_stage=False, oneone=False)
    create_load("hadoop", oversubscription=oversub,
                loads=[80], two_stage=False, oneone=False)

print("Failures Experiment")
create_load("web", failures=64, oneone=False)
create_load("hadoop", failures=64, oneone=False)

print("Inrack Experiment")
create_inrack("web_custom", oneone=False)
create_inrack("hadoop_custom", oneone=False, inrack_values=[0, 25, 50, 75])

print("BW Experiment")
create_bw("web")
create_bw("hadoop")

print("Port Bundle Experiment")
create_bw("web", bundles=[1, 2, 4, 8, 16])
create_bw("hadoop", bundles=[1, 2, 4, 8, 16])

print("ML, CS and Bundle Experiments")
create_bw("ml_ring", bundles=[1], circuit_switches=[2, 4, 8], no_cc=True, bigpacket=True)
create_bw("ml_ring", bundles=[1, 2, 4, 8], no_cc=True, bigpacket=True)

print("Reconf Experiment")
create_reconf("web")
create_reconf("hadoop")

print("Buffer Experiment")
create_buffer("web")
create_buffer("hadoop")

print("Shuffle Experiment")
create_special("shuffle", noecmp=False, no_cc=True)
create_special("stride", noecmp=False, no_cc=True)

print("Fast Experiment")
create_special("fast", noecmp=False, no_cc=True)

print("ML Experiement")
create_special("ml_ring", noecmp=False, no_cc=True)

print("Multi ASIC Experiment")
create_multi_asic("web")
create_multi_asic("web", circuit_switches=[2,4,8])
create_multi_asic("hadoop")
create_multi_asic("ml_ring")
create_multi_asic("ml_ring", circuit_switches=[2,4,8])

print("Multi ASIC Inter-OS Experiment")
create_multiadapt("web")
