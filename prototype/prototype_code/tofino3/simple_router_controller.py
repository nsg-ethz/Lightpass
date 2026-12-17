from netaddr import IPAddress, EUI

##############################################################################################
################################## Populating Table Entries ##################################
##############################################################################################

# This list of port numbers is passed as a multicast group used for L2-broadcasting (e.g. ARP).
ports_list = [
    128, 136, 144, 152, 160, 168, 176, 184, 188, 180, 172, 164, 148, 156, 132, 140, # 100G
]

#
# Usage:
#   IPAddress("A.B.C.D"):  {'port': <egress port number>},
rules_ipv4_route = {
    IPAddress("10.0.0.1"): {'port': 128},
    IPAddress("10.0.0.2"): {'port': 136},
    IPAddress("10.0.0.3"): {'port': 144},
    IPAddress("10.0.0.4"): {'port': 152},
    IPAddress("10.0.0.5"): {'port': 160},
    IPAddress("10.0.0.6"): {'port': 168},
    IPAddress("10.0.0.7"): {'port': 176},
    IPAddress("10.0.0.8"): {'port': 184},
}

# Note: The broadcast address "ff:ff:ff:ff:ff:ff" is handled already.
rules_l2_route = {
    EUI("08:c0:eb:6f:f5:26"): {'port': 128},
    EUI("08:c0:eb:6f:f5:27"): {'port': 136},
    EUI("08:c0:eb:6f:f4:ee") : {'port': 144},
    EUI("08:c0:eb:6f:f4:ef") : {'port': 152},
    EUI("08:c0:eb:6f:f5:1a") : {'port': 160},
    EUI("08:c0:eb:6f:f5:1b") : {'port': 168},
    EUI("08:c0:eb:6f:f5:0e") : {'port': 176},
    EUI("08:c0:eb:6f:f5:0f") : {'port': 184},
    EUI("00:02:00:00:03:00") : {'port': 192},
}




##############################################################################################
################################## Populating Table Entries ##################################
##############################################################################################

p4 = bfrt.simple_router.pipe
Ingress = p4.Ingress

# setting up multicast group to enable ARP
bfrt.pre.node.entry(
    MULTICAST_NODE_ID=0x01, # BROADCAST_MGID
    MULTICAST_RID=0xFFFF, # L2_MCAST_RID
    MULTICAST_LAG_ID=[],
    DEV_PORT=ports_list).push()
bfrt.pre.mgid.entry(
    MGID=0x01,
    MULTICAST_NODE_ID=[0x01],
    MULTICAST_NODE_L1_XID_VALID=[0],
    MULTICAST_NODE_L1_XID=[0]).push()


asic_map = {
    IPAddress("10.0.0.1"): {'asic': 0},
    IPAddress("10.0.0.2"): {'asic': 0},
    IPAddress("10.0.0.3"): {'asic': 0},
    IPAddress("10.0.0.4"): {'asic': 0},
    IPAddress("10.0.0.5"): {'asic': 1},
    IPAddress("10.0.0.6"): {'asic': 1},
    IPAddress("10.0.0.7"): {'asic': 1},
    IPAddress("10.0.0.8"): {'asic': 1},
}

Ingress.asic_mapping.clear()
for key in asic_map.keys():
    Ingress.asic_mapping.add_with_get_asic(key, **asic_map[key])
    print(key)
    print(asic_map[key])

Ingress.ipv4_route.clear()
for key in rules_ipv4_route:
    Ingress.ipv4_route.add_with_send(key, **rules_ipv4_route[key])
    print(key)
    print(rules_ipv4_route[key])
    
Ingress.l2_route.clear()
for key in rules_l2_route:
    Ingress.l2_route.add_with_send(key, **rules_l2_route[key])
    print(key)
    print(rules_l2_route[key])

Ingress.l2_route.add_with_broadcast(dst_addr=EUI("ff:ff:ff:ff:ff:ff"))


reg_table = bfrt.simple_router.pipe.MAPPING

ports = [128,136,144,152,160,168,176,184]
ASIC_port = [188,172,148,132,180,164,156,140]

for i, port in enumerate(ports):
    reg_table.mod(REGISTER_INDEX=port, f1=ASIC_port[i])
    print(port,ASIC_port[i])

bfrt.complete_operations()

