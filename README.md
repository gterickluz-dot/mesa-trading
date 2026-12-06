# Mesa de Trading (simulado)

Seis agentes operando com **preços reais** da B3 e de cripto, mas com dinheiro de mentira.
Nenhuma ordem vai para corretora. Tudo roda sozinho no GitHub Actions, então o Mac pode ficar desligado.

| Agente | Mercado | Estratégia (skill de origem) | Meta/mês |
|---|---|---|---:|
| Vera Rompimento | B3 | rompimento da máxima de 20 dias com volume (vcp-screener, breakout-trade-planner) | 3% |
| Caio Momento | B3 | top 3 de força em 3 meses, gira toda semana (canslim-screener, uptrend-analyzer) | 2,5% |
| Dora Dividendos | B3 | boas pagadoras em correção, RSI < 35 (dividend-growth-pullback-screener) | 1,5% |
| Teo Retorno | B3 | reversão na banda de Bollinger (technical-analyst) | 2% |
| Cris Regime | Cripto | BTC/ETH/SOL só em regime de alta do Bitcoin (crypto-regime-analyzer) | 4% |
| Bia Explosão | Cripto | explosões de +6% com volume em altcoins (stockbee-momentum-burst) | 5% |

Cada agente começa com R$ 10.000. Custos de 0,05% por ordem. Se um agente cair 10% dentro do mês,
a **trava de risco** pausa ele até o mês virar (drawdown-circuit-breaker).

## Quando roda

- **B3:** dias úteis às 17h40 (Brasília), depois do fechamento.
- **Cripto:** todo dia às 21h20 (Brasília), depois do fechamento do candle diário.
- **Na mão:** aba *Actions* → *Mesa de trading (simulado)* → *Run workflow*.

Cada rodada salva o estado em `data/state.json`, atualiza o placar abaixo e o escritório em `docs/`.

## Onde acompanhar

- **Placar:** aqui mesmo (abre no app do GitHub no celular).
- **Escritório isométrico:** `docs/index.html`. Para abrir pelo navegador de qualquer lugar,
  ative em *Settings → Pages → Deploy from a branch → main / docs*
  (em repositório privado o GitHub Pages pede plano Pro).

## Mexer nos agentes

Nomes, metas, capital e cores ficam em `mesa/agentes.py`; as regras em `mesa/estrategias.py`.
Para testar sem internet: `python -m mesa.motor --sintetico --aquecer 60`.

<!-- PLACAR -->
O placar aparece aqui depois da primeira rodada.
<!-- /PLACAR -->
