/* -*- P4_16 -*- */

#include <core.p4>
#include <tna.p4>

/*************************************************************************
 ************* C O N S T A N T S    A N D   T Y P E S  *******************
**************************************************************************/

typedef bit<48> mac_addr_t;
typedef bit<32> ipv4_addr_t;
typedef bit<128> ipv6_addr_t;

// L2 broadcast to enable ARP
const MulticastGroupId_t BROADCAST_MGID = 0x01;
const ReplicationId_t L2_MCAST_RID = 0xFFFF;

// fixed constants
enum bit<9> port_t {
    CPU = 192,
    RECIRCULATE = 68
}

enum bit<16> ether_type_t {
    IPV4 = 0x0800,
    IPV6 = 0x86DD
}

enum bit<8> ip_protocol_t {
    ICMP = 1,
    TCP = 6,
    UDP = 17
}
enum bit<1> asic_t {
    ASIC_1 = 0,
    ASIC_2 = 1
}

// table sizes
#ifndef ROUTING_TABLE_SIZE
    #define ROUTING_TABLE_SIZE 1024
#endif

/*************************************************************************
 ***********************  H E A D E R S  *********************************
 *************************************************************************/

/*  Define all the headers the program will recognize             */
/*  The actual sets of headers processed by each gress can differ */

// internal header to let egress know whether this packet is mirrored or not


/* Standard ethernet header */
header ethernet_h {
    bit<48>		dst_addr;
    bit<48>		src_addr;
    ether_type_t	ether_type;
}

header ipv4_h {
    bit<4> version;
    bit<4> ihl;
    bit<6> dscp;
    bit<2> ecn;
    bit<16> total_len;
    bit<16> identification;
    bit<3> flags;
    bit<13> frag_offset;
    bit<8> ttl;
    bit<8> protocol;
    bit<16> hdr_checksum;
    ipv4_addr_t src_addr;
    ipv4_addr_t dst_addr;
}

header ipv4_options_t {
    varbit<320> data;
}

header ipv6_h {
    bit<4> version;
    bit<8> traffic_class;
    bit<20> flow_label;
    bit<16> payload_len;
    bit<8> next_hdr;
    bit<8> hop_limit;
    ipv6_addr_t src_addr;
    ipv6_addr_t dst_addr;
}

header tcp_h {
    bit<16> src_port;
    bit<16> dst_port;
    bit<32> seq_no;
    bit<32> ack_no;
    bit<4> data_offset;
    bit<4> res;
    bit<8> flags;
    bit<16> window;
    bit<16> checksum;
    bit<16> urgent_ptr;
}

header udp_h {
    bit<16> src_port;
    bit<16> dst_port;
    bit<16> len;
    bit<16> checksum;
}

header value_h {
    bit<32> key;
    bit<32> data;
    bit<16> op;
}

struct headers_t {
    ethernet_h		ethernet;
    ipv4_h		    ipv4;
    ipv4_options_t	ipv4_options;
    tcp_h               tcp;
    udp_h               udp;
    value_h             value;
}

/*************************************************************************
 *************************  M E T A D A T A  *****************************
 *************************************************************************/

struct metadata_t {
    bool		ipv4_checksum_err;	// true means there was a checksum error
    bit<16>         checksum_udp_tmp;
}


/*************************************************************************
 ***************************  P A R S E R  *******************************
 *************************************************************************/

parser IngressParser(packet_in	pkt,
	out	headers_t	hdr,
	out	metadata_t	meta,
    out ingress_intrinsic_metadata_t ig_intr_md)
{

    Checksum() udp_checksum;

    state start {
	// initializing metadata to some value
        pkt.extract(ig_intr_md);
		pkt.advance(PORT_METADATA_SIZE);
        transition parse_ethernet;
    }


    state parse_ethernet {
        pkt.extract(hdr.ethernet);
        transition select(hdr.ethernet.ether_type) {
            ether_type_t.IPV4:	parse_ipv4;
            //ether_type_t.IPV6:	parse_ipv6;
            default:  accept;
        }
    }

    state parse_ipv4 {
        pkt.extract(hdr.ipv4);
        transition parse_ipv4_options;
    }

    state parse_ipv4_options {
        pkt.extract(hdr.ipv4_options, (bit<32>)(((bit<32>)hdr.ipv4.ihl - 5) * 32));

        transition select(hdr.ipv4.protocol){
            ip_protocol_t.TCP: parse_tcp;
            ip_protocol_t.UDP: parse_udp;
            default: accept;
        }
    }

    state parse_tcp {
        pkt.extract(hdr.tcp);
        transition accept;
    }
    
    state parse_udp {
        pkt.extract(hdr.udp);
	    udp_checksum.subtract({hdr.udp.checksum});
        transition parse_value;
    }
    
    state parse_value{
        pkt.extract(hdr.value);
        udp_checksum.subtract({hdr.value.data});
        meta.checksum_udp_tmp = udp_checksum.get();
        transition accept;
    }
}

parser EgressParser(packet_in        pkt,
    /* User */
    out	headers_t	hdr,
    out	metadata_t	meta,
    /* Intrinsic */
    out egress_intrinsic_metadata_t eg_intr_md)
{

    /* This is a mandatory state, required by Tofino Architecture */
    state start {
	// initializing metadata to some value
        pkt.extract(eg_intr_md);
        //pkt.advance(PORT_METADATA_SIZE);
        transition parse_ethernet;
    }


    state parse_ethernet {
        pkt.extract(hdr.ethernet);
        transition select(hdr.ethernet.ether_type) {
            ether_type_t.IPV4:	parse_ipv4;
            //ether_type_t.IPV6:	parse_ipv6;
            default:  accept;
        }
    }

    state parse_ipv4 {
        pkt.extract(hdr.ipv4);
        transition parse_ipv4_options;
    }

    state parse_ipv4_options {
        pkt.extract(hdr.ipv4_options, (bit<32>)(((bit<32>)hdr.ipv4.ihl - 5) * 32));

        transition select(hdr.ipv4.protocol){
            ip_protocol_t.TCP: parse_tcp;
            default: accept;
        }
    }

    state parse_tcp {
        pkt.extract(hdr.tcp);
        transition accept;
    }
}

#define REGISTER_SIZE 512
Register<bit<32>,bit<32>>(REGISTER_SIZE) TM;

control Ingress(
    /* User */
    inout	headers_t	hdr,
    inout	metadata_t	meta,
    /* Intrinsic */
    in    ingress_intrinsic_metadata_t               ig_intr_md,
    in    ingress_intrinsic_metadata_from_parser_t   ig_prsr_md,
    inout ingress_intrinsic_metadata_for_deparser_t  ig_dprsr_md,
    inout ingress_intrinsic_metadata_for_tm_t        ig_tm_md)
{   

    Random<bit<1>>() rnd1;
    bit<1> backplane_bit = 0;
    bit<9> port_tmp;
    bit<32> packet_size;
    bit<9> index;
    bit<32> tmp_ip;

    RegisterAction<bit<32>, bit<32>, bit<32>>(TM) incr = {
        void apply(inout bit<32> value){
            value = value + packet_size;   
        }
    };

    RegisterAction<bit<32>, bit<32>, bit<32>>(TM) get = {
        void apply(inout bit<32> value, out bit<32> result){
            result = value;
            value = 32w0;
        }
    };

    // STANDARD ACTIONS
    action drop() {
        ig_dprsr_md.drop_ctl = 1;
    }

    action multicast(MulticastGroupId_t mcast_grp, ReplicationId_t rid) {
        ig_tm_md.mcast_grp_a = mcast_grp;
	    ig_tm_md.rid = rid;
    }

    action broadcast() {
        ig_tm_md.mcast_grp_a = BROADCAST_MGID;
	    ig_tm_md.rid = L2_MCAST_RID;
    }

    action send(PortId_t port) {
        ig_tm_md.ucast_egress_port = port;
    }

    action backplane(PortId_t port) {
        backplane_bit = 1;
        port_tmp = port;
    }

    action send_to_cpu() {
        ig_tm_md.ucast_egress_port = port_t.CPU;
    }

     table ipv4_route {
        key = {hdr.ipv4.dst_addr : exact;
                ig_intr_md.ingress_port : exact;}
        actions = {
            broadcast;
            multicast;
            send;
            backplane;
            send_to_cpu;
            drop;
            @defaultonly
            NoAction;
        }
        default_action = NoAction;
        size = ROUTING_TABLE_SIZE;
    }


    apply {
        if (ig_prsr_md.parser_err != 0) {
            drop();
            exit;
        }
        
        // perform forwarding
        //static_route.apply();
        ipv4_route.apply();

        if (backplane_bit==1w1){
            if (rnd1.get() == 1w1){
                ig_tm_md.ucast_egress_port = port_tmp;
            }else{
                ig_tm_md.ucast_egress_port = port_tmp;
            }
        }

        if(hdr.ipv4.isValid()){
            if(ig_intr_md.ingress_port == 192){
                    ig_tm_md.ucast_egress_port = 192;
                    tmp_ip = hdr.ipv4.dst_addr;
                    hdr.ipv4.dst_addr = hdr.ipv4.src_addr;
                    hdr.ipv4.src_addr = tmp_ip;
                    
                    if(hdr.value.op == 16w0){
                        hdr.value.data = get.execute((bit<32>) hdr.value.key);
                    }
                    hdr.ethernet.src_addr = 48w10;
            }else{
                index = ig_intr_md.ingress_port;
                packet_size = (bit<32>) hdr.ipv4.total_len;
                incr.execute((bit<32>) index);
            }
        }

	    //ig_tm_md.bypass_egress = 1w1;

    }
}


/*************************************************************************
 ****************  E G R E S S   P R O C E S S I N G   *******************
 *************************************************************************/

control Egress(
    /* User */
    inout	headers_t	hdr,
    inout	metadata_t	meta,
    /* Intrinsic */
    in    egress_intrinsic_metadata_t                  eg_intr_md,
    in    egress_intrinsic_metadata_from_parser_t      eg_prsr_md,
    inout egress_intrinsic_metadata_for_deparser_t     eg_dprsr_md,
    inout egress_intrinsic_metadata_for_output_port_t  eg_oport_md)
{
    // STANDARD ACTIONS

    action drop() {
        eg_dprsr_md.drop_ctl = 1;
    }

    bit<1> limit;

    Register<bit<32>,bit<1>>(1,2000) ecn_reg;
    RegisterAction<bit<32>,bit<1>,bit<1>>(ecn_reg) get_limit = {
		void apply(inout bit<32> reg_val, out bit<1> value){
            if((bit<32>)eg_intr_md.deq_qdepth >= reg_val){
				value = 1;
			}
			else {
				value = 0;
			}
		}
	};

    apply {


        if (hdr.ipv4.ecn == 0b01 || hdr.ipv4.ecn == 0b10){
            limit = get_limit.execute(0);
            if (limit == 1w1){
                hdr.ipv4.ecn = 0b11;
            }
        }
        
    }
}

/*************************************************************************
 *************************  D E P A R S E R   ****************************
 *************************************************************************/

control IngressDeparser(packet_out pkt,
    /* User */
    inout	headers_t	hdr,
    in		metadata_t	meta,
    /* Intrinsic */
    in ingress_intrinsic_metadata_for_deparser_t ig_intr_dprsr_md)
{
    Checksum() ipv4_checksum;
    Checksum() udp_checksum;

    apply {

        if (hdr.udp.isValid()){
	    hdr.udp.checksum = udp_checksum.update(data={hdr.value.data,meta.checksum_udp_tmp}, zeros_as_ones = true);
	    }
        if (hdr.ipv4.isValid()) {
            hdr.ipv4.hdr_checksum = ipv4_checksum.update({
                hdr.ipv4.version,
                hdr.ipv4.ihl,
                hdr.ipv4.dscp,
                hdr.ipv4.ecn,
                hdr.ipv4.total_len,
                hdr.ipv4.identification,
                hdr.ipv4.flags,
                hdr.ipv4.frag_offset,
                hdr.ipv4.ttl,
                hdr.ipv4.protocol,
                hdr.ipv4.src_addr,
                hdr.ipv4.dst_addr,
                hdr.ipv4_options.data
            });
        }
        pkt.emit(hdr);
        
    }
}

control EgressDeparser(packet_out pkt,
    /* User */
    inout	headers_t	hdr,
    in		metadata_t	meta,
    /* Intrinsic */
    in egress_intrinsic_metadata_for_deparser_t eg_intr_md_for_dprsr,
    in egress_intrinsic_metadata_t eg_intr_md,
    in egress_intrinsic_metadata_from_parser_t eg_intr_md_from_prsr)
{
    Checksum() ipv4_checksum;

    apply {
        if (hdr.ipv4.isValid()) {
            hdr.ipv4.hdr_checksum = ipv4_checksum.update({
                hdr.ipv4.version,
                hdr.ipv4.ihl,
                hdr.ipv4.dscp,
                hdr.ipv4.ecn,
                hdr.ipv4.total_len,
                hdr.ipv4.identification,
                hdr.ipv4.flags,
                hdr.ipv4.frag_offset,
                hdr.ipv4.ttl,
                hdr.ipv4.protocol,
                hdr.ipv4.src_addr,
                hdr.ipv4.dst_addr,
                hdr.ipv4_options.data
            });
        }
        pkt.emit(hdr);
    }
}


/************ F I N A L   P A C K A G E ******************************/
Pipeline(
    IngressParser(),
    Ingress(),
    IngressDeparser(),
    EgressParser(),
    Egress(),
    EgressDeparser()
) pipe;

Switch(pipe) main;

