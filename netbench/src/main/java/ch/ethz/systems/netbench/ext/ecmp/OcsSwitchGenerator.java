package ch.ethz.systems.netbench.ext.ecmp;

import ch.ethz.systems.netbench.core.log.SimulationLogger;
import ch.ethz.systems.netbench.core.network.NetworkDevice;
import ch.ethz.systems.netbench.core.network.TransportLayer;
import ch.ethz.systems.netbench.core.run.infrastructure.IntermediaryGenerator;
import ch.ethz.systems.netbench.core.run.infrastructure.NetworkDeviceGenerator;

public class OcsSwitchGenerator extends NetworkDeviceGenerator {

    private final int numNodes;
    private final IntermediaryGenerator intermediaryGenerator;
    private final boolean noECMP;
    private final long ReconfDelay;
    private final long ReconfInterval;
    private final int No_ASIC;
    private final long BackplaneBitPerNs;
    private final long BackplaneQueuesize;
    private final int Backplanes;
    private final long BackplaneDelay;
    private final boolean NoReconf;
    private final String AsicConfig;
    private final int Bundle;
    private final int CircuitSwitches;


    public OcsSwitchGenerator(IntermediaryGenerator intermediaryGenerator, int numNodes, boolean noECMP, long ReconfDelay, long ReconfInterval, int No_ASIC, long BackplaneDelay, long BackplaneBitPerNs, long BackplaneQueuesize, int Backplanes, boolean NoReconf, String AsicConfig, int Bundle, int CircuitSwitches) {
        SimulationLogger.logInfo("Network device", "OCS_SWITCH(numNodes=" + numNodes + ")");

        // Standard fields
        this.numNodes = numNodes;
        this.intermediaryGenerator = intermediaryGenerator;
        this.noECMP = noECMP;
        this.ReconfDelay = ReconfDelay;
        this.ReconfInterval = ReconfInterval;
        this.No_ASIC = No_ASIC;
        this.BackplaneBitPerNs = BackplaneBitPerNs;
        this.BackplaneQueuesize = BackplaneQueuesize;
        this.Backplanes = Backplanes;
        this.BackplaneDelay = BackplaneDelay;
        this.NoReconf = NoReconf;
        this.AsicConfig = AsicConfig;
        this.Bundle = Bundle;
        this.CircuitSwitches = CircuitSwitches;

    }

    @Override
    public NetworkDevice generate(int identifier) {
        return this.generate(identifier, null);
    }

    @Override
    public NetworkDevice generate(int identifier, TransportLayer transportLayer) {
        return new OcsSwitch(identifier, transportLayer, numNodes, intermediaryGenerator.generate(identifier), noECMP, ReconfDelay, ReconfInterval, No_ASIC, BackplaneDelay, BackplaneBitPerNs, BackplaneQueuesize, Backplanes, NoReconf, AsicConfig, Bundle, CircuitSwitches);
    }

}
