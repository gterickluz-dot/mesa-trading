# Day trade em cripto — teste de 15 dias (simulado)

Dois agentes operando **day trade em cripto com preços reais e dinheiro de mentira**, de 06/12 às 12h até 21/12 às 12h (Brasília). Nada vai para corretora. Esta pasta é independente do resto da Mesa e não mexe nos outros agentes.

| Agente | O que opera | Regra |
|---|---|---|
| Satoshi | BTC e ETH, candles de 15 min | rompimento da máxima de 8 candles com média de 9 acima da de 21 e preço acima do VWAP do dia; stop de 1,5 ATR, alvo de 2x o risco |
| Turbo | 10 altcoins grandes, candles de 15 min | a mais forte das últimas 4h (alta de 2%+) com volume 2x a média e acima do VWAP; stop de 1,5 ATR, alvo de 2x o risco, até 2 horas |

Regras de day trade: tudo é zerado às 23:45, sem entradas depois das 22h, risco de R$ 50 por operação (0,5% de R$ 10.000), cada agente para no dia ao perder R$ 150, só compra com o BTC acima da média de 100 candles, taxa de 0,1% por lado. Resultado em dólar convertido para real pela cotação do dia.

O robô (`.github/workflows/daytrade.yml`) roda de hora em hora e processa candle a candle os 15 minutos fechados desde a última vez: decide no fechamento de um candle e entra na abertura do seguinte, sem olhar o futuro. O estado fica em `daytrade/state/`.

Resultado simulado não garante resultado real. Não é recomendação de investimento.
