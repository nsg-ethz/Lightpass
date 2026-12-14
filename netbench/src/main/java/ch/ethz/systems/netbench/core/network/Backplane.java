package ch.ethz.systems.netbench.core.network;

import ch.ethz.systems.netbench.core.Simulator;
import ch.ethz.systems.netbench.core.log.PortLogger;
import ch.ethz.systems.netbench.core.log.SimulationLogger;
import ch.ethz.systems.netbench.ext.basic.IpHeader;
import ch.ethz.systems.netbench.ext.basic.PerfectSimpleLink;

import java.util.Queue;
import java.util.concurrent.LinkedBlockingQueue;

/**
 * Abstraction for an output port on a network device.
 *
 * There is no corresponding InputPort class, as the output
 * port already forces a rate limit. OutputPort's subclasses
 * are forced to handle the enqueuing of packets, and are allowed
 * to drop packets depending on their own drop strategy to handle
 * congestion at the port (e.g. tail-drop, RED, ...).
 */
public class Backplane{

    // Internal state
    private boolean isSending;          // True iff the output port is using the medium to send a packet
    private final Queue<Packet> queue;  // Current queue of packets to send
    private long bufferOccupiedBits;    // Amount of bits currently occupied of the buffer

    // Constants
    private final int ownId;                            // Own network device identifier
    private final NetworkDevice NetworkDevice;       // Network device this output port is attached to
    private final Link link;                            // Link type, defines latency and bandwidth of the medium
                                                        // that the output port uses
    private final long maxQueueSizeBits;
    private final long ecnThresholdKBits;
    final int srcASIC;
    final int dstASIC;
    private long LeftoverBits = 0;

    // Logging utility
    // private final PortLogger logger;

    /**
     * Constructor.
     *
     * @param ownNetworkDevice      Source network device to which this output port is attached
     * @param targetNetworkDevice   Target network device that is on the other side of the link
     * @param link                  Link that this output ports solely governs
     * @param queue                 Queue that governs how packet are stored queued in the buffer
     */
    public Backplane(NetworkDevice NetworkDevice,long delayNs, long bandwidthBitPerNs,long maxQueueSizeBytes, int srcASIC, int dstASIC) {

        // State
        this.queue = new LinkedBlockingQueue<Packet>();
        this.maxQueueSizeBits = maxQueueSizeBytes * 8L;
        this.ecnThresholdKBits = this.maxQueueSizeBits / 4;
        this.isSending = false;
        this.link = new PerfectSimpleLink(delayNs,bandwidthBitPerNs);
        this.bufferOccupiedBits = 0;

        // References
        this.NetworkDevice = NetworkDevice;
        this.ownId = this.NetworkDevice.getIdentifier();
        this.srcASIC = srcASIC;
        this.dstASIC = dstASIC;
        // Logging
        //this.logger = new PortLogger(this);

    }

    /**
     * Enqueue the given packet for sending.
     * There is no guarantee that the packet is actually sent,
     * as the queue buffer's limit might be reached.
     *
     * @param packet    Packet instance
     */
    public void enqueue(Packet packet) {

        // Convert to IP packet
        IpHeader ipHeader = (IpHeader) packet;

        if (getBufferOccupiedBits() >= ecnThresholdKBits) {
            ipHeader.markCongestionEncountered();
        }

        // Tail-drop enqueue
        if (getBufferOccupiedBits() + ipHeader.getSizeBit() <= maxQueueSizeBits) {
            guaranteedEnqueue(packet);
        } else {
            SimulationLogger.increaseStatisticCounter("PACKETS_DROPPED_BACKPLANE_"+this.ownId);
            if (ipHeader.getSourceId() == this.getOwnId()) {
                SimulationLogger.increaseStatisticCounter("PACKETS_DROPPED_AT_SOURCE_BACKPLANE");
            }
        }
    }

    /**
     * Enqueue the given packet.
     *
     * @param packet    Packet instance
     */
    protected final void guaranteedEnqueue(Packet packet) {

        // If it is not sending, then the queue is empty at the moment,
        // so this packet can be immediately send
        if (!isSending) {

            // Link is now being utilized
            //logger.logLinkUtilized(true);

            // Add event when sending is finished
            Simulator.registerEvent(new BackplaneDispatchedEvent(
                    (packet.getSizeBit() + this.LeftoverBits) / link.getBandwidthBitPerNs(),
                    packet,
                    this
            ));

            this.LeftoverBits = (packet.getSizeBit() + this.LeftoverBits) % link.getBandwidthBitPerNs();

            // It is now sending again
            isSending = true;

        } else { // If it is still sending, the packet is added to the queue, making it non-empty
            bufferOccupiedBits += packet.getSizeBit();
            queue.add(packet);
            //logger.logQueueState(queue.size(), bufferOccupiedBits);
        }

    }

    /**
     * Called when a packet has actually been send completely.
     * In response, register arrival event at the destination network device,
     * and starts sending another packet if it is available.
     *
     * @param packet    Packet instance that was being sent
     */
    void dispatch(Packet packet) {

        // Finished sending packet, the last bit of the packet should arrive the link-delay later
        if (!link.doesNextTransmissionFail(packet.getSizeBit())) {
            Simulator.registerEvent(
                    new PacketArrivalEvent(
                            link.getDelayNs(),
                            packet,
                            NetworkDevice
                    )
            );
        }

        // Again free to send other packets
        isSending = false;

        // Check if there are more in the queue to send
        if (!queue.isEmpty()) {

            // Pop from queue
            Packet packetFromQueue = queue.poll();
            decreaseBufferOccupiedBits(packetFromQueue.getSizeBit());
            //logger.logQueueState(queue.size(), bufferOccupiedBits);

            // Register when the packet is actually dispatched
            Simulator.registerEvent(new BackplaneDispatchedEvent(
                    (packetFromQueue.getSizeBit() + this.LeftoverBits) / link.getBandwidthBitPerNs(),
                    packetFromQueue,
                    this
            ));
      
            this.LeftoverBits = (packetFromQueue.getSizeBit() + this.LeftoverBits) % link.getBandwidthBitPerNs();
            // It is sending again
            isSending = true;

        } else {

            // If the queue is empty, nothing will be sent for now
            //logger.logLinkUtilized(false);

        }

    }

    /**
     * Return the network identifier of its own device (to which this output port is attached to).
     *
     * @return  Own network device identifier
     */
    public int getOwnId() {
        return ownId;
    }

    /**
     * Return the network device where this ports originates from.
     *
     * @return  Own network device
     */
    public NetworkDevice getOwnDevice(){
        return NetworkDevice;
    }

    /**
     * Retrieve size of the queue in packets.
     *
     * @return  Queue size in packets
     */
    public int getQueueSize() {
        return queue.size();
    }

    /**
     * Determine the amount of bits that the buffer occupies.
     *
     * @return  Bits currently occupied in the buffer of this output port.
     */
    public long getBufferOccupiedBits() {
        return bufferOccupiedBits;
    }

    @Override
    public String toString() {
        return  "Backplane<" +
                    ownId +
                    ", link: " + link +
                    ", occupied: " + bufferOccupiedBits +
                    ", queue size: " + getQueueSize() +
                ">";
    }

    /**
     * Retrieve the queue used in the output port.
     *
     * NOTE: adapting the queue will most likely result in strange values
     *       in the port queue state log.
     *
     * @return  Queue instance
     */
    protected Queue<Packet> getQueue() {
        return queue;
    }

    /**
     * Change the amount of bits occupied in the buffer with a delta.
     *
     * NOTE: adapting the buffer occupancy counter from your own implementation
     *       will most likely result in strange values in the port queue state log.
     *
     * @param deltaAmount    Amount of bits to from the current occupied counter
     */
    protected void decreaseBufferOccupiedBits(long deltaAmount) {
        bufferOccupiedBits -= deltaAmount;
        assert(bufferOccupiedBits >= 0);
    }

}
