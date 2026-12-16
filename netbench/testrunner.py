import os
import subprocess
import time
import argparse


parser = argparse.ArgumentParser(
    description="Run Experiments"
)
parser.add_argument(
    "--lightweight",
    action="store_true",
    help="Lightweight mode",
)

args = parser.parse_args()

if args.lightweight:
    MAX_Screen = 40
    experiment_folder = "runs_lightweight"
else:
    MAX_Screen = 20
    experiment_folder = "runs"

commands = []
architectures = ["base", "static", "ocs", "static_new"]

folders = []
folders += ["host"]
folders += ["base/load"]
folders += ["base/skew/"]
folders += ["buffer","bw"]
folders += ["fail/load/"]
folders += ["inrack/base"]
folders += ["threestage_base/load","threestage_o3/load","threestage_o7/load","threestage_o15/load"]
folders += ["o3/load","o7/load","o15/load"]
folders += ["bundle/bundle-2","bundle/bundle-4","bundle/bundle-8"]
folders += ["reconf/"]
folders += ["multi/hadoop/"]
folders += ["multi/web/"]
folders += ["multi-cs/cs-2","multi-cs/cs-4","multi-cs/cs-8"]
folders += ["multiadapt/web/"] 

folder_cust = []
folder_cust += ["shuffle/base", "stride/base"]
folder_cust += ["bundle/bundle-2", "bundle/bundle-4", "bundle/bundle-8"]
folder_cust += ["bw"]
folder_cust += ["ml_ring/base"]
folder_cust += ["multi/ml_ring"]
folder_cust += ["cs/cs-2","cs/cs-4","cs/cs-8"]
folder_cust += ["multi-cs/cs-2","multi-cs/cs-4","multi-cs/cs-8"]
folder_cust += ["fast/base"]



def run_scenario(path, arch, scenario, folder, conf=""):
    command = []
    folder = folder.replace("/", "-")
    files = [file for file in os.listdir(
        path) if os.path.isfile(os.path.join(path, file))]
    output = []
    for element in files:
        if scenario in element:
            if conf == "":
                if arch in element and "inverse" not in element and "oneone" not in element:
                    command.append(
                        f"screen -S {folder}_{element} -L -Logfile ./log/{folder}_{element}.log -d -m java -jar -ea NetBench.jar {path}/{element}")
                    output.append(element)
            else:
                if arch in element and conf in element:
                    command.append(
                        f"screen -S {folder}_{element} -L -Logfile ./log/{folder}_{element}.log -d -m java -jar -ea NetBench.jar {path}/{element}")
                    output.append(element)
    print(output)
    return command


def check_screens():
    output = subprocess.run(f"screen -list", shell=True,
                            stdout=subprocess.PIPE, check=False).stdout.decode()
    # print(output)
    print(output.count(".properties") + (output.count("o7")+output.count("o15"))*0.5)
    # count o7 and 15 as 1.5 since they consume more memory

    return output.count(".properties") + (output.count("o7")+output.count("o15"))*0.5



for folder in folders:
    for asic_conf in [""]:
        for scenario in ["web", "hadoop"]:
            for arch in architectures:
                print(f"./example/{experiment_folder}/{folder} , {arch} , {scenario} ")
                commands.extend(run_scenario(
                    f"./example/{experiment_folder}/{folder}", arch, scenario, folder, conf=asic_conf))


for folder in folder_cust:
    for asic_conf in [""]:
        for arch in architectures:
            print(f"./example/{experiment_folder}/{folder} , {arch} , {asic_conf} ")
            commands.extend(run_scenario(
                f"./example/{experiment_folder}/{folder}", arch, "" , folder, conf=asic_conf))


print(f"Number of commands: {len(commands)}")

for command in commands:
    print(command)
    subprocess.call(command, shell=True)
    time.sleep(5)
    while check_screens() >= MAX_Screen:
        time.sleep(60)


while check_screens() != 0:
    time.sleep(60)
