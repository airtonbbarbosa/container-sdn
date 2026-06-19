#!/bin/bash

# Configuração de pastas
WORKSPACE_DIR="$(pwd)/labs"
mkdir -p "$WORKSPACE_DIR"

# Função para limpar o ambiente de redes travadas
infra_faxina() {
    echo "🧹 Limpando vestígios de simulações anteriores..."
    sudo modprobe openvswitch
    sudo modprobe bridge
    docker rm -f containernet 2>/dev/null
    docker rm -f $(docker ps -a -q --filter name=mn.) 2>/dev/null
}

case "$1" in
    ryu-padrao)
        echo "🧠 Iniciando Controlador Ryu com Switch Aprendiz Padrão (OpenFlow 1.3)..."
        docker run -it --rm --net=host osrg/ryu ryu-manager ryu.app.simple_switch_13
        ;;
        
    ryu-custom)
        if [ -z "$2" ]; then
            echo "❌ Erro: Você precisa especificar o nome do seu arquivo de controle."
            echo "Exemplo: ./gerenciar_sdn.sh ryu-custom meu_controlador"
            exit 1
        fi
        
        # 1. Remove a extensão .py automaticamente caso você digite com ela
        MODULO=$(basename "$2" .py)
           
        echo "🧠 Iniciando seu Controlador customizado ($MODULO)..."
        # Adicionado o /labs para mudar o diretório de trabalho interno do Docker
        docker run -it --rm --net=host \
         -v "$WORKSPACE_DIR":/labs \
         -w /labs \
         -e PYTHONPATH=/labs \
          osrg/ryu ryu-manager "$MODULO"
        ;;
        
    rede)
        infra_faxina
        xhost +local:docker > /dev/null
        echo "🚀 Iniciando a infraestrutura do Containernet..."
        docker run --name containernet -it --rm \
          --privileged --pid='host' \
          -e DISPLAY="$DISPLAY" \
          -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
          -v /var/run/docker.sock:/var/run/docker.sock \
          -v /lib/modules:/lib/modules:ro \
          -v "$WORKSPACE_DIR":/labs \
          containernet/containernet /bin/bash
        ;;
        
    *)
        echo "Uso correto: ./gerenciar_sdn.sh [opção]"
        echo "  ryu-padrao       -> Sobe o Ryu com o switch básico do exemplo"
        echo "  ryu-custom [arq] -> Sobe o Ryu executando seu próprio código que está na pasta labs"
        echo "  rede             -> Sobe o ambiente do Containernet"
        exit 1
        ;;
esac