# Balanceamento de Carga SDN utilizando Emulador Containernet, OpenFlow e Ryu

## Pré-Requisitos: 
- Ambiente Linux(Ubuntu, Debian...)
- Docker
- Python

## Topologia Proposta
![topologia](topologia.png)

## Scripts Automatizados
O script gerenciar_sdn.sh contém os containers para subir o Containernet e o Ryu, no linux você precisa dar permissão de execução com o chmod +x nome do arquivo para todos os scripts shell
```bash
  chmod +x gerenciar_sdn.sh
```
Existem alguns parâmetros ao executar os scripts:

Container com a rede
```bash
  ./gerenciar_sdn.sh rede
```
Container com o Ryu
```bash
  ./gerenciar_sdn.sh ryu-custom controlador_lb.py
```
