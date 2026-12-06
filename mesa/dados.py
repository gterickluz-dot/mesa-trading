"""Busca de preços diários reais (Yahoo Finance). Cripto é convertida para reais."""
import numpy as np
import pandas as pd

from .agentes import B3_UNIVERSO, CRIPTO_UNIVERSO

COLS = ["Open", "High", "Low", "Close", "Volume"]


def _baixar(tickers, periodo="1y"):
    import yfinance as yf

    bruto = yf.download(
        tickers, period=periodo, interval="1d", group_by="ticker",
        auto_adjust=True, progress=False, threads=True,
    )
    saida = {}
    for t in tickers:
        try:
            df = bruto[t][COLS].dropna(subset=["Close"])
        except KeyError:
            continue
        if len(df) > 30:
            df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
            saida[t] = df
    return saida


def _sem_candle_aberto(dados, sempre):
    """Remove a barra de hoje se ela ainda está em formação.
    Cripto: o dia (UTC) só fecha à meia-noite. B3: fecha antes das 21h UTC."""
    agora = pd.Timestamp.now(tz="UTC").tz_localize(None)
    hoje = agora.normalize()
    if not sempre and agora.hour >= 21:
        return dados
    return {t: df[df.index < hoje] for t, df in dados.items()}


def precos_b3():
    mapa = {f"{t}.SA": t for t in B3_UNIVERSO}
    dados = _baixar(list(mapa))
    return _sem_candle_aberto({mapa[k]: v for k, v in dados.items()}, sempre=False)


def precos_cripto():
    mapa = {f"{c}-USD": c for c in CRIPTO_UNIVERSO}
    dados = _baixar(list(mapa) + ["BRL=X"])
    dolar = dados.pop("BRL=X", None)
    saida = {}
    for k, df in dados.items():
        if dolar is not None:
            fx = dolar["Close"].reindex(df.index).ffill().bfill()
        else:
            fx = pd.Series(5.0, index=df.index)
        df = df.copy()
        for c in ["Open", "High", "Low", "Close"]:
            df[c] = df[c] * fx
        saida[mapa[k]] = df
    return _sem_candle_aberto(saida, sempre=True)


def sinteticos(seed=7, dias=260):
    """Preços falsos para testar a lógica sem internet."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=dias)
    idx_c = pd.date_range(end=pd.Timestamp.today().normalize(), periods=dias)

    def serie(index, base, vol):
        ret = rng.normal(0.0004, vol, len(index))
        # alguns saltos para gerar rompimentos e explosões
        ret[rng.integers(0, len(index), 6)] += rng.choice([-1, 1], 6) * vol * 4
        close = base * np.exp(np.cumsum(ret))
        high = close * (1 + np.abs(rng.normal(0, vol / 2, len(index))))
        low = close * (1 - np.abs(rng.normal(0, vol / 2, len(index))))
        volume = rng.lognormal(14, 0.5, len(index))
        volume[ret > vol * 2] *= 3
        return pd.DataFrame({"Open": close, "High": high, "Low": low,
                             "Close": close, "Volume": volume}, index=index)

    b3 = {t: serie(idx, rng.uniform(10, 80), 0.02) for t in B3_UNIVERSO}
    cr = {c: serie(idx_c, rng.uniform(1, 300000), 0.04) for c in CRIPTO_UNIVERSO}
    return b3, cr
