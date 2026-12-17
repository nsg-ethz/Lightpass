#!/bin/bash



for i in {1..8} 
do
    echo "${i} ${1}"
    ssh rank${i} "$1";

done
	
