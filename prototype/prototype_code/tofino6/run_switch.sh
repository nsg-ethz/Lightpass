#!/bin/bash

source /data/set_sde_9.13.0.sh

screen -X -S tofino quit

screen -S tofino -d -m $SDE/run_switchd.sh -p simple_router &

sleep 20

$SDE/run_bfshell.sh -f ~/lightpass-prototype/tofino6/ports_setup.cmd --no-status

$SDE/run_bfshell.sh -b ~/lightpass-prototype/tofino6/simple_router_controller.py
