# Lightpass Hardware Prototype

This is the code that was used for the hardware protoype evaluation of Lightpass.

The setup consists of 8 VMs containing one RTX 4000 Ada each, with 24 Cores(Threads) and 32 GB of RAM.
Each VM also has access to one interface of a ConnectX-6 2x100G NIC.
The NICs are connected directly using DAC cables to a Tofino (Edgecore DCS801), which is named tofino3 in the files.
Tofino3 provides the TM measurements and acts as the emulated circuit switch.
The second tofino (tofino6) is used just to forward packets based on the dst IP and emulates the two ASICs.




Ideally copy the whole folder onto both tofinos. You will most likely need to go through the scripts and adapt the file paths and configs to your particular setup.
To run the llm training from the paper look at the file `llm_training/run.py`. 
The hf_test2.py file needs to be on the VMs and the VMs must have the necessary Nvidia drivers and packages installed to run pytorch.


This is the cabling diagramm.
![Diagramm showing the cabling of the tofinos](diagram.jpg)


