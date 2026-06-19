#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
Topologia Otimizada: 4 Clientes para Validação Estatística de Equilíbrio (Ubuntu Trusty)
"""
from mininet.net import Containernet
from mininet.node import RemoteController, OVSKernelSwitch
from mininet.cli import CLI
from mininet.log import info, setLogLevel
setLogLevel('info')

net = Containernet()

info('*** Adding controller\n')
net.addController('c0', controller=RemoteController, ip='172.17.0.1', port=6653)

info('*** Adding 4 Clients (ubuntu:trusty)\n')
client1 = net.addDocker('client1', ip='10.0.0.1/24', mac='00:00:00:00:00:01', dimage="ubuntu:trusty")
client2 = net.addDocker('client2', ip='10.0.0.4/24', mac='00:00:00:00:00:04', dimage="ubuntu:trusty")
client3 = net.addDocker('client3', ip='10.0.0.5/24', mac='00:00:00:00:00:05', dimage="ubuntu:trusty")
client4 = net.addDocker('client4', ip='10.0.0.6/24', mac='00:00:00:00:00:06', dimage="ubuntu:trusty")

info('*** Adding 2 Servers (ubuntu:trusty)\n')
server1 = net.addDocker('server1', ip='10.0.0.2/24', mac='00:00:00:00:00:02', dimage="ubuntu:trusty")
server2 = net.addDocker('server2', ip='10.0.0.3/24', mac='00:00:00:00:00:03', dimage="ubuntu:trusty")

info('*** Adding switch\n')
s1 = net.addSwitch('s1', cls=OVSKernelSwitch, protocols='OpenFlow13')

info('*** Creating links (Portas 1 a 4 = Clientes | Porta 5 = Servidor 1 | Porta 6 = Servidor 2)\n')
net.addLink(client1, s1) # Porta 1
net.addLink(client2, s1) # Porta 2
net.addLink(client3, s1) # Porta 3
net.addLink(client4, s1) # Porta 4
net.addLink(server1, s1) # Porta 5
net.addLink(server2, s1) # Porta 6

info('*** Starting network\n')
net.start()
CLI(net)
net.stop()