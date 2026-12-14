package ch.ethz.systems.netbench.ext.poissontraffic;
import java.io.File;
import java.util.Map;
import java.util.Scanner;

import ch.ethz.systems.netbench.core.Simulator;
import ch.ethz.systems.netbench.core.log.SimulationLogger;
import ch.ethz.systems.netbench.core.network.TransportLayer;
import ch.ethz.systems.netbench.core.run.traffic.TrafficPlanner;

public class FromStringArrivalPlanner extends TrafficPlanner {

    private final String arrivals;
    private int index;

    /**
     * Constructor.
     *
     * @param idToTransportLayerMap     Maps a network device identifier to its corresponding transport layer
     * @param arrivals                  File name of arrival plan
     */
    public FromStringArrivalPlanner(Map<Integer, TransportLayer> idToTransportLayerMap, String arrivals) {
        super(idToTransportLayerMap);
        this.arrivals = arrivals;
        SimulationLogger.logInfo("Flow planner", "FROM_STRING_ARRIVAL_PLANNER(arrivals=" + arrivals + ")");
    }

    /**
     * Creates plan based on the given string:
     * (start_time, src_id, dst_id, flow_size_byte);(start_time, src_id, dst_id, flow_size_byte);...
     *
     * @param durationNs    Duration in nanoseconds
     */
    @Override
    public void createPlan(long durationNs) {
        String s;
        try{
            System.out.println("Refill: " + Simulator.getCurrentTime() +  "Index: " + index);
            File myObj = new File(arrivals);
            Scanner myReader = new Scanner(myObj);
            for (int i=0; i < index; i++){
                s = myReader.nextLine();
            }
            while (myReader.hasNextLine()){
                index++;
                s = myReader.nextLine();
                s = s.substring(1, s.length() - 2);
                String[] arrivalSpl = s.split(",");
                this.registerFlow(
                    Long.valueOf(arrivalSpl[0].trim())-Simulator.getCurrentTime(),
                    Integer.valueOf(arrivalSpl[1].trim()),
                    Integer.valueOf(arrivalSpl[2].trim()),
                    Long.valueOf(arrivalSpl[3].trim()));
                
                if (index%100000 == 0){
                    RefillEvent refill = new RefillEvent(Long.valueOf(arrivalSpl[0].trim())-Simulator.getCurrentTime()-1, this);
                    Simulator.registerEvent(refill);
                    break;
                }

            }
            myReader.close();
        }catch (Exception e) {
            e.printStackTrace();
            return;
        }

    }

}
