import sys

output_file = sys.argv[1]
f_out = open(output_file,"w+")

filename = sys.argv[2]
f = open(filename,"r")


with open(filename,"r") as file:
    current_load = float(file.readlines()[-1].split(" ")[1])

new_load = float(sys.argv[3]) #0.4
offset = int(sys.argv[4])
scale_arrival = float(current_load)/float(new_load)

line = f.readline()
servers = int(line.split()[0])
flows = int(line.split()[1])
print(f"#Servers: {servers}, #Flows {flows}")
translated_flows = []

lines = f.readlines()
for i in range(flows):
    line = lines[i]
    if len(line.split(":")) < 2:
            print(line)
    size = int(float(line.split(":")[1]) * 10**6)
    flow_info = line.split(":")[0].split()
    time = int(float(flow_info[1])*scale_arrival*10**6)
    src = int(flow_info[3]) + offset
    dst = int(flow_info[5]) + offset
    if src == dst:
        continue
    translated_flows.append(f"({time},{src},{dst},{size})")

str = ";\n".join(translated_flows) + ";"
f_out.write(str)

f_out.close()
f.close()

