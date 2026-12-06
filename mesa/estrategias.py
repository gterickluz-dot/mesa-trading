"""Regras de cada agente. Cada função recebe os preços (já cortados até a barra atual),
as posições abertas e o estado do agente, e devolve saídas e entradas desejadas.

Retorno: (saidas, entradas)
  saidas   = [(ticker, motivo), ...]
  entradas = [(ticker, motivo, score), ...]   # maior score entra primeiro
"""
import pandas as pd


def sma(s, n):
    return s.rolling(n).mean()


def rsi(s, n=14):
    delta = s.diff()
    ganho = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    perda = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = ganho / perda.replace(0, 1e-9)
    return 100 - 100 / (1 + rs)


def _ret(df, n):
    if len(df) <= n:
        return None
    return df["Close"].iloc[-1] / df["Close"].iloc[-1 - n] - 1


def rompimento(precos, posicoes, ag):
    saidas, entradas = [], []
    for t, p in posicoes.items():
        df = precos.get(t)
        if df is None:
            continue
        c = df["Close"].iloc[-1]
        if c <= p["preco_medio"] * 0.93:
            saidas.append((t, "stop de 7%"))
        elif p["maxima"] >= p["preco_medio"] * 1.10 and c <= p["maxima"] * 0.92:
            saidas.append((t, "stop móvel (8% da máxima)"))
        elif c < sma(df["Close"], 50).iloc[-1]:
            saidas.append((t, "perdeu a média de 50"))
    for t, df in precos.items():
        if t in posicoes or len(df) < 60:
            continue
        c, v = df["Close"], df["Volume"]
        max20 = df["High"].iloc[-21:-1].max()
        vol_med = v.iloc[-21:-1].mean()
        if (c.iloc[-1] > max20 and v.iloc[-1] > 1.5 * vol_med
                and c.iloc[-1] > sma(c, 50).iloc[-1]):
            forca = v.iloc[-1] / vol_med
            entradas.append((t, f"rompeu máxima de 20d com volume {forca:.1f}x", forca))
    return saidas, entradas


def momento(precos, posicoes, ag):
    hoje = max(df.index[-1] for df in precos.values())
    semana = f"{hoje.isocalendar().year}-{hoje.isocalendar().week}"
    if ag.get("ultima_rotacao") == semana:
        return [], []
    ranking = []
    for t, df in precos.items():
        r = _ret(df, 63)
        if r is None or len(df) < 60:
            continue
        if df["Close"].iloc[-1] > sma(df["Close"], 50).iloc[-1]:
            ranking.append((r, t))
    alvo = [t for _, t in sorted(ranking, reverse=True)[:3]]
    ag["ultima_rotacao"] = semana
    ag["alvo_tamanho"] = 3
    saidas = [(t, "saiu do top 3 de momento") for t in posicoes if t not in alvo]
    entradas = [(t, f"top 3 de momento ({r*100:+.1f}% em 3 meses)", r)
                for r, t in sorted(ranking, reverse=True)[:3] if t not in posicoes]
    return saidas, entradas


def dividendos(precos, posicoes, ag):
    from .agentes import B3_DIVIDENDOS
    saidas, entradas = [], []
    for t, p in posicoes.items():
        df = precos.get(t)
        if df is None:
            continue
        c = df["Close"].iloc[-1]
        if rsi(df["Close"]).iloc[-1] > 65:
            saidas.append((t, "RSI acima de 65, realizou"))
        elif c <= p["preco_medio"] * 0.90:
            saidas.append((t, "stop de 10%"))
    for t in B3_DIVIDENDOS:
        df = precos.get(t)
        if df is None or t in posicoes or len(df) < 200:
            continue
        r = rsi(df["Close"]).iloc[-1]
        if r < 35 and df["Close"].iloc[-1] > sma(df["Close"], 200).iloc[-1]:
            entradas.append((t, f"correção com RSI {r:.0f} acima da média de 200", 35 - r))
    return saidas, entradas


def reversao(precos, posicoes, ag):
    saidas, entradas = [], []
    for t, p in posicoes.items():
        df = precos.get(t)
        if df is None:
            continue
        c = df["Close"].iloc[-1]
        if c >= sma(df["Close"], 20).iloc[-1]:
            saidas.append((t, "voltou à média de 20"))
        elif c <= p["preco_medio"] * 0.94:
            saidas.append((t, "stop de 6%"))
        elif p["barras"] >= 10:
            saidas.append((t, "tempo esgotado (10 dias)"))
    for t, df in precos.items():
        if t in posicoes or len(df) < 30:
            continue
        c = df["Close"]
        m, d = sma(c, 20).iloc[-1], c.rolling(20).std().iloc[-1]
        inferior = m - 2 * d
        if c.iloc[-1] < inferior:
            entradas.append((t, "fechou abaixo da banda de Bollinger", (inferior - c.iloc[-1]) / c.iloc[-1]))
    return saidas, entradas


def regime(precos, posicoes, ag):
    btc = precos.get("BTC")
    if btc is None or len(btc) < 55:
        return [], []
    c = btc["Close"]
    alta = c.iloc[-1] > sma(c, 50).iloc[-1] and sma(c, 20).iloc[-1] > sma(c, 50).iloc[-1]
    ag["regime"] = "alta" if alta else "baixa"
    ag["alvo_tamanho"] = 3
    alvo = ["BTC", "ETH", "SOL"] if alta else []
    saidas = [(t, "regime virou para baixa") for t in posicoes if t not in alvo]
    entradas = [(t, "regime de alta no Bitcoin", 3 - i) for i, t in enumerate(alvo)
                if t not in posicoes and t in precos]
    return saidas, entradas


def explosao(precos, posicoes, ag):
    saidas, entradas = [], []
    for t, p in posicoes.items():
        df = precos.get(t)
        if df is None:
            continue
        c = df["Close"].iloc[-1]
        if c >= p["preco_medio"] * 1.12:
            saidas.append((t, "alvo de 12%"))
        elif c <= p["preco_medio"] * 0.94:
            saidas.append((t, "stop de 6%"))
        elif p["barras"] >= 4:
            saidas.append((t, "tempo esgotado (4 dias)"))
    for t, df in precos.items():
        if t in posicoes or t == "BTC" or len(df) < 25:
            continue
        r = _ret(df, 1)
        vol_med = df["Volume"].iloc[-21:-1].mean()
        if r and r > 0.06 and df["Volume"].iloc[-1] > 2 * vol_med:
            entradas.append((t, f"explosão de {r*100:+.1f}% com volume forte", r))
    return saidas, entradas


ESTRATEGIAS = {
    "rompimento": rompimento,
    "momento": momento,
    "dividendos": dividendos,
    "reversao": reversao,
    "regime": regime,
    "explosao": explosao,
}
