"""Day trade em cripto da Mesa de operações (simulado, preços reais).

Teste de 15 dias definido em daytrade/config.json -> crypto.start / crypto.end.
Roda de hora em hora no GitHub Actions e processa, um a um, todos os candles de 15 minutos
que fecharam desde a última execução. Em cada candle:
  1. as ordens decididas no candle anterior entram na abertura deste;
  2. posições abertas conferem stop, alvo, tempo máximo e o fechamento do dia;
  3. os agentes procuram sinais no fechamento do candle.

Regras de day trade:
  - nada atravessa o dia: tudo é zerado no último candle do dia (23:45 em Brasília);
  - sem entradas novas depois das 22:00 de Brasília;
  - risco de 0,5% do capital por operação, alvo de 2x o risco;
  - cada agente para no dia ao perder o limite diário, e no mês ao perder o limite mensal;
  - ninguém compra com o BTC abaixo da média exponencial de 100 candles (filtro de tendência).

Satoshi: BTC e ETH. Compra o rompimento da máxima dos últimos 8 candles com média de 9 acima da de 21
         e preço acima do VWAP do dia. Stop de 1,5 ATR.
Turbo:   altcoins grandes. Compra a moeda mais forte das últimas 4 horas (alta de 2%+) quando o volume
         do candle é o dobro da média e o preço está acima do VWAP. Stop de 1,5 ATR, saída em até 2 horas.

Preços em dólar; o resultado é convertido para reais pela cotação do dia. Nada aqui envia ordens reais.
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
STATE = ROOT / "state"
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
CC = CFG["crypto"]
BRT = pd.Timedelta(hours=3)
BAR = pd.Timedelta(minutes=15)


def read(name, default):
    p = STATE / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def write(name, obj):
    STATE.mkdir(exist_ok=True)
    (STATE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def r2(x):
    return float(round(x, 2))


def load(symbols):
    import yfinance as yf
    raw = yf.download([s + "-USD" for s in symbols], period="30d", interval="15m", auto_adjust=True,
                      group_by="ticker", progress=False, threads=True)
    out = {}
    for s in symbols:
        try:
            df = raw[s + "-USD"][["Open", "High", "Low", "Close", "Volume"]].dropna()
        except KeyError:
            print(f"aviso: sem dados de {s}"); continue
        df.index = pd.to_datetime(df.index, utc=True).tz_convert(None)
        out[s] = df
    fx = yf.download("BRL=X", period="3mo", interval="1d", auto_adjust=True, progress=False)["Close"]
    fx = fx.squeeze() if hasattr(fx, "squeeze") else fx
    fx.index = pd.to_datetime(fx.index).tz_localize(None).normalize()
    return out, fx.dropna()


def prep(df):
    d = df.copy()
    c = d["Close"]
    d["ema9"] = c.ewm(span=9, adjust=False).mean()
    d["ema21"] = c.ewm(span=21, adjust=False).mean()
    d["ema100"] = c.ewm(span=100, adjust=False).mean()
    d["hi8"] = d["High"].rolling(8).max().shift(1)
    tr = pd.concat([d.High - d.Low, (d.High - c.shift()).abs(), (d.Low - c.shift()).abs()], axis=1).max(axis=1)
    d["atr"] = tr.rolling(14).mean()
    d["vol20"] = d["Volume"].rolling(20).mean().shift(1)
    d["ret4h"] = c / c.shift(16) - 1
    day = (d.index - BRT).normalize()
    tp = (d.High + d.Low + c) / 3
    pv = (tp * d.Volume).groupby(day).cumsum()
    vv = d.Volume.groupby(day).cumsum()
    d["vwap"] = (pv / vv.replace(0, pd.NA)).fillna(c)
    return d


def fx_on(fx, ts):
    s = fx[fx.index <= ts.normalize()]
    return float(s.iloc[-1]) if len(s) else float(fx.iloc[0])


def brt(ts):
    return ts - BRT


PERFIS = {
    "satoshi": {"nome": "Satoshi Rompimento", "cargo": "Day trader de BTC e ETH", "cor": "#fab005",
                "skill": "day trade de tendência (candles de 15 min)",
                "descricao": "Compra BTC ou ETH quando o preço rompe a máxima dos últimos 8 candles de 15 minutos, "
                             "com a média de 9 acima da de 21 e o preço acima do VWAP do dia. Stop de 1,5 ATR, "
                             "alvo de 2x o risco, tudo zerado até 23:45."},
    "turbo": {"nome": "Turbo Momento", "cargo": "Day trader de altcoins", "cor": "#7950f2",
              "skill": "day trade de momento (candles de 15 min)",
              "descricao": "Compra a altcoin mais forte das últimas 4 horas (alta de 2% ou mais) quando o volume do "
                           "candle é o dobro da média e o preço está acima do VWAP. Stop de 1,5 ATR, alvo de 2x o "
                           "risco, saída em até 2 horas."},
}


def escritorio(bars, fx, st, meta, latest_open, start, end):
    """Resumo no formato do escritório virtual (docs/index.html lê docs/daytrade.json)."""
    fee = CC["fees_per_side"]
    rate = fx_on(fx, latest_open)
    agora = brt(min(latest_open, end))
    hoje = agora.strftime("%Y-%m-%d")
    btc = bars["BTC"].iloc[-1]
    regime = "BTC acima da média de 100 (pode comprar)" if btc.Close >= btc.ema100 else "BTC abaixo da média de 100 (sem compras)"
    dias = pd.date_range(brt(start).normalize(), max(brt(start), agora).normalize(), freq="D")
    equipe = []
    for aid, a in CFG["agents"].items():
        cap = float(a["capital"])
        mine = [x for x in st["trades"] if x["agentId"] == aid]
        pos = [p for p in st["positions"] if p["agentId"] == aid]
        realizado = sum(x["pnl"] for x in mine)
        aberto = custo = 0.0
        posicoes = {}
        for p in pos:
            b = bars.get(p["symbol"])
            px = float(b["Close"].iloc[-1]) if b is not None else p["entry"]
            aberto += ((px - p["entry"]) - fee * p["entry"]) * p["qty"] * rate
            custo += p["entry"] * p["qty"] * rate
            posicoes[p["symbol"]] = {"qtd": float(round(p["qty"], 6)), "preco_medio": r2(p["entry"] * rate),
                                     "preco_atual": r2(px * rate),
                                     "data_entrada": brt(pd.Timestamp(p["openedAt"])).strftime("%Y-%m-%d")}
        patrimonio = cap + realizado + aberto
        hist = [{"data": d.strftime("%Y-%m-%d"),
                 "patrimonio": r2(cap + sum(x["pnl"] for x in mine if x["closedAt"] <= d.strftime("%Y-%m-%d")))}
                for d in dias]
        hist[-1]["patrimonio"] = r2(patrimonio)
        pico, queda = cap, 0.0
        for h in hist:
            pico = max(pico, h["patrimonio"])
            queda = max(queda, (pico - h["patrimonio"]) / pico * 100)
        dia = sum(x["pnl"] for x in mine if x["closedAt"] == hoje)
        if meta.get("status") in ("aguardando início", "encerrado"):
            status = meta["status"]
        elif dia <= -a["dailyLoss"] or realizado <= -a["lossLimit"]:
            status = "pausado"
        elif patrimonio - cap >= a["goal"]:
            status = "meta batida"
        elif pos:
            status = "posicionado"
        else:
            status = "aguardando sinal"
        ordens = []
        for x in mine:
            ordens.append((x["openedAt"] + x["openedTime"], {"data": x["openedAt"], "ticker": x["symbol"], "lado": "compra",
                           "motivo": f'entrou às {x["openedTime"]} a US$ {x["entry"]:,.2f}'}))
            ordens.append((x["closedAt"] + x["closedTime"], {"data": x["closedAt"], "ticker": x["symbol"], "lado": "venda",
                           "motivo": f'{x["reason"]} às {x["closedTime"]} · R$ {x["pnl"]:+.2f}'.replace(".", ","),
                           "resultado": x["pnl"],
                           "resultado_pct": round(x["pnl_usd"] / (x["entry"] * x["qty"]) * 100, 2) if x["qty"] else 0.0}))
        for p in pos:
            t = brt(pd.Timestamp(p["openedAt"]))
            ordens.append((t.strftime("%Y-%m-%d%H:%M"), {"data": t.strftime("%Y-%m-%d"), "ticker": p["symbol"], "lado": "compra",
                           "motivo": f'entrou às {t:%H:%M} a US$ {p["entry"]:,.2f} · stop US$ {p["stop"]:,.2f}, alvo US$ {p["target"]:,.2f}'}))
        ordens.sort(key=lambda o: o[0])
        equipe.append({
            "id": aid, **PERFIS[aid], "mercado": "DAY TRADE", "estrategia": a["strategy"],
            "capital": cap, "meta_mensal": round(a["goal"] / cap * 100, 2), "meta_rotulo": "Meta do teste",
            "metricas": {"patrimonio": r2(patrimonio), "caixa": r2(cap + realizado - custo),
                         "retorno_total": round((patrimonio / cap - 1) * 100, 2),
                         "retorno_mes": round((patrimonio / cap - 1) * 100, 2),
                         "progresso_meta": round((patrimonio - cap) / a["goal"] * 100, 1),
                         "operacoes": len(mine),
                         "acerto": round(sum(1 for x in mine if x["pnl"] > 0) / len(mine) * 100, 1) if mine else None,
                         "drawdown_max": round(queda, 2), "status": status, "mes": hoje[:7],
                         "resultado_dia": r2(dia)},
            "posicoes": posicoes, "trades": [o for _, o in ordens[-80:]], "historico": hist,
            "metas_passadas": {}, "regime": regime, "ultima_barra": agora.strftime("%Y-%m-%d %H:%M")})
    docs = ROOT.parent / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "daytrade.json").write_text(json.dumps({
        "atualizado_em": pd.Timestamp.now("UTC").isoformat(timespec="seconds"),
        "teste": {"inicio": brt(start).strftime("%d/%m %H:%M"), "fim": brt(end).strftime("%d/%m %H:%M"),
                  "status": meta.get("status")},
        "equipe": equipe}, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", help="pasta com CSVs de teste")
    args = ap.parse_args()
    syms = sorted(set(CC["trend"] + CC["alts"]))
    if args.offline:
        p = Path(args.offline)
        data = {s: pd.read_csv(p / f"{s}.csv", index_col=0, parse_dates=True) for s in syms if (p / f"{s}.csv").exists()}
        fx = pd.read_csv(p / "BRL.csv", index_col=0, parse_dates=True)["Close"]
    else:
        data, fx = load(syms)
    if "BTC" not in data:
        sys.exit("sem dados do BTC; nada processado")
    bars = {s: prep(df) for s, df in data.items()}
    latest_open = bars["BTC"].index[-1]          # o último candle ainda pode estar em formação
    start, end = pd.Timestamp(CC["start"]), pd.Timestamp(CC["end"])

    st = {"positions": read("dt_positions.json", []), "pending": read("dt_pending.json", []),
          "trades": read("dt_trades.json", [])}
    meta = read("dt_meta.json", {"last_bar": None})
    last = pd.Timestamp(meta["last_bar"]) if meta["last_bar"] else None
    todo = [t for t in bars["BTC"].index if start <= t < latest_open and t < end and (last is None or t > last)]
    fee, log = CC["fees_per_side"], []

    def bar(s, t):
        b = bars.get(s)
        return b.loc[t] if b is not None and t in b.index else None

    def close_pos(p, px, t, why):
        rate = fx_on(fx, t)
        usd = (px - p["entry"]) * p["qty"] - fee * (px + p["entry"]) * p["qty"]
        opened = pd.Timestamp(p["openedAt"])
        st["trades"].append({"id": f'{p["agentId"]}-{p["symbol"]}-{opened.strftime("%Y%m%d%H%M")}',
                             "agentId": p["agentId"], "symbol": p["symbol"], "side": "compra",
                             "qty": float(round(p["qty"], 6)), "entry": r2(p["entry"]), "exit": r2(px),
                             "pnl": r2(usd * rate), "pnl_usd": r2(usd), "openedAt": brt(opened).strftime("%Y-%m-%d"),
                             "openedTime": brt(opened).strftime("%H:%M"), "closedAt": brt(t + BAR).strftime("%Y-%m-%d"),
                             "closedTime": brt(t + BAR).strftime("%H:%M"), "account": "sim", "reason": why,
                             "currency": "USD"})
        log.append(f'{brt(t):%d/%m %H:%M} {p["agentId"]}: vendeu {p["symbol"]} ({why}) R$ {usd * rate:+.2f}')

    def pnl_of(aid, prefix):
        return sum(x["pnl"] for x in st["trades"] if x["agentId"] == aid and x["closedAt"].startswith(prefix))

    for t in todo:
        lt = brt(t)
        today = lt.strftime("%Y-%m-%d")
        last_bar_of_day = lt.hour == 23 and lt.minute == 45

        # 1. entradas na abertura
        still = []
        for o in st["pending"]:
            b = bar(o["symbol"], t)
            if b is None:
                still.append(o); continue
            a = CFG["agents"][o["agentId"]]
            entry = float(b.Open)
            stop = entry - o["stop_dist"]
            if stop <= 0:
                continue
            rate = fx_on(fx, t)
            qty = min(a["capital"] * a["risk_pct"] / rate / (entry - stop), a["capital"] * a["max_position_pct"] / rate / entry)
            st["positions"].append({"agentId": o["agentId"], "symbol": o["symbol"], "qty": qty, "entry": entry,
                                    "stop": stop, "target": entry + 2 * (entry - stop), "openedAt": t.isoformat(),
                                    "bars": 0, "max_bars": o["max_bars"]})
            log.append(f'{lt:%d/%m %H:%M} {o["agentId"]}: comprou {o["symbol"]} a US$ {entry:,.4f}')
        st["pending"] = still

        # 2. posições abertas
        keep = []
        for p in st["positions"]:
            b = bar(p["symbol"], t)
            if b is None:
                keep.append(p); continue
            p["bars"] += 0 if pd.Timestamp(p["openedAt"]) == t else 1
            if b.Low <= p["stop"]:
                close_pos(p, min(float(b.Open), p["stop"]), t, "stop")
            elif b.High >= p["target"]:
                close_pos(p, max(float(b.Open), p["target"]), t, "alvo")
            elif p["max_bars"] and p["bars"] >= p["max_bars"]:
                close_pos(p, float(b.Close), t, "tempo")
            elif last_bar_of_day:
                close_pos(p, float(b.Close), t, "fim do dia")
            else:
                if b.High >= p["entry"] + (p["target"] - p["entry"]) / 2:   # meio caminho: stop no zero a zero
                    p["stop"] = max(p["stop"], p["entry"])
                keep.append(p)
        st["positions"] = keep

        # 3. sinais
        btc = bar("BTC", t)
        if btc is None or pd.isna(btc.ema100) or btc.Close < btc.ema100 or lt.hour >= 22:
            meta["last_bar"] = t.isoformat(); continue
        for aid in ("satoshi", "turbo"):
            a = CFG["agents"][aid]
            if pnl_of(aid, today) <= -a["dailyLoss"] or pnl_of(aid, today[:7]) <= -a["lossLimit"]:
                continue
            trades_today = sum(1 for x in st["trades"] if x["agentId"] == aid and x["openedAt"] == today) + \
                sum(1 for p in st["positions"] if p["agentId"] == aid)
            held = {p["symbol"] for p in st["positions"] if p["agentId"] == aid} | {o["symbol"] for o in st["pending"] if o["agentId"] == aid}
            if len(held) >= a["max_positions"] or trades_today >= a["max_trades_day"]:
                continue
            cands = []
            for s in (CC["trend"] if aid == "satoshi" else CC["alts"]):
                b = bar(s, t)
                if s in held or b is None or any(pd.isna(b[k]) for k in ("hi8", "atr", "vol20", "ret4h")):
                    continue
                if aid == "satoshi" and b.ema9 > b.ema21 and b.Close > b.vwap and b.Close > b.hi8:
                    cands.append((b.Close / b.hi8, s, {"stop_dist": 1.5 * float(b.atr), "max_bars": None}))
                if aid == "turbo" and b.ret4h >= 0.02 and b.Volume > 2 * b.vol20 and b.Close > b.vwap and b.Close > b.Open:
                    cands.append((b.ret4h, s, {"stop_dist": 1.5 * float(b.atr), "max_bars": 8}))
            cands.sort(reverse=True)
            if cands:
                _, s, o = cands[0]
                st["pending"].append({"agentId": aid, "symbol": s, **o})
                log.append(f"{lt:%d/%m %H:%M} {aid}: sinal em {s}")
        meta["last_bar"] = t.isoformat()

    # fim do teste: zera o que estiver aberto
    if latest_open >= end and st["positions"]:
        for p in st["positions"]:
            b = bars[p["symbol"]]
            t = b.index[b.index < end][-1]
            close_pos(p, float(b.loc[t].Close), t, "fim do teste")
        st["positions"], st["pending"] = [], []

    meta["status"] = "encerrado" if latest_open >= end else ("rodando" if latest_open >= start else "aguardando início")
    meta["updatedAt"] = pd.Timestamp.now("UTC").tz_localize(None).isoformat(timespec="minutes")
    write("dt_positions.json", st["positions"]); write("dt_pending.json", st["pending"])
    write("dt_trades.json", st["trades"]); write("dt_meta.json", meta)
    write("dt_log.json", (read("dt_log.json", []) + log)[-800:])
    escritorio(bars, fx, st, meta, latest_open, start, end)
    tot = {a: round(pnl_of(a, ""), 2) for a in ("satoshi", "turbo")}
    print("\n".join(log[-40:]) if log else "nenhum candle novo")
    print("Resultado acumulado do teste (R$):", tot)


if __name__ == "__main__":
    main()
