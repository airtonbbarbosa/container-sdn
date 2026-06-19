# -*- coding: utf-8 -*-
from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, arp, ipv4, icmp, tcp, udp

class LoadBalancer4Clientes(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(LoadBalancer4Clientes, self).__init__(*args, **kwargs)
        # Mapeamento ARP exato dos nós ativos
        self.tabela_arp = {
            "10.0.0.1": "00:00:00:00:00:01",
            "10.0.0.4": "00:00:00:00:00:04",
            "10.0.0.5": "00:00:00:00:00:05",
            "10.0.0.6": "00:00:00:00:00:06",
            "10.0.0.2": "00:00:00:00:00:02",
            "10.0.0.3": "00:00:00:00:00:03",
            "10.0.0.100": "00:00:00:00:00:ff"
        }

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # 1. REGRA PROXY ARP
        match_arp = parser.OFPMatch(eth_type=0x0806)
        actions_arp = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER, ofproto.OFPCML_NO_BUFFER)]
        datapath.send_msg(parser.OFPFlowMod(datapath=datapath, priority=200, match=match_arp, instructions=[parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions_arp)]))

        # 2. GROUP TABLE 100: SELECT (Server 1 na Porta 5, Server 2 na Porta 6)
        b_s1 = [parser.OFPActionSetField(ipv4_dst="10.0.0.2"), parser.OFPActionSetField(eth_dst="00:00:00:00:00:02"), parser.OFPActionOutput(5)]
        b_s2 = [parser.OFPActionSetField(ipv4_dst="10.0.0.3"), parser.OFPActionSetField(eth_dst="00:00:00:00:00:03"), parser.OFPActionOutput(6)]
        datapath.send_msg(parser.OFPGroupMod(datapath, ofproto.OFPGC_ADD, ofproto.OFPGT_SELECT, 100, [parser.OFPBucket(weight=50, actions=b_s1), parser.OFPBucket(weight=50, actions=b_s2)]))

        # 3. INTERCEPÇÃO VIP COM CÓPIA PARA LOG (Ordem Corrigida de Pipeline)
        match_vip = parser.OFPMatch(eth_type=0x0800, ipv4_dst="10.0.0.100")
        actions_vip = [
            parser.OFPActionOutput(ofproto.OFPP_CONTROLLER, ofproto.OFPCML_NO_BUFFER),
            parser.OFPActionGroup(group_id=100)
        ]
        datapath.send_msg(parser.OFPFlowMod(datapath=datapath, priority=100, match=match_vip, instructions=[parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions_vip)]))

        # 4. REGRAS DE RETORNO PARA OS 4 CLIENTES (Reverse NAT Mapeado)
        mapeamento_clientes = [
            ("10.0.0.1", 1), ("10.0.0.4", 2), ("10.0.0.5", 3), ("10.0.0.6", 4)
        ]
        for s_ip in ["10.0.0.2", "10.0.0.3"]:
            for c_ip, out_port in mapeamento_clientes:
                match_r = parser.OFPMatch(eth_type=0x0800, ipv4_src=s_ip, ipv4_dst=c_ip)
                actions_r = [parser.OFPActionSetField(ipv4_src="10.0.0.100"), parser.OFPActionSetField(eth_src="00:00:00:00:00:ff"), parser.OFPActionOutput(out_port)]
                datapath.send_msg(parser.OFPFlowMod(datapath=datapath, priority=100, match=match_r, instructions=[parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions_r)]))

    # =====================================================================
    # SEU BLOCO DE LOGS NO PLANO DE CONTROLE
    # =====================================================================
    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']
        dpid = datapath.id

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocols(ethernet.ethernet)[0]
        eth_src = eth.src
        eth_dst = eth.dst

        log_bloco = []
        log_bloco.append("\n⚡ [ NOVO PACOTE CAPTURADO NO SWITCH ID: {} ]".format(dpid))
        log_bloco.append("   🔌 Porta de Entrada: {}".format(in_port))
        log_bloco.append("   📦 Camada Física  : MAC Origem [{}] ──> MAC Destino [{}]".format(eth_src, eth_dst))

        pkt_ipv4 = pkt.get_protocols(ipv4.ipv4)
        if pkt_ipv4:
            ip_src = pkt_ipv4[0].src
            ip_dst = pkt_ipv4[0].dst
            log_bloco.append("   🌐 Camada de Rede  : IP Origem  [{}] ──> IP Destino  [{}]".format(ip_src, ip_dst))
            
            pkt_icmp = pkt.get_protocols(icmp.icmp)
            pkt_tcp = pkt.get_protocols(tcp.tcp)
            pkt_udp = pkt.get_protocols(udp.udp)

            if pkt_icmp:
                log_bloco.append("   📊 Transporte      : Protocolo [ ICMP (Ping) ] | Tipo do comando: {}".format(pkt_icmp[0].type))
            elif pkt_tcp:
                log_bloco.append("   📊 Transporte      : Protocolo [ TCP ] | Porta Origem: {} ──> Porta Destino: {}".format(pkt_tcp[0].src_port, pkt_tcp[0].dst_port))
            elif pkt_udp:
                log_bloco.append("   📊 Transporte      : Protocolo [ UDP ] | Porta Origem: {} ──> Porta Destino: {}".format(pkt_udp[0].src_port, pkt_udp[0].dst_port))
        else:
            if eth.ethertype == 0x0806:
                log_bloco.append("   🔎 Protocolo       : [ ARP ] (Dispositivo descobrindo quem é quem na rede)")

        self.logger.info("\n".join(log_bloco))

        # TRATAMENTO PROXY ARP RESPOSTA
        if eth.ethertype == 0x0806:
            a = pkt.get_protocols(arp.arp)[0]
            if a.opcode == arp.ARP_REQUEST and a.dst_ip in self.tabela_arp:
                target_mac = self.tabela_arp[a.dst_ip]
                reply_pkt = packet.Packet()
                reply_pkt.add_protocol(ethernet.ethernet(dst=eth.src, src=target_mac, ethertype=0x0806))
                reply_pkt.add_protocol(arp.arp(opcode=arp.ARP_REPLY, src_mac=target_mac, src_ip=a.dst_ip, dst_mac=a.src_mac, dst_ip=a.src_ip))
                reply_pkt.serialize()
                datapath.send_msg(parser.OFPPacketOut(datapath=datapath, buffer_id=ofproto.OFP_NO_BUFFER, in_port=ofproto.OFPP_CONTROLLER, actions=[parser.OFPActionOutput(in_port)], data=reply_pkt.data))