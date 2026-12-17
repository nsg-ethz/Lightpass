from netaddr import IPAddress, EUI

##############################################################################################
################################## Populating Table Entries ##################################
##############################################################################################

ports = [184,168,144,128,176,160,152,136]
backplane_port_0 = [132,148,164,180]
backplane_port_1 = [140,156,172,188]

rules_ipv4_send = {}

for out in range(0,4):
    for inp in range(0, 4):
        rules_ipv4_send[(IPAddress(f"10.0.0.{out+1}"),ports[inp])] = {'port': ports[out]}
    
for out in range(4,8):
    for inp in range(4, 8):
        rules_ipv4_send[(IPAddress(f"10.0.0.{out+1}"),ports[inp])] = {'port': ports[out]}
        
for out in range(0,4):
    for port in backplane_port_0:
        rules_ipv4_send[(IPAddress(f"10.0.0.{out+1}"), port)] = {'port': ports[out]}
    

for out in range(4,8):
    for port in backplane_port_1:
        rules_ipv4_send[(IPAddress(f"10.0.0.{out+1}"), port)] = {'port': ports[out]}


rules_ipv4_backplane = {}

for out in range(0,4):
    for inp in range(4, 8):
        rules_ipv4_backplane[(IPAddress(f"10.0.0.{out+1}"), ports[inp])] = {'port': backplane_port_1[inp%4]}

for out in range(4,8):
    for inp in range(0, 4):
        rules_ipv4_backplane[(IPAddress(f"10.0.0.{out+1}"), ports[inp])] = {'port': backplane_port_0[inp%4]}




##############################################################################################
################################## Populating Table Entries ##################################
##############################################################################################

p4 = bfrt.simple_router.pipe
Ingress = p4.Ingress
Egress = p4.Egress


Ingress.ipv4_route.clear()
for key in rules_ipv4_send:
    Ingress.ipv4_route.add_with_send(*key, **rules_ipv4_send[key])

for key in rules_ipv4_backplane:
    Ingress.ipv4_route.add_with_backplane(*key, **rules_ipv4_backplane[key])



bfrt.complete_operations()

