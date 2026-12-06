"""Gera o placar: docs/data.json (escritório), README.md e o resumo do GitHub Actions."""
import json
import os

from .agentes import AGENTES


def metricas(cfg, ag):
    hist = ag["historico"]
    eq = hist[-1]["patrimonio"] if hist else cfg["capital"]
    vendas = [t for t in ag["trades"] if t["lado"] == "venda"]
    ganhos = [t for t in vendas if t["resultado"] > 0]
    ret_mes = (eq / ag["patrimonio_inicio_mes"] - 1) * 100
    pico = cfg["capital"]
    dd_max = 0.0
    for h in hist:
        pico = max(pico, h["patrimonio"])
        dd_max = max(dd_max, (1 - h["patrimonio"] / pico) * 100)
    if ag["pausado"]:
        status = "pausado"
    elif ret_mes >= cfg["meta_mensal"]:
        status = "meta batida"
    elif ag["posicoes"]:
        status = "posicionado"
    else:
        status = "aguardando sinal"
    return {
        "patrimonio": round(eq, 2),
        "caixa": round(ag["caixa"], 2),
        "retorno_total": round((eq / cfg["capital"] - 1) * 100, 2),
        "retorno_mes": round(ret_mes, 2),
        "progresso_meta": round(ret_mes / cfg["meta_mensal"] * 100, 1),
        "operacoes": len(vendas),
        "acerto": round(len(ganhos) / len(vendas) * 100, 1) if vendas else None,
        "drawdown_max": round(dd_max, 2),
        "status": status,
        "mes": ag["mes_ref"],
    }


def gerar(estado, raiz):
    equipe = []
    for cfg in AGENTES:
        ag = estado["agentes"].get(cfg["id"])
        if not ag:
            continue
        equipe.append({
            **cfg,
            "metricas": metricas(cfg, ag),
            "posicoes": ag["posicoes"],
            "trades": ag["trades"][-40:],
            "historico": ag["historico"][-120:],
            "metas_passadas": ag["metas"],
            "regime": ag.get("regime"),
            "ultima_barra": ag["ultima_barra"],
        })
    pacote = {"atualizado_em": estado.get("atualizado_em"),
              "sintetico": estado.get("sintetico", False), "equipe": equipe}
    (raiz / "docs").mkdir(exist_ok=True)
    (raiz / "docs" / "data.json").write_text(json.dumps(pacote, ensure_ascii=False))

    tabela = placar_md(pacote)
    readme = raiz / "README.md"
    base = readme.read_text() if readme.exists() else ""
    ini, fim = "<!-- PLACAR -->", "<!-- /PLACAR -->"
    bloco = f"{ini}\n{tabela}\n{fim}"
    if ini in base and fim in base:
        base = base.split(ini)[0] + bloco + base.split(fim)[1]
    else:
        base = base + "\n" + bloco + "\n"
    readme.write_text(base)

    resumo = os.environ.get("GITHUB_STEP_SUMMARY")
    if resumo:
        with open(resumo, "a") as f:
            f.write(tabela + "\n")


def brl(v):
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def placar_md(pacote):
    linhas = [
        f"### Placar da mesa — atualizado {pacote['atualizado_em']} (UTC)"
        + (" — DADOS DE TESTE" if pacote["sintetico"] else ""),
        "",
        "| Agente | Mercado | Patrimônio | Mês | Meta | Total | Acerto | Status | Posições |",
        "|---|---|---:|---:|---:|---:|---:|---|---|",
    ]
    for a in sorted(pacote["equipe"], key=lambda x: -x["metricas"]["retorno_mes"]):
        m = a["metricas"]
        acerto = f"{m['acerto']:.0f}%" if m["acerto"] is not None else "-"
        linhas.append(
            f"| {a['nome']} | {a['mercado']} | {brl(m['patrimonio'])} | {m['retorno_mes']:+.2f}% "
            f"| {a['meta_mensal']:.1f}% | {m['retorno_total']:+.2f}% | {acerto} | {m['status']} "
            f"| {', '.join(a['posicoes']) or '-'} |")
    total = sum(a["metricas"]["patrimonio"] for a in pacote["equipe"])
    capital = sum(a["capital"] for a in pacote["equipe"])
    linhas += ["", f"**Mesa inteira:** {brl(total)} ({(total / capital - 1) * 100:+.2f}% sobre {brl(capital)})"]
    return "\n".join(linhas)
