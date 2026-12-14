package ch.ethz.systems.netbench.ext.ecmp;
import ch.ethz.systems.netbench.core.network.Event;
/**
 * Event for reconfiguring the OCS
 */
public class OcsReconfEvent extends Event {

    private final OcsSwitch OCSdevice;
    private final boolean calculate;

    /**
     * Constructor for the OCS reconfiguration event.
     *
     * @param timeFromNowNs             Time in simulation nanoseconds from now
     * @param arrivalNetworkDevice      Network device at which the packet arrives
     * @param calculate                 Decides if mapping is computed or applied
     */
    public OcsReconfEvent(long timeFromNowNs, OcsSwitch OCSdevice, boolean calculate) {
        super(timeFromNowNs);
        this.OCSdevice = OCSdevice;
        this.calculate = calculate;
    }

    @Override
    public void trigger() {
        if (calculate){
            OCSdevice.calc_reconf();
        }else{
            OCSdevice.apply_reconf();
        }
    }

    @Override
    public String toString() {
        return "OCSReconfEvent<" + OCSdevice.getIdentifier() + ", " + this.getTime() + ", " + ">";
    }

}
