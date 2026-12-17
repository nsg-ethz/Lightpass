source /data/set_sde_9.13.0.sh

sudo rmmod bf_kpkt 2>/dev/null
sudo $SDE_INSTALL/bin/bf_kpkt_mod_load $SDE_INSTALL rx_ring_size=4096 tx_ring_size=4096 kpkt_tx_time_slice=2 kpkt_rx_time_slice=2

sudo ip link set dev ens1 up

sudo ip addr add 192.168.1.10/24 dev ens1

sudo arp -s 192.168.1.11 00:02:00:00:03:00
sudo ethtool -K ens1 rx off tx off gso off gro off lro off tso off sg off

sudo ip link set dev ens1 mtu 9000

source /data/set_sde_9.13.0.sh

/home/nsg/tools/p4_build.sh /home/nsg/lightpass-prototype/tofino6/simple_router.p4 --with-tofino
