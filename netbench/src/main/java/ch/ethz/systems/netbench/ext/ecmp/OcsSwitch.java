package ch.ethz.systems.netbench.ext.ecmp;

import java.io.BufferedWriter;
import java.io.FileWriter;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Random;

import ch.ethz.systems.netbench.core.Simulator;
import ch.ethz.systems.netbench.core.log.SimulationLogger;
import ch.ethz.systems.netbench.core.network.Backplane;
import ch.ethz.systems.netbench.core.network.Intermediary;
import ch.ethz.systems.netbench.core.network.NetworkDevice;
import ch.ethz.systems.netbench.core.network.OutputPort;
import ch.ethz.systems.netbench.core.network.Packet;
import ch.ethz.systems.netbench.core.network.TransportLayer;
import ch.ethz.systems.netbench.ext.basic.TcpHeader;

public class OcsSwitch extends NetworkDevice implements EcmpSwitchRoutingInterface {

    // Routing table
    protected final List<List<Integer>> destinationToNextSwitch;
    public int cnt = 0;
    public List<List<Long>> TM;
    public boolean TMflag = true;
    public long reconfigureInterval = 1000000;
    public long reconfigureDelay = 1000;
    public List<Integer> mapping;
    public List<Integer> next_mapping;
    public List<Integer> asic_mapping;
    public int no_asic;
    public String AsicConfig;
    public long[][] count_inbetween;
    public long count_inbetween_sum = 0;
    public long count_inbetween_dst = 0;
    public long count_total = 0;
    public Random rand;
    public int no_backplane = 4;
    public Backplane[][] Backplanes;
    protected boolean no_reconf;
    protected boolean noECMP;
    protected long offset;
    private final int bundle;
    private final int circuit_switches;
    private int compute_delay = 10000;

    /**
     * Constructor for ECMP switch.
     *
     * @param identifier     Network device identifier
     * @param transportLayer Underlying server transport layer instance (set null,
     *                       if none)
     * @param n              Number of network devices in the entire network (for
     *                       routing table size)
     * @param intermediary   Flowlet intermediary instance (takes care of hash
     *                       adaptation for flowlet support)
     */

    public OcsSwitch(int identifier, TransportLayer transportLayer, int n, Intermediary intermediary, boolean noECMP,
            long ReconfDelay, long ReconfInterval, int No_ASIC, long BackplaneDelay, long BackplaneBitPerNs,
            long BackplaneQueuesize, int No_Backplanes, boolean NoReconf, String AsicConfig, int Bundle,
            int CircuitSwitches) {
        super(identifier, transportLayer, intermediary);
        this.destinationToNextSwitch = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            this.destinationToNextSwitch.add(new ArrayList<>());
        }
        this.TM = new ArrayList<List<Long>>();
        this.reconfigureDelay = ReconfDelay;
        this.reconfigureInterval = ReconfInterval;
        this.compute_delay = Math.min((int) this.reconfigureInterval, compute_delay);
        this.no_reconf = NoReconf;
        this.AsicConfig = AsicConfig;
        this.noECMP = noECMP;
        this.bundle = Bundle;
        this.circuit_switches = CircuitSwitches;
        this.no_asic = No_ASIC;
        this.no_backplane = No_Backplanes;
        this.rand = new Random(this.identifier);
        this.offset = this.rand.nextInt((int) Math.min(this.reconfigureInterval, 100000));
        Simulator.registerEvent(new OcsReconfEvent(this.offset, this, true));
        this.Backplanes = new Backplane[this.no_asic][this.no_backplane];
        this.count_inbetween = new long[this.no_asic][this.no_asic];

        for (int asic_i = 0; asic_i < this.no_asic; asic_i++) {
            for (int asic_j = 0; asic_j < this.no_asic; asic_j++) {
                this.count_inbetween[asic_i][asic_j] = 0;

                if (asic_i == asic_j) {
                    for (int i = 0; i < this.no_backplane; i++) {
                        this.Backplanes[asic_i][i] = new Backplane(this, BackplaneDelay,
                                BackplaneBitPerNs / this.no_backplane, BackplaneQueuesize / this.no_backplane, asic_i,
                                asic_j);
                    }
                }
            }
        }
    }

    /**
     * Reconfigure the OCS
     */
    public void calc_reconf() {
        boolean changed = false;
        if (connectedTo.size() > 1 && this.TMflag == false) {
            if (this.no_reconf || this.count_total == 0) {
                // System.out.println("No reconfiguration");
            } else {

                this.next_mapping = calculate_mapping();
                for (int i = 0; i < this.mapping.size(); i++) {
                    if (this.mapping.get(i).intValue() != this.next_mapping.get(i).intValue()) {
                        changed = true;
                    }
                }
                Simulator.registerEvent(new OcsReconfEvent(this.compute_delay, this, false));
            }

            write_TM(changed);
            
        }
        
        Simulator.registerEvent(new OcsReconfEvent(this.reconfigureInterval, this, true));

    }

    public void apply_reconf() {
        if(this.identifier == 0){
            System.out.println("Time apply reconf: " + Simulator.getCurrentTime());
            //System.out.print("Mapping: ");
        }

        for (int i = 0; i < this.mapping.size(); i++) {
            if (this.mapping.get(i).intValue() != this.next_mapping.get(i).intValue()) {
                this.targetIdToNetworkDevice.get(connectedTo.get(i)).targetIdToOutputPort.get(this.identifier)
                        .stop(this.reconfigureDelay);
            }
            this.mapping.set(i,this.next_mapping.get(i));
            if(this.identifier == 0){
                System.out.print(" " +  this.mapping.get(i));
            }
        }

    }    

    @Override
    public void receive(Packet genericPacket) {

        // Convert to TCP packet
        TcpHeader tcpHeader = (TcpHeader) genericPacket;

        // Check if it has arrived
        if (tcpHeader.getDestinationId() == this.identifier) {
            // Hand to the underlying server
            this.passToIntermediary(genericPacket); // Will throw null-pointer if this network device does not have a
                                                    // server attached to it

        } else {

            if (this.TMflag) {
                if (this.connectedTo.size() > 1) {
                    initiate_TM();
                }
            }
            // Forward to the next switch
            List<Integer> possibilities = destinationToNextSwitch.get(tcpHeader.getDestinationId());

            if (genericPacket.getLastHopId() != identifier) {

                int outport;
                if (noECMP) {
                    outport = this.connectedTo.indexOf(
                            possibilities.get((tcpHeader.getSourceId()) % possibilities.size()));
                } else {
                    outport = this.connectedTo
                            .indexOf(possibilities.get(tcpHeader.getHash(this.identifier) % possibilities.size()));
                }

                if (genericPacket.getLastHopId() == -1) {
                    genericPacket.setLastHopId(tcpHeader.getSourceId());
                }
                int inport = this.connectedTo.indexOf(genericPacket.getLastHopId());

                if (connectedTo.size() > 1) {
                    record_TM(genericPacket, possibilities, inport, outport);
                    genericPacket.setLastHopId(identifier);
                    count_total += genericPacket.getSizeBit();

                    if (mapping.get(inport).intValue() != asic_mapping.get(outport).intValue()) {

                        this.count_inbetween_sum += genericPacket.getSizeBit();
                        this.count_inbetween[mapping.get(inport)][asic_mapping.get(outport)] += genericPacket.getSizeBit();
                        int backplane_lane = (tcpHeader.getHash(this.identifier)) % this.no_backplane;
                        this.Backplanes[asic_mapping.get(outport)][backplane_lane].enqueue(genericPacket);
                        return;
                    }

                }
            } else {
                count_inbetween_dst += genericPacket.getSizeBit();
            }

            if (noECMP) {
                this.targetIdToOutputPort
                        .get(possibilities.get((tcpHeader.getSourceId()) % possibilities.size()))
                        .enqueue(genericPacket);
            } else {
                this.targetIdToOutputPort
                        .get(possibilities.get(tcpHeader.getHash(this.identifier) % possibilities.size()))
                        .enqueue(genericPacket);
            }

        }

    }

    private long[][] calculate_TM_asic() {
        long[][] TM_asic = new long[(int) this.connectedTo.size()/this.bundle][(int) this.no_asic];
        for (int i = 0; i < this.connectedTo.size()/this.bundle; i++) {
            for (int j = 0; j < this.connectedTo.size(); j++) {
                for (int k=0; k < this.bundle; k++){
                    int row = this.asic_mapping.get(j);
                    TM_asic[i][row] += this.TM.get(i*this.bundle+k).get(j);
                }
            }
        }
        for (int i = 0; i < this.connectedTo.size() / this.bundle; i++) {
            long row_sum = 0;
            for (int j = 0; j < this.no_asic; j++) {
                row_sum += TM_asic[i][j];
            }
            for (int j = 0; j < this.no_asic; j++) {
                TM_asic[i][j] = TM_asic[i][j] - (row_sum - TM_asic[i][j]);
            }
        }
        return TM_asic;
    }

    private int[] calculate_cs_mapping(){
        int[] cs_mapping = new int[this.connectedTo.size()];
        for (int i=0; i < this.connectedTo.size(); i++){
            cs_mapping[i] = ((i * this.no_asic * this.circuit_switches) / this.connectedTo.size()) % this.circuit_switches;
            //System.out.println("cs_mapping[" + i + "]:" + cs_mapping[i]);
        }
        return cs_mapping;
    }

    private List<Integer> calculate_mapping() {
        List<Integer> mapping = new ArrayList<>();
        for (int i = 0; i < this.connectedTo.size(); i++) {
            mapping.add(i, null);
        }
        
        int[] cs_mapping = calculate_cs_mapping();
        long[][] TM_asic = calculate_TM_asic();

        for (int cs = 0; cs < this.circuit_switches; cs++) {
            int[] count = new int[this.no_asic];
            int sum_count = 0;

            for (int i = 0; i < this.connectedTo.size(); i++) {
                if (cs_mapping[i] != cs) continue;
                count[this.asic_mapping.get(i)] += 1;
                sum_count += 1;
            }

           

            while (sum_count > 0) {
                long max = Long.MIN_VALUE;
                int in = -1;
                int out = -1;

                for (int i = 0; i < this.connectedTo.size() / this.bundle; i++) {
                    for (int j = 0; j < this.no_asic; j++) {
                        if (cs_mapping[i] != cs) continue;
                        long sum = TM_asic[i][j];

                        if (sum > max && mapping.get(i * this.bundle) == null && count[j] > 0) {
                            max = sum;
                            in = i * this.bundle;
                            out = j;
                        }
                    }
                }
               
                for (int k = 0; k < this.bundle; k++) {
                    mapping.set(in + k, out);
                    count[out] = count[out] - 1;
                }
                sum_count = 0;
                for (int asic_idx = 0; asic_idx < this.no_asic; asic_idx++) {
                    sum_count += count[asic_idx];
                }
            }
        }

        return mapping;
    }

    private void record_TM(Packet genericPacket, List<Integer> possibilities, int inport, int outport) {

        if (inport == -1 || outport == -1) {
            throw new IllegalArgumentException("Cannot find the port");
        } else {
            this.TM.get(inport).set(outport, this.TM.get(inport).get(outport) + (long) genericPacket.getSizeBit() / 8);
        }
    }

    private void init_asic_mapping() {
        this.asic_mapping = new ArrayList<Integer>();
        switch (AsicConfig) {
            case "standard":
                for (int i = 0; i < this.connectedTo.size(); i++) {
                    this.asic_mapping.add(i * this.no_asic / this.connectedTo.size() % this.no_asic);
                }
                break;
            case "oneone":
                for (int i = 0; i < this.connectedTo.size(); i++) {
                    this.asic_mapping.add((i / this.bundle) % this.no_asic);
                }
                break;
            case "inverse":
                for (int i = 0; i < this.connectedTo.size(); i++) {
                    this.asic_mapping.add((this.no_asic - 1) - (i / (this.connectedTo.size() / this.no_asic)));
                }
        }
    }

    private void initiate_TM() {
        for (int i = 0; i < this.connectedTo.size(); i++) {
            this.TM.add(new ArrayList<Long>());
            for (int j = 0; j < this.connectedTo.size(); j++) {
                this.TM.get(i).add((long) 0);
            }
        }
        this.TMflag = false;
        init_asic_mapping();
        this.mapping = new ArrayList<Integer>();
        this.next_mapping = new ArrayList<Integer>();
        for (int i = 0; i < this.asic_mapping.size(); i++) {
            this.mapping.add(i, this.asic_mapping.get(i));
            this.next_mapping.add(i, this.asic_mapping.get(i));
        }

    }

    private void write_TM(boolean changed) {
        System.out.println("Device:" + Integer.toString(this.identifier) + ",Time:"
                    + Long.toString(Simulator.getCurrentTime()) + "," 
                    + Float.toString((float) this.count_inbetween_sum / (float) this.reconfigureInterval) + ","
                    + Float.toString((float) this.count_inbetween_dst / (float) this.reconfigureInterval) + ","
                    + Float.toString((float) this.count_total / (float) this.reconfigureInterval));

        if (this.count_total == 0 || (Simulator.getCurrentTime() - this.offset) % 1000 != 0) {
            if (this.count_total != 0) {
                for (int i = 0; i < connectedTo.size(); i++) {
                    for (int j = 0; j < connectedTo.size(); j++) {
                        this.TM.get(i).set(j, (long) 0);
                    }
                }
            }

            for (int i = 0; i < this.no_asic; i++) {
                for (int j = 0; j < this.no_asic; j++) {
                    this.count_inbetween[i][j] = 0;
                }
            }
            this.count_inbetween_sum = 0;
            this.count_inbetween_dst = 0;
            this.count_total = 0;
            return;
        }
        if (this.identifier % 64 < 2) {
            try {
                String fileName = "./test/output_" + Integer.toString(this.identifier) + ".txt";
                BufferedWriter writer = new BufferedWriter(new FileWriter(fileName, true));
                writer.write("time: " + Long.toString(Simulator.getCurrentTime()) + "\t" + "changed: "
                        + Boolean.toString(changed) + " Static: " + Boolean.toString(this.no_reconf) + "\n");
                writer.write("inbetween total: "
                        + Float.toString((float) this.count_inbetween_sum / (float) this.reconfigureInterval) + "\n");

                for (int i = 0; i < this.no_asic; i++) {
                    for (int j = 0; j < this.no_asic; j++) {
                        if (i != j) {
                            writer.write(i + "->" + j + ": "
                                    + Float.toString(
                                            (float) this.count_inbetween[i][j] / (float) this.reconfigureInterval)
                                    + "; ");
                        }
                    }
                }
                writer.write("\n");
                for (int i = 0; i < this.no_asic; i++) {
                    writer.write("buf " + Integer.toString(i) + ": [");
                    for (int k = 0; k < this.no_backplane; k++) {
                        writer.write(this.Backplanes[i][k].getBufferOccupiedBits() + " ");
                    }
                    writer.write("] \n");
                }
                writer.write("inbetween arrives: "
                        + Float.toString((float) count_inbetween_dst / (float) this.reconfigureInterval) + "\n");
                writer.write("\n");
                writer.write("total: " + Float.toString((float) count_total / (float) this.reconfigureInterval) + "\n");

                writer.write("map in: \t");
                for (int i = 0; i < this.next_mapping.size(); i++) {
                    writer.write(Integer.toString(this.next_mapping.get(i)) + "\t");
                }
                writer.write("\n");
                writer.write("map out: \t");
                for (int i = 0; i < asic_mapping.size(); i++) {
                    writer.write(Integer.toString(asic_mapping.get(i)) + "\t");
                }
                writer.write("\n");
                if (this.circuit_switches > 1){
                    writer.write("cs map: \t");
                    int [] cs_mapping = calculate_cs_mapping();
                    for (int i = 0; i < connectedTo.size(); i++) {
                        writer.write(Long.toString(cs_mapping[i]) + "\t");
                    }
                    writer.write("\n");
                }
                writer.write("ports out: \t");
                for (int i = 0; i < connectedTo.size(); i++) {
                    writer.write(Long.toString(connectedTo.get(i)) + "\t");
                }
                writer.write("\n\t\t");
                for (int i = 0; i < connectedTo.size(); i++) {
                    writer.write(Long.toString(this.connectedTo.get(i)) + "\t");
                    for (int j = 0; j < connectedTo.size(); j++) {
                        writer.write(Long.toString(this.TM.get(i).get(j)) + "\t");
                        this.TM.get(i).set(j, (long) 0);
                    }
                    writer.write("\n\t\t");
                }
                writer.write("\n\n\n");
                writer.close();

            } catch (IOException e) {
                e.printStackTrace();
            }
        } else {
            for (int i = 0; i < connectedTo.size(); i++) {
                for (int j = 0; j < connectedTo.size(); j++) {
                    this.TM.get(i).set(j, (long) 0);
                }
            }
        }

        for (int i = 0; i < this.no_asic; i++) {
            for (int j = 0; j < this.no_asic; j++) {
                this.count_inbetween[i][j] = 0;
            }
        }
        this.count_inbetween_sum = 0;
        this.count_inbetween_dst = 0;
        this.count_total = 0;

    }

    @Override
    public void receiveFromIntermediary(Packet genericPacket) {
        receive(genericPacket);
    }

    /**
     * Add another hop opportunity to the routing table for the given destination.
     *
     * @param destinationId Destination identifier
     * @param nextHopId     A network device identifier where it could go to next
     *                      (must have already been added
     *                      as connection via {@link #addConnection(OutputPort)},
     *                      else will throw an illegal
     *                      argument exception.
     */
    @Override
    public void addDestinationToNextSwitch(int destinationId, int nextHopId) {

        // Check for not possible identifier
        if (!connectedTo.contains(nextHopId)) {
            throw new IllegalArgumentException(
                    "Cannot add hop to a network device to which it is not connected (" + nextHopId + ")");
        }

        // Check for duplicate
        List<Integer> current = this.destinationToNextSwitch.get(destinationId);
        if (current.contains(nextHopId)) {
            throw new IllegalArgumentException(
                    "Cannot add a duplicate next hop network device identifier (" + nextHopId + ")");
        }

        // Add to current ones
        current.add(nextHopId);

    }

    @Override
    public String toString() {
        StringBuilder builder = new StringBuilder();
        builder.append("ValiantSwitch<id=");
        builder.append(getIdentifier());
        builder.append(", connected=");
        builder.append(connectedTo);
        builder.append(", routing: ");
        for (int i = 0; i < destinationToNextSwitch.size(); i++) {
            if (i != 0) {
                builder.append(", ");
            }
            builder.append(i);
            builder.append("->");
            builder.append(destinationToNextSwitch.get(i));
        }
        builder.append(">");
        return builder.toString();
    }

}
