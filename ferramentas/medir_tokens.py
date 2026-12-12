#!/usr/bin/env python3
"""Mede para onde vão os tokens de uma sessão do Claude Code.

    python3 ferramentas/medir_tokens.py                  # todas em ~/.claude/projects
    python3 ferramentas/medir_tokens.py sessao.jsonl     # uma transcrição
    python3 ferramentas/medir_tokens.py pasta/ --json    # saída para máquina

Lê as transcrições (.jsonl) que o Claude Code grava e responde, por sessão:
quantas chamadas ao modelo houve, quanto contexto cada uma releu, quanto pesou o
contexto fixo (instruções, ferramentas, conectores) e quais resultados de
ferramenta mais pesaram. O peso de um resultado é o tamanho dele vezes o número de
chamadas que o releram depois (até a próxima compactação): é isso que ele custa.

A divisão de custo usa as proporções de preço da Anthropic relativas à entrada
(leitura de cache 0,1; escrita de cache 1,25 em 5 min e 2 em 1 h; saída 5). No
plano Max não há cobrança por token, mas é a melhor medida do peso na cota.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

PESO = {"entrada": 1.0, "leitura_cache": 0.1, "escrita_5m": 1.25, "escrita_1h": 2.0, "saida": 5.0}
# Preço por milhão de tokens na API da Anthropic (tabela de 2026-11): entrada, saída, leitura de cache.
# A gravação no cache custa 1,25x a entrada (5 min) ou 2x (1 h). Com esta tabela o custo do Opus 5.5
# bate com o que o Claude Code registra (US$ 12,03 na sessão de 12/12/2026). A leitura de cache do
# Opus e do Sonnet custa 5% da entrada, não 10%: por isso a parcela usa preço quando o modelo é conhecido.
PRECOS = {
    "claude-fable-5-2": (8.0, 40.0, 0.20),
    "claude-opus-5-5": (4.0, 20.0, 0.20),
    "claude-sonnet-5-5": (2.0, 10.0, 0.10),
    "claude-haiku-5-5": (0.10, 0.50, 0.01),
}


def _preco(modelo: str):
    for nome, preco in PRECOS.items():
        if modelo.startswith(nome):
            return preco
    return None


def _custo_por_parte(modelo: str, partes: dict) -> dict | None:
    preco = _preco(modelo)
    if not preco:
        return None
    entrada, saida, leitura = preco
    return {
        "entrada": partes.get("entrada", 0) * entrada / 1e6,
        "leitura_cache": partes.get("leitura_cache", 0) * leitura / 1e6,
        "escrita_5m": partes.get("escrita_5m", 0) * entrada * 1.25 / 1e6,
        "escrita_1h": partes.get("escrita_1h", 0) * entrada * 2 / 1e6,
        "saida": partes.get("saida", 0) * saida / 1e6,
    }
CHARS_POR_TOKEN = 3.5  # estimativa para texto/JSON em português


def _texto(conteudo) -> str:
    if isinstance(conteudo, str):
        return conteudo
    if isinstance(conteudo, list):
        partes = []
        for b in conteudo:
            if isinstance(b, dict):
                if b.get("type") == "text":
                    partes.append(b.get("text", ""))
                elif b.get("type") == "image":
                    partes.append("x" * 5000)  # imagem conta como ~1,5k tokens
                else:
                    partes.append(json.dumps(b, ensure_ascii=False))
        return "".join(partes)
    return json.dumps(conteudo, ensure_ascii=False) if conteudo is not None else ""


def analisar(caminho: Path) -> dict:
    chamadas: dict[str, dict] = {}  # requestId -> uso (a mesma chamada aparece em várias linhas)
    ordem: list[str] = []
    nome_da_ferramenta: dict[str, str] = {}
    resultados: list[dict] = []  # {nome, chars, posicao (nº de chamadas antes), segmento}
    anexos: Counter = Counter()
    segmento = 0
    custo_usd = None
    uso_registrado: dict = {}
    with open(caminho, encoding="utf-8") as fh:
        for linha in fh:
            try:
                e = json.loads(linha)
            except ValueError:
                continue
            tipo = e.get("type")
            if tipo == "system" and e.get("subtype") == "compact_boundary":
                segmento += 1
            elif tipo == "cost-state":
                custo_usd = e.get("totalCostUSD", custo_usd)
                uso_registrado = e.get("modelUsage") or uso_registrado
            elif tipo == "attachment":
                a = e.get("attachment") or {}
                if a.get("type") != "prompt_snapshot":
                    anexos[a.get("type") or "?"] += len(json.dumps(a, ensure_ascii=False))
            elif tipo == "assistant":
                m = e.get("message") or {}
                uso = m.get("usage") or {}
                rid = e.get("requestId") or m.get("id")
                if rid and uso and rid not in chamadas:
                    cc = uso.get("cache_creation") or {}
                    escrita = uso.get("cache_creation_input_tokens", 0) or 0
                    e1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
                    chamadas[rid] = {
                        "modelo": m.get("model") or "?",
                        "lateral": bool(e.get("isSidechain")),
                        "entrada": uso.get("input_tokens", 0) or 0,
                        "leitura_cache": uso.get("cache_read_input_tokens", 0) or 0,
                        "escrita_1h": e1h,
                        "escrita_5m": max(escrita - e1h, 0),
                        "saida": uso.get("output_tokens", 0) or 0,
                        "segmento": segmento,
                    }
                    ordem.append(rid)
                for b in m.get("content") or []:
                    if isinstance(b, dict) and b.get("type") == "tool_use":
                        nome_da_ferramenta[b.get("id")] = b.get("name", "?")
            elif tipo == "user":
                m = e.get("message") or {}
                c = m.get("content")
                if isinstance(c, list):
                    for b in c:
                        if isinstance(b, dict) and b.get("type") == "tool_result":
                            resultados.append({
                                "nome": nome_da_ferramenta.get(b.get("tool_use_id"), "?"),
                                "chars": len(_texto(b.get("content"))),
                                "posicao": len(ordem),
                                "segmento": segmento,
                                "lateral": bool(e.get("isSidechain")),
                            })

    principais = [chamadas[r] for r in ordem if not chamadas[r]["lateral"]]
    # Na transcrição de um subagente todas as chamadas são laterais: aí elas são as principais.
    so_subagente = not principais
    if so_subagente:
        principais = [chamadas[r] for r in ordem]
    # Quantas chamadas principais houve depois de cada posição, no mesmo segmento.
    for r in resultados:
        r["relido"] = sum(1 for i, rid in enumerate(ordem)
                          if i >= r["posicao"] and (so_subagente or not chamadas[rid]["lateral"])
                          and chamadas[rid]["segmento"] == r["segmento"])
        r["peso_tokens"] = int(r["chars"] / CHARS_POR_TOKEN * r["relido"])

    def contexto(c):
        return c["entrada"] + c["leitura_cache"] + c["escrita_1h"] + c["escrita_5m"]

    tot = defaultdict(int)
    por_modelo: dict[str, dict] = defaultdict(lambda: defaultdict(int))
    for c in chamadas.values():
        for k in PESO:
            tot[k] += c[k]
            por_modelo[c["modelo"]][k] += c[k]
        por_modelo[c["modelo"]]["chamadas"] += 1
    # O total que o Claude Code registra inclui chamadas que não ficam na transcrição
    # (compactação, classificadores); quando existe, é ele que vale para os totais.
    if uso_registrado:
        campos = {"entrada": "inputTokens", "leitura_cache": "cacheReadInputTokens",
                  "escrita_1h": "cacheCreationEphemeral1hInputTokens",
                  "escrita_5m": "cacheCreationEphemeral5mInputTokens", "saida": "outputTokens"}
        tot = defaultdict(int, {k: sum(int(u.get(c) or 0) for u in uso_registrado.values())
                                for k, c in campos.items()})
        tot["pensamento"] = sum(int(u.get("thinkingTokens") or 0) for u in uso_registrado.values())
        partes_por_modelo = {m: {k: int(u.get(c) or 0) for k, c in campos.items()}
                             for m, u in uso_registrado.items()}
    else:
        partes_por_modelo = {m: dict(v) for m, v in por_modelo.items()}
    custos = {m: _custo_por_parte(m, partes) for m, partes in partes_por_modelo.items()}
    custo_calculado = None
    if custos and all(c is not None for c in custos.values()):
        unidades = {k: sum(c[k] for c in custos.values()) for k in PESO}
        custo_calculado = round(sum(unidades.values()), 4)
    else:  # modelo sem preço conhecido: proporções em relação à entrada
        unidades = {k: tot[k] * p for k, p in PESO.items()}
    soma = sum(unidades.values()) or 1
    ctx = [contexto(c) for c in principais]
    por_ferramenta: dict[str, dict] = defaultdict(lambda: {"vezes": 0, "chars": 0, "peso_tokens": 0})
    for r in resultados:
        f = por_ferramenta[r["nome"]]
        f["vezes"] += 1
        f["chars"] += r["chars"]
        f["peso_tokens"] += r["peso_tokens"]
    return {
        "arquivo": str(caminho),
        "chamadas": len(chamadas),
        "chamadas_principais": len(principais),
        "chamadas_subagentes": len(chamadas) if so_subagente else len(chamadas) - len(principais),
        "transcricao_de_subagente": so_subagente,
        "compactacoes": segmento,
        "custo_usd_registrado": custo_usd,
        "custo_usd_calculado": custo_calculado,
        "tokens": dict(tot),
        "totais_registrados": bool(uso_registrado),
        "parcela_do_custo": {k: round(v / soma, 3) for k, v in unidades.items()},
        "contexto": {
            "primeira_chamada": ctx[0] if ctx else 0,
            "mediana": int(median(ctx)) if ctx else 0,
            "maximo": max(ctx) if ctx else 0,
        },
        "fixo_relido_estimado": (ctx[0] if ctx else 0) * len(principais),
        "por_modelo": {m: dict(v) for m, v in por_modelo.items()},
        "anexos_chars": dict(anexos.most_common()),
        "por_ferramenta": dict(sorted(por_ferramenta.items(), key=lambda kv: -kv[1]["peso_tokens"])),
        "maiores_resultados": sorted(
            ({k: r[k] for k in ("nome", "chars", "relido", "peso_tokens")} for r in resultados),
            key=lambda r: -r["peso_tokens"])[:10],
    }


def _mil(n: float) -> str:
    n = float(n)
    if n >= 1e6:
        return f"{n / 1e6:.1f}M"
    if n >= 1e3:
        return f"{n / 1e3:.0f}k"
    return f"{n:.0f}"


def resumo(r: dict) -> str:
    t, p, c = r["tokens"], r["parcela_do_custo"], r["contexto"]
    linhas = [
        f"== {Path(r['arquivo']).name}",
        f"chamadas: {r['chamadas']} ({r['chamadas_subagentes']} de subagentes); compactações: {r['compactacoes']}"
        + (f"; custo registrado: US$ {r['custo_usd_registrado']:.2f}" if r["custo_usd_registrado"] else "")
        + (f"; calculado: US$ {r['custo_usd_calculado']:.2f}" if r["custo_usd_calculado"] else ""),
        f"tokens: relidos do cache {_mil(t['leitura_cache'])}, gravados no cache "
        f"{_mil(t['escrita_1h'] + t['escrita_5m'])}, entrada nova {_mil(t['entrada'])}, saída {_mil(t['saida'])}"
        + (f" (pensamento {_mil(t['pensamento'])})" if t.get("pensamento") else ""),
        f"parcela do custo: releitura {p['leitura_cache']:.0%}, gravação {p['escrita_1h'] + p['escrita_5m']:.0%}, "
        f"saída {p['saida']:.0%}, entrada {p['entrada']:.0%}",
        f"contexto por chamada: 1ª {_mil(c['primeira_chamada'])}, mediana {_mil(c['mediana'])}, "
        f"máximo {_mil(c['maximo'])}; parte fixa relida ≈ {_mil(r['fixo_relido_estimado'])}",
        "modelos: " + ", ".join(f"{m} {v['chamadas']}x" for m, v in r["por_modelo"].items()),
        "ferramentas que mais pesaram (tokens relidos):",
    ]
    for nome, f in list(r["por_ferramenta"].items())[:8]:
        linhas.append(f"  {nome}: {f['vezes']}x, {_mil(f['chars'] / CHARS_POR_TOKEN)} tokens, peso {_mil(f['peso_tokens'])}")
    if r["anexos_chars"]:
        linhas.append("contexto injetado (anexos): " + ", ".join(
            f"{k} {_mil(v / CHARS_POR_TOKEN)}" for k, v in list(r["anexos_chars"].items())[:6]))
    return "\n".join(linhas)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("caminhos", nargs="*", help="arquivos .jsonl ou pastas (padrão: ~/.claude/projects)")
    ap.add_argument("--json", action="store_true", help="saída em JSON")
    ap.add_argument("--maiores", type=int, default=0, help="só as N sessões de maior custo")
    a = ap.parse_args(argv)
    alvos = [Path(c) for c in a.caminhos] or [Path.home() / ".claude" / "projects"]
    arquivos: list[Path] = []
    for alvo in alvos:
        arquivos += sorted(alvo.rglob("*.jsonl")) if alvo.is_dir() else [alvo]
    relatorios = [analisar(f) for f in arquivos]
    relatorios = [r for r in relatorios if r["chamadas"]]
    relatorios.sort(key=lambda r: -sum(r["tokens"].get(k, 0) * p for k, p in PESO.items()))
    if a.maiores:
        relatorios = relatorios[: a.maiores]
    if a.json:
        json.dump(relatorios, sys.stdout, ensure_ascii=False, indent=1)
        print()
    else:
        print("\n\n".join(resumo(r) for r in relatorios) or "nenhuma transcrição com chamadas encontrada")
    return 0


if __name__ == "__main__":
    sys.exit(main())
