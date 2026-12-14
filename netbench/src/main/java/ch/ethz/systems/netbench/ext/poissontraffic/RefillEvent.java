package ch.ethz.systems.netbench.ext.poissontraffic;
import ch.ethz.systems.netbench.core.network.Event;
import ch.ethz.systems.netbench.core.run.traffic.TrafficPlanner;
/**
 * Event for reconfiguring the OCS
 */
public class RefillEvent extends Event {

    private final TrafficPlanner planner;
    /**
     * Constructor for the OCS reconfiguration event.
     *
     * @param timeFromNowNs             Time in simulation nanoseconds from now
     * @param arrivalNetworkDevice      Network device at which the packet arrives
     * @param calculate                 Decides if mapping is computed or applied
     */
    public RefillEvent(long timeFromNowNs, TrafficPlanner planner) {
        super(timeFromNowNs);
        this.planner = planner;
    }

    @Override
    public void trigger() {
        this.planner.createPlan(0);
    }

    @Override
    public String toString() {
        return "RefillEvent<" + this.getTime() + ", " + ">";
    }

}