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
### Placar da mesa — atualizado 2026-12-18T05:28:11+00:00 (UTC)

| Agente | Mercado | Patrimônio | Mês | Meta | Total | Acerto | Status | Posições |
|---|---|---:|---:|---:|---:|---:|---|---|
| Vera Rompimento | B3 | R$ 10.000,00 | +0.00% | 3.0% | +0.00% | - | aguardando sinal | - |
| Dora Dividendos | B3 | R$ 10.000,00 | +0.00% | 1.5% | +0.00% | - | aguardando sinal | - |
| Cris Regime | CRIPTO | R$ 10.000,00 | +0.00% | 4.0% | +0.00% | - | aguardando sinal | - |
| Bia Explosão | CRIPTO | R$ 10.000,00 | +0.00% | 5.0% | +0.00% | - | aguardando sinal | - |
| Teo Retorno | B3 | R$ 9.796,13 | -2.04% | 2.0% | -2.04% | 0% | posicionado | WEGE3, PRIO3, ABEV3, GGBR4 |
| Caio Momento | B3 | R$ 9.582,90 | -4.17% | 2.5% | -4.17% | 0% | posicionado | VIVT3, SUZB3 |

**Mesa inteira:** R$ 59.379,03 (-1.03% sobre R$ 60.000,00)
<!-- /PLACAR -->
