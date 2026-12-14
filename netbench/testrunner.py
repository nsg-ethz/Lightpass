import os
import subprocess
import time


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
    if sum(os.path.getsize("./test/" + f) for f in os.listdir('./test/')) > 400*(10**6):
        print("delete test folder")
        subprocess.run(f"rm ./test/*", shell=True, stdout=subprocess.PIPE, check=False)

    return output.count(".properties") + (output.count("o7")+output.count("o15"))*0.5


commands = []

#architectures = ["base", "static", "ocs"]
architectures = ["static_new"]
MAX_Screen = 20

folders = []
folders += ["host"]
#folders += ["base/load"]
#folders += ["base/oneone_load/"]
#folders += ["base/skew/"]
#folders += ["base/oneone_skew/"]
#folders += ["buffer","bw"]
#folders += ["noecmp/"]
#folders += ["fail/load/","fail/oneone_load"]
#folders += ["inrack/base","inrack/oneone"]
#folders += ["threestage_base/load","threestage_o3/load","threestage_o7/load","threestage_o15/load"]
#folders += ["threestage_base/oneone_load","threestage_o3/oneone_load","threestage_o7/oneone_load","threestage_o15/oneone_load"]
#folders += ["o3/load","o7/load","o15/load"]
#folders += ["o3/oneone_load","o7/oneone_load","o15/oneone_load"]
#folders += ["bundle/bundle-2","bundle/bundle-4","bundle/bundle-8"]
#folders += ["lanes/load/","lanes/oneone_load"]
#folders += ["reconf/"]
#folders += ["motivation/"]
#folders += ["multi/hadoop/"]
#folders += ["multi/web/"]
#folders += ["multi-cs/cs-2","multi-cs/cs-4","multi-cs/cs-8"]
#folders += ["multiadapt/web/"] 

folder_cust = [
#    "shuffle/base","stride/base",
#    "shuffle/o3","stride/o3",
#    "bundle/bundle-2","bundle/bundle-4","bundle/bundle-8",
#    "bw",
#    "ml_ring/base",
#    "ml_tree/base",
#    "multi/ml_ring",
#    "multi/ml_tree",
#    "cs/cs-2","cs/cs-4","cs/cs-8",
#    "multi-cs/cs-2","multi-cs/cs-4","multi-cs/cs-8",
#    "flows/base",
#    "fast/base",
]

for folder in folders:
    for asic_conf in ["", "oneone"]:
        for scenario in ["web", "hadoop"]:
            for arch in architectures:
                print(f"./example/runs/{folder} , {arch} , {scenario} ")
                commands.extend(run_scenario(
                    f"./example/runs/{folder}", arch, scenario, folder, conf=asic_conf))


for folder in folder_cust:
    for asic_conf in ["", "oneone"]:
        for arch in architectures:
            print(f"./example/runs/{folder} , {arch} , {asic_conf} ")
            commands.extend(run_scenario(
                f"./example/runs/{folder}", arch, "" , folder, conf=asic_conf))


print(f"Number of commands: {len(commands)}")

for command in commands:
    print(command)
    subprocess.call(command, shell=True)
    while check_screens() >= MAX_Screen:
        time.sleep(60)


while check_screens() != 0:
    time.sleep(60)
