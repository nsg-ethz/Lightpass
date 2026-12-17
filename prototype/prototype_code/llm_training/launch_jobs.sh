#!/bin/bash
set -e

SCRIPT_DIR="/home/roellinl/ml/test"
SCRIPT="hf_test2.py"
OUTPUT_LOG="torchrun_no_prio.log"

launch () {
    HOST=$1
    NODE_RANK=$2
    MASTER_ADDR=$3
    MASTER_PORT=$4
    NNODES=$5

    ssh "$HOST" "
        source /home/roellinl/venv/bin/activate &&
        cd /home/roellinl/ml/test &&
	export HUGGINGFACEHUB_API_TOKEN="add token here" &&
	export NCCL_SOCKET_IFNAME=enp9 &&
        nohup torchrun \
            --nnodes=$NNODES \
            --node_rank=$NODE_RANK \
            --nproc_per_node=1 \
            --master_addr=$MASTER_ADDR \
            --master_port=$MASTER_PORT \
            $SCRIPT & 
    " &
}

##############################
# Job A
##############################

launch rank1 0 10.0.0.1 29500 8
launch rank5 1 10.0.0.1 29500 8
launch rank2 2 10.0.0.1 29500 8
launch rank6 3 10.0.0.1 29500 8
launch rank3 4 10.0.0.1 29500 8
launch rank7 5 10.0.0.1 29500 8
launch rank4 6 10.0.0.1 29500 8
launch rank8 7 10.0.0.1 29500 8

##############################
# Job B
##############################

#launch rank2 0 10.0.0.2 29501 2
#launch rank6 1 10.0.0.2 29501 2

##############################
# Job C
##############################

#launch rank3 0 10.0.0.3 29502 2
#launch rank7 1 10.0.0.3 29502 2

##############################
# Job D
##############################

#launch rank4 0 10.0.0.4 29503 2
#launch rank8 1 10.0.0.4 29503 2

wait

echo "All jobs launched."
