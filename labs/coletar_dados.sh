#!/bin/bash
# ---------------------------------------------------------------------
# Script de Automação: Captura de Métricas OVS e Geração de CSV
# ---------------------------------------------------------------------

OUTPUT_FILE="logs_trafego.csv"
DURACAO=10 # Tempo total de captura em segundos

echo "🚀 Iniciando monitoramento do Open vSwitch (s1)..."
echo "Tempo,Bucket0_Server1,Bucket1_Server2" > $OUTPUT_FILE

for ((i=1; i<=DURACAO; i++)); do
    # Captura o dump bruto do switch host
    RAW_STATS=$(sudo ovs-ofctl -O OpenFlow13 dump-group-stats s1)
    
    # Extrai cirurgicamente os valores numéricos de packet_count para cada bucket
    B0_PKTS=$(echo "$RAW_STATS" | grep -oE "bucket0:packet_count=[0-9]+" | sed 's/bucket0:packet_count=//')
    B1_PKTS=$(echo "$RAW_STATS" | grep -oE "bucket1:packet_count=[0-9]+" | sed 's/bucket1:packet_count=//')
    
    # Caso os contadores estejam vazios no primeiro segundo, assume 0
    B0_PKTS=${B0_PKTS:-0}
    B1_PKTS=${B1_PKTS:-0}
    
    # Salva a linha no CSV
    echo "$i,$B0_PKTS,$B1_PKTS" >> $OUTPUT_FILE
    
    echo "⏱️ Segundo $i/$DURACAO | Server1: $B0_PKTS pkts | Server2: $B1_PKTS pkts"
    sleep 1
done

echo "✅ Coleta concluída com sucesso! Arquivo salvo como: $OUTPUT_FILE"