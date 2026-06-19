# -*- coding: utf-8 -*-
import pandas as pd
import matplotlib.pyplot as plt

# 1. Lê o arquivo que está na mesma pasta do terminal
df = pd.read_csv('logs_trafego.csv')

# 2. Configura o tamanho do gráfico
plt.figure(figsize=(10, 6))

# 3. Plota as linhas de dados dos dois servidores
plt.plot(df['Tempo'], df['Bucket0_Server1'], label='Server 1 (Bucket 0)', color='orange', marker='o')
plt.plot(df['Tempo'], df['Bucket1_Server2'], label='Server 2 (Bucket 1)', color='magenta', marker='s')

# 4. Adiciona as informações visuais básicas
plt.title('Monitoramento de Tráfego - Balanceador de Carga SDN')
plt.xlabel('Tempo (Segundos)')
plt.ylabel('Quantidade de Pacotes Acumulados')
plt.grid(True, linestyle='--')
plt.legend()

# 5. Salva a imagem na mesma pasta
plt.savefig('resultado_balanceamento.png', bbox_inches='tight')
print("Gráfico gerado com sucesso como 'resultado_balanceamento.png'!")