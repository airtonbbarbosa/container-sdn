# -*- coding: utf-8 -*-
from ryu.base import app_manager
from ryu.controller import ofp_event
# IMPORTANTE: Adicionado CONFIG_DISPATCHER para a fase de configuração
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.ofproto import ofproto_v1_3
from ryu.lib.packet import packet, ethernet, ipv4, tcp, udp, icmp

class ControladorDetalhado(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs):
        super(ControladorDetalhado, self).__init__(*args, **kwargs)
        self.mac_to_port = {}

    # 🌟 A FUNÇÃO QUE FALTAVA: Aperto de mão inicial OpenFlow 1.3
    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        # Cria um match vazio (combina com QUALQUER pacote desconhecido)
        match = parser.OFPMatch()
        # Define a ação: Enviar para o CONTROLADOR
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER,
                                          ofproto.OFPCML_NO_BUFFER)]
        # Instala essa regra com prioridade 0 (a mais baixa, só executa se nenhuma outra servir)
        self.add_flow(datapath, 0, match, actions)
        self.logger.info("🤝 [ APERTO DE MÃO CONCLUÍDO ] Regra Table-Miss instalada no Switch ID: {}".format(datapath.id))

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match['in_port']

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocols(ethernet.ethernet)[0]

        # Ignorar pacotes de protocolo IPv6 Multicast em background para não poluir a tela
        if eth.dst.startswith('33:33'):
            return

        eth_dst = eth.dst
        eth_src = eth.src
        dpid = datapath.id

        # Montar o bloco de log bonito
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

        log_bloco.append("╚" + "═"*70 + "╝")
        
        self.logger.info("\n".join(log_bloco))

        # Lógica padrão de encaminhamento do switch
        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][eth_src] = in_port

        if eth_dst in self.mac_to_port[dpid]:
            out_port = self.mac_to_port[dpid][eth_dst]
        else:
            out_port = ofproto.OFPP_FLOOD

        actions = [parser.OFPActionOutput(out_port)]

        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_dst=eth_dst, eth_src=eth_src)
            if msg.buffer_id != ofproto.OFP_NO_BUFFER:
                self.add_flow(datapath, 1, match, actions, msg.buffer_id)
                return
            else:
                self.add_flow(datapath, 1, match, actions)
        
        data = None
        if msg.buffer_id == ofproto.OFP_NO_BUFFER:
            data = msg.data

        out = parser.OFPPacketOut(datapath=datapath, buffer_id=msg.buffer_id,
                                  in_port=in_port, actions=actions, data=data)
        datapath.send_msg(out)

    def add_flow(self, datapath, priority, match, actions, buffer_id=None):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]
        if buffer_id:
            mod = parser.OFPFlowMod(datapath=datapath, buffer_id=buffer_id,
                                    priority=priority, match=match,
                                    instructions=inst)
        else:
            mod = parser.OFPFlowMod(datapath=datapath, priority=priority,
                                    match=match, instructions=inst)
        datapath.send_msg(mod)