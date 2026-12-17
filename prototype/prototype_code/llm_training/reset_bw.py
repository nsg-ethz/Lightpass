
all_ports = [128,136,144,152,160,168,176,184,132,140,148,156,164,172,180,188]

p4 = bfrt.tf1


for port in all_ports:
    p4.tm.port.sched_cfg.mod(dev_port=port,max_rate_enable=False)
    p4.tm.port.sched_shaping.mod(dev_port=port,unit="BPS",max_rate=100040002,max_burst_size=16384)


