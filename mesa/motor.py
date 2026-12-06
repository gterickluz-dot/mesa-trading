"""Motor da mesa: aplica as regras de cada agente na última barra diária,
executa as ordens na carteira simulada e grava o estado.

Uso:
  python -m mesa.motor                  # roda com preços reais (B3 + cripto)
  python -m mesa.motor --mercado B3     # só B3
  python -m mesa.motor --sintetico --aquecer 60   # teste offline
"""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from .agentes import AGENTES, RISCO
from .estrategias import ESTRATEGIAS
from . import relatorio

RAIZ = Path(__file__).resolve().parent.parent
ESTADO = RAIZ / "data" / "state.json"


def carregar_estado():
    if ESTADO.exists():
        return json.loads(ESTADO.read_text())
    return {"agentes": {}}


def novo_agente(cfg):
    return {
        "caixa": cfg["capital"],
        "posicoes": {},
        "trades": [],
        "historico": [],
        "ultima_barra": None,
        "mes_ref": None,
        "patrimonio_inicio_mes": cfg["capital"],
        "pico_mes": cfg["capital"],
        "pausado": False,
        "metas": {},
    }


def patrimonio(ag, precos):
    total = ag["caixa"]
    for t, p in ag["posicoes"].items():
        df = precos.get(t)
        preco = float(df["Close"].iloc[-1]) if df is not None else p["preco_medio"]
        p["preco_atual"] = round(preco, 6)
        total += p["qtd"] * preco
    return total


def vender(ag, t, preco, data, motivo):
    p = ag["posicoes"].pop(t)
    bruto = p["qtd"] * preco
    custo = bruto * RISCO["custo_operacao"]
    ag["caixa"] += bruto - custo
    resultado = bruto - custo - p["custo_total"]
    ag["trades"].append({
        "data": data, "ticker": t, "lado": "venda", "qtd": p["qtd"],
        "preco": round(preco, 6), "motivo": motivo,
        "resultado": round(resultado, 2),
        "resultado_pct": round(resultado / p["custo_total"] * 100, 2),
    })


def comprar(ag, t, preco, data, motivo, valor):
    custo = valor * RISCO["custo_operacao"]
    qtd = (valor - custo) / preco
    # B3: lote fracionário inteiro; cripto: fracionado
    if ag["_mercado"] == "B3":
        qtd = int(qtd)
    if qtd <= 0:
        return
    total = qtd * preco * (1 + RISCO["custo_operacao"])
    if total > ag["caixa"] + 1e-6:
        return
    ag["caixa"] -= total
    ag["posicoes"][t] = {
        "qtd": qtd, "preco_medio": round(preco, 6), "custo_total": round(total, 2),
        "data_entrada": data, "maxima": preco, "barras": 0, "motivo": motivo,
    }
    ag["trades"].append({"data": data, "ticker": t, "lado": "compra", "qtd": qtd,
                         "preco": round(preco, 6), "motivo": motivo})


def rodar_agente(cfg, ag, precos):
    estrategia = ESTRATEGIAS[cfg["estrategia"]]
    ag["_mercado"] = cfg["mercado"]
    hoje = max(df.index[-1] for df in precos.values())
    data = hoje.strftime("%Y-%m-%d")
    mes = data[:7]

    if ag["ultima_barra"] == data:
        ag.pop("_mercado", None)
        return False  # barra já processada

    # virada de mês: zera a base da meta e libera a trava
    if ag["mes_ref"] != mes:
        if ag["mes_ref"]:
            ag["metas"][ag["mes_ref"]] = round(
                (patrimonio(ag, precos) / ag["patrimonio_inicio_mes"] - 1) * 100, 2)
        ag["mes_ref"] = mes
        ag["patrimonio_inicio_mes"] = patrimonio(ag, precos)
        ag["pico_mes"] = ag["patrimonio_inicio_mes"]
        ag["pausado"] = False

    for t, p in ag["posicoes"].items():
        df = precos.get(t)
        if df is not None and df.index[-1] == hoje:
            p["barras"] += 1
            p["maxima"] = max(p["maxima"], float(df["Close"].iloc[-1]))

    saidas, entradas = estrategia(precos, ag["posicoes"], ag)

    for t, motivo in saidas:
        if t in ag["posicoes"] and t in precos:
            vender(ag, t, float(precos[t]["Close"].iloc[-1]), data, motivo)

    eq = patrimonio(ag, precos)
    ag["pico_mes"] = max(ag["pico_mes"], eq)
    dd = (1 - eq / ag["pico_mes"]) * 100
    if dd >= RISCO["trava_drawdown_mes"] and not ag["pausado"]:
        ag["pausado"] = True
        ag["trades"].append({"data": data, "ticker": "-", "lado": "aviso",
                             "motivo": f"trava de risco: queda de {dd:.1f}% no mês, pausado até o mês virar"})

    if not ag["pausado"]:
        n_alvo = ag.get("alvo_tamanho", RISCO["max_posicoes"])
        for t, motivo, _ in sorted(entradas, key=lambda x: -x[2]):
            if len(ag["posicoes"]) >= n_alvo or t in ag["posicoes"]:
                continue
            fatia = min(eq / n_alvo, ag["caixa"])
            if fatia > eq * 0.05:
                comprar(ag, t, float(precos[t]["Close"].iloc[-1]), data, motivo, fatia)

    eq = patrimonio(ag, precos)
    ag["historico"].append({"data": data, "patrimonio": round(eq, 2)})
    ag["historico"] = ag["historico"][-400:]
    ag["trades"] = ag["trades"][-300:]
    ag["ultima_barra"] = data
    ag.pop("_mercado", None)
    return True


def cortar(precos, ate):
    return {t: df.loc[:ate] for t, df in precos.items() if len(df.loc[:ate]) > 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mercado", choices=["B3", "CRIPTO", "TODOS"], default="TODOS")
    ap.add_argument("--sintetico", action="store_true")
    ap.add_argument("--aquecer", type=int, default=0,
                    help="simula as últimas N barras (só para teste/demonstração)")
    args = ap.parse_args()

    if args.sintetico:
        from .dados import sinteticos
        b3, cr = sinteticos()
    else:
        from .dados import precos_b3, precos_cripto
        b3 = precos_b3() if args.mercado in ("B3", "TODOS") else {}
        cr = precos_cripto() if args.mercado in ("CRIPTO", "TODOS") else {}

    estado = carregar_estado()
    for cfg in AGENTES:
        precos = b3 if cfg["mercado"] == "B3" else cr
        if not precos:
            continue
        ag = estado["agentes"].setdefault(cfg["id"], novo_agente(cfg))
        datas = sorted({d for df in precos.values() for d in df.index})
        passos = datas[-args.aquecer:] if args.aquecer else [datas[-1]]
        for d in passos:
            rodar_agente(cfg, ag, cortar(precos, d))
        print(f"{cfg['nome']:<18} patrimônio R$ {ag['historico'][-1]['patrimonio']:>10,.2f}"
              f"  posições: {', '.join(ag['posicoes']) or '-'}")

    estado["atualizado_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    estado["sintetico"] = bool(args.sintetico)
    ESTADO.parent.mkdir(exist_ok=True)
    ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=1))
    relatorio.gerar(estado, RAIZ)


if __name__ == "__main__":
    main()
