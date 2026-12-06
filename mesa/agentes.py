"""Equipe da mesa. Cada agente tem nome, mercado, estratégia, capital e meta mensal.

As estratégias são versões simplificadas das skills do claude-trading-skills
(tradermonty), adaptadas para B3 e cripto com dados diários.
"""

B3_UNIVERSO = [
    "PETR4", "VALE3", "ITUB4", "BBDC4", "BBAS3", "ABEV3", "WEGE3", "B3SA3",
    "RENT3", "SUZB3", "PRIO3", "RADL3", "EQTL3", "GGBR4", "ELET3", "LREN3",
    "BBSE3", "TAEE11", "CMIG4", "VIVT3", "EGIE3", "CPLE6", "SBSP3", "RAIL3",
    "EMBR3", "TOTS3", "JBSS3", "KLBN11", "CSAN3", "ITSA4",
]

B3_DIVIDENDOS = [
    "TAEE11", "BBSE3", "ITSA4", "BBAS3", "CMIG4", "EGIE3", "VIVT3",
    "CPLE6", "PETR4", "KLBN11", "ITUB4", "BBDC4",
]

CRIPTO_UNIVERSO = ["BTC", "ETH", "SOL", "BNB", "XRP", "ADA", "AVAX", "LINK", "DOGE"]

AGENTES = [
    {
        "id": "vera",
        "nome": "Vera Rompimento",
        "cargo": "Caçadora de rompimentos",
        "mercado": "B3",
        "estrategia": "rompimento",
        "skill": "vcp-screener + breakout-trade-planner",
        "descricao": "Compra quando a ação rompe a máxima de 20 dias com volume forte, acima da média de 50. Stop de 7%, stop móvel depois de +10%.",
        "capital": 10000.0,
        "meta_mensal": 3.0,
        "cor": "#e8590c",
    },
    {
        "id": "caio",
        "nome": "Caio Momento",
        "cargo": "Gestor de momento",
        "mercado": "B3",
        "estrategia": "momento",
        "skill": "canslim-screener + uptrend-analyzer",
        "descricao": "Toda segunda segura as 3 ações mais fortes dos últimos 3 meses que estão acima da média de 50. Gira a carteira semanalmente.",
        "capital": 10000.0,
        "meta_mensal": 2.5,
        "cor": "#1971c2",
    },
    {
        "id": "dora",
        "nome": "Dora Dividendos",
        "cargo": "Analista de dividendos",
        "mercado": "B3",
        "estrategia": "dividendos",
        "skill": "dividend-growth-pullback-screener + kanchi-dividend-sop",
        "descricao": "Compra boas pagadoras de dividendos em correção (RSI abaixo de 35) que seguem acima da média de 200. Vende com RSI acima de 65.",
        "capital": 10000.0,
        "meta_mensal": 1.5,
        "cor": "#2f9e44",
    },
    {
        "id": "teo",
        "nome": "Teo Retorno",
        "cargo": "Técnico de reversão",
        "mercado": "B3",
        "estrategia": "reversao",
        "skill": "technical-analyst",
        "descricao": "Compra quando o preço fecha abaixo da banda de Bollinger inferior e vende na média de 20. Stop de 6% e saída em 10 dias.",
        "capital": 10000.0,
        "meta_mensal": 2.0,
        "cor": "#0c8599",
    },
    {
        "id": "cris",
        "nome": "Cris Regime",
        "cargo": "Estrategista cripto",
        "mercado": "CRIPTO",
        "estrategia": "regime",
        "skill": "crypto-regime-analyzer + macro-regime-detector",
        "descricao": "Lê o regime do Bitcoin: em alta (preço > média 50 e 20 > 50) fica comprada em BTC, ETH e SOL; em baixa vai para o caixa.",
        "capital": 10000.0,
        "meta_mensal": 4.0,
        "cor": "#f08c00",
    },
    {
        "id": "bia",
        "nome": "Bia Explosão",
        "cargo": "Trader de explosões",
        "mercado": "CRIPTO",
        "estrategia": "explosao",
        "skill": "stockbee-momentum-burst-screener",
        "descricao": "Entra em altcoins que sobem mais de 6% no dia com volume 2x a média. Sai em 4 dias, com alvo de 12% ou stop de 6%.",
        "capital": 10000.0,
        "meta_mensal": 5.0,
        "cor": "#e64980",
    },
]

# Gestão de risco comum (drawdown-circuit-breaker + position-sizer)
RISCO = {
    "custo_operacao": 0.0005,      # 0,05% por ordem (corretagem/emolumentos/spread)
    "max_posicoes": 4,
    "trava_drawdown_mes": 10.0,    # % de queda no mês que pausa o agente até o mês virar
}
