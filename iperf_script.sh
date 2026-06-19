#!/bin/bash
# ---------------------------------------------------------------------
# SCRIPT DE ATUALIZAÇÃO DA IMAGEM BASE (Executar no terminal do seu Linux)
# ---------------------------------------------------------------------

echo "📥 Iniciando a instalação do iperf na imagem ubuntu:trusty..."

# 1. Cria um container temporário e instala o iperf de forma não-interativa
echo "📦 Baixando pacotes dentro do container temporário..."
docker run --name temp_trusty ubuntu:trusty sh -c "apt-get update && apt-get install -y iperf"

# 2. Registra as alterações permanentemente na imagem base ubuntu:trusty
echo "💾 Salvando o estado atualizado (docker commit)..."
docker commit temp_trusty ubuntu:trusty

# 3. Remove o container temporário para não deixar lixo no HD
echo "🧹 Limpando resíduos temporários..."
docker rm temp_trusty

echo "✅ Concluído com sucesso! A imagem ubuntu:trusty agora possui o iperf de forma nativa."