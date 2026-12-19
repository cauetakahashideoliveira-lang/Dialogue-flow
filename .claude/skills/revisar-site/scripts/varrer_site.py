#!/usr/bin/env python3
"""Varredura do site inteiro pelo mapa do site (sitemap), para contar "N de M páginas" com prova.

Uso:
  python3 .claude/skills/revisar-site/scripts/varrer_site.py baixar URL --pasta PASTA [--max 300] [--pausa 1]
  python3 .claude/skills/revisar-site/scripts/varrer_site.py contar PASTA [--padrao NOME=REGEX ...]
                                                                       [--detalhe NOME] [--json]

- baixar: lê as linhas "Sitemap:" do robots.txt ou tenta /sitemap.xml, /sitemap_index.xml e /wp-sitemap.xml, segue os
  índices de sitemap e baixa cada página do mesmo site uma vez. Só faz GET, com um User-Agent que se identifica e uma
  pausa entre os pedidos; não envia formulário, não executa JavaScript e não faz login. Grava PASTA/paginas/NNN.html e
  PASTA/indice.json (endereço pedido, endereço final, status, arquivo, data e hora UTC, sha256).
- contar: para cada padrão, diz em quantas páginas do índice ele aparece ("N de M páginas"), em quais e, com
  --detalhe, quais trechos casaram. Conta no HTML baixado: o que só aparece depois do JavaScript não entra, e isso se
  confere no navegador. Termina com a linha `refazer:`.

Sem --padrao, usa PADROES, os achados comuns do diagnóstico. Uma página que falhou ao baixar fica fora da conta e
aparece como falha: "todas" e "nenhuma" só valem sobre as páginas lidas, ditas no texto.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

UA = "revisar-site/1.0 (leitura publica para diagnostico)"
CANDIDATOS = ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml")
MAX_SITEMAPS = 60

# nome: (regex, o que prova). Conta no código HTML de cada página, sem diferenciar maiúsculas.
PADROES = {
    "whatsapp_link": (r"wa\.me/|api\.whatsapp\.com|web\.whatsapp\.com|whatsapp://", "link que abre conversa no WhatsApp"),
    "telefone_link": (r"href\s*=\s*[\"']tel:", "link que liga para um telefone"),
    "formulario": (r"<form\b", "formulário na página"),
    "privacidade": (r"privacidade|privacy|lgpd", "menção a privacidade ou LGPD"),
    "medicao": (r"googletagmanager\.com|gtag\(|google-analytics\.com|fbq\(|connect\.facebook\.net|clarity\.ms|"
                r"hotjar\.com", "ferramenta de medição no código"),
    "zoom_bloqueado": (r"user-scalable\s*=\s*(?:0|no)\b|maximum-scale\s*=\s*1(?:\.0)?(?![\d.])",
                       "o código pede ao celular para bloquear o zoom"),
    "recurso_http": (r"(?:src|srcset)\s*=\s*[\"'][^\"']*http://",
                     "imagem ou script chamado por endereço não seguro (http://)"),
    "link_vazio": (r"href\s*=\s*[\"']#[\"']", "link que aponta para \"#\" (não leva a lugar nenhum)"),
    "lorem": (r"lorem ipsum", "texto de preenchimento do modelo"),
    "copyright": (r"(?:©|&copy;|&#169;|copyright)\s*(?:©|&copy;|&#169;)?\s*(?:\d{4})", "ano do copyright"),
}


def mesmo_site(a: str, b: str) -> bool:
    ha = urllib.parse.urlsplit(a).hostname or ""
    hb = urllib.parse.urlsplit(b).hostname or ""
    return ha.removeprefix("www.") == hb.removeprefix("www.")


def ler_sitemap(xml: bytes) -> tuple[str, list[str]]:
    """Devolve ("indice" | "paginas", endereços) de um sitemap, aceitando gzip e qualquer namespace. Só vale o <loc>
    filho direto de <url> ou de <sitemap>: o <image:loc> das imagens não é página."""
    if xml[:2] == b"\x1f\x8b":
        xml = gzip.decompress(xml)
    raiz = ET.fromstring(xml)
    tipo = "indice" if raiz.tag.rsplit("}", 1)[-1].lower() == "sitemapindex" else "paginas"
    locs = []
    for item in raiz:
        for filho in item:
            if filho.tag.rsplit("}", 1)[-1].lower() == "loc" and filho.text and filho.text.strip():
                locs.append(filho.text.strip())
                break
    return tipo, locs


def sitemaps_do_robots(texto: str, base: str) -> list[str]:
    return [urllib.parse.urljoin(base, linha.split(":", 1)[1].strip())
            for linha in texto.splitlines() if linha.lower().startswith("sitemap:")]


def baixar(url: str, tempo: int = 30) -> tuple[int, str, bytes]:
    pedido = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})
    try:
        with urllib.request.urlopen(pedido, timeout=tempo) as r:
            return r.status, r.geturl(), r.read()
    except urllib.error.HTTPError as e:
        return e.code, url, b""


def percorrer(fila: list[str], inicio: str, pausa: float) -> tuple[list[str], list[str]]:
    fila, vistos, paginas, lidos = list(fila), set(), [], []
    while fila and len(vistos) < MAX_SITEMAPS:
        sm = fila.pop(0)
        if sm in vistos:
            continue
        vistos.add(sm)
        time.sleep(pausa)
        try:
            status, _, corpo = baixar(sm)
        except (urllib.error.URLError, TimeoutError, OSError):
            continue
        if status != 200 or not corpo.strip():
            continue
        try:
            tipo, locs = ler_sitemap(corpo)
        except ET.ParseError:
            continue
        lidos.append(sm)
        if tipo == "indice":
            fila.extend(l for l in locs if l not in vistos)
        else:
            paginas.extend(l for l in locs if mesmo_site(l, inicio) and l not in paginas)
    return paginas, lidos


def paginas_do_mapa(inicio: str, pausa: float) -> tuple[list[str], list[str]]:
    """Mapas do robots.txt; sem eles, o primeiro endereço padrão que tiver páginas (um só, para não somar mapas
    diferentes do mesmo site, como o do plugin de SEO e o do próprio WordPress)."""
    raiz = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(inicio))
    try:
        status, _, corpo = baixar(raiz + "/robots.txt")
    except (urllib.error.URLError, TimeoutError, OSError):
        status, corpo = 0, b""
    entradas = sitemaps_do_robots(corpo.decode("utf-8", "replace"), raiz) if status == 200 else []
    if entradas:
        return percorrer(entradas, inicio, pausa)
    for c in CANDIDATOS:
        paginas, lidos = percorrer([raiz + c], inicio, pausa)
        if paginas:
            return paginas, lidos
    return [], []


def cmd_baixar(a: argparse.Namespace) -> int:
    pasta = Path(a.pasta)
    (pasta / "paginas").mkdir(parents=True, exist_ok=True)
    paginas, mapas = paginas_do_mapa(a.url, a.pausa)
    if not paginas:
        print("Nenhuma página no mapa do site. Sem sitemap, a contagem inteira não é possível: diga no relatório quais "
              "páginas foram lidas.", file=sys.stderr)
        return 1
    indice = {"inicio": a.url, "mapas": mapas, "quando_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
              "paginas": []}
    for n, url in enumerate(paginas[: a.max], 1):
        time.sleep(a.pausa)
        try:
            status, final, corpo = baixar(url)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            indice["paginas"].append({"url": url, "falha": str(e)[:200]})
            continue
        item = {"url": url, "final": final, "status": status, "quando_utc": dt.datetime.now(dt.timezone.utc)
                .strftime("%Y-%m-%d %H:%M:%S")}
        if status == 200 and corpo:
            arq = f"paginas/{n:03d}.html"
            (pasta / arq).write_bytes(corpo)
            item.update(arquivo=arq, sha256=hashlib.sha256(corpo).hexdigest())
        else:
            item["falha"] = f"status {status}"
        indice["paginas"].append(item)
    if len(paginas) > a.max:
        indice["cortado"] = f"o mapa tem {len(paginas)} páginas; baixadas {a.max} (--max)"
    (pasta / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
    lidas = sum(1 for p in indice["paginas"] if "arquivo" in p)
    print(f"{lidas} de {len(indice['paginas'])} páginas do mapa baixadas em {pasta} ({indice['quando_utc']} UTC).")
    for p in indice["paginas"]:
        if "falha" in p:
            print(f"  falhou: {p['url']} ({p['falha']})")
    if "cortado" in indice:
        print("  " + indice["cortado"])
    return 0


def contar(pasta: Path, padroes: dict[str, tuple[str, str]]) -> dict:
    indice = json.loads((pasta / "indice.json").read_text(encoding="utf-8"))
    lidas = [p for p in indice["paginas"] if "arquivo" in p]
    falhas = [p["url"] for p in indice["paginas"] if "arquivo" not in p]
    res = {"inicio": indice.get("inicio"), "quando_utc": indice.get("quando_utc"), "lidas": len(lidas),
           "falhas": falhas, "padroes": {}}
    for nome, (rx, prova) in padroes.items():
        r = re.compile(rx, re.I)
        com, trechos = [], {}
        for p in lidas:
            html = (pasta / p["arquivo"]).read_text(encoding="utf-8", errors="replace")
            achados = [m.group(0) for m in r.finditer(html)]
            if achados:
                com.append(p["url"])
                for t in achados:
                    t = re.sub(r"\s+", " ", t)[:80]
                    trechos[t] = trechos.get(t, 0) + 1
        res["padroes"][nome] = {"regex": rx, "prova": prova, "com": com,
                                "sem": [p["url"] for p in lidas if p["url"] not in com],
                                "trechos": dict(sorted(trechos.items(), key=lambda kv: -kv[1])[:15])}
    return res


def cmd_contar(a: argparse.Namespace) -> int:
    pasta = Path(a.pasta)
    padroes = dict(PADROES)
    if a.padrao:
        padroes = {}
        for p in a.padrao:
            nome, _, rx = p.partition("=")
            if not rx:
                print(f"--padrao precisa de NOME=REGEX: {p}", file=sys.stderr)
                return 2
            padroes[nome] = (rx, "padrão pedido")
    res = contar(pasta, padroes)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0
    m = res["lidas"]
    print(f"Varredura de {res['inicio']} ({res['quando_utc']} UTC): {m} páginas lidas do mapa do site.")
    if res["falhas"]:
        print(f"Fora da conta (falharam ao baixar): {len(res['falhas'])}: " + ", ".join(res["falhas"]))
    for nome, d in res["padroes"].items():
        print(f"- {nome}: {len(d['com'])} de {m} páginas · {d['prova']}")
        if a.detalhe and nome in a.detalhe:
            for u in d["com"]:
                print(f"    com: {u}")
            for u in d["sem"]:
                print(f"    sem: {u}")
            for t, q in d["trechos"].items():
                print(f"    trecho ({q}x): {t}")
    extra = "".join(f' --padrao "{p}"' for p in (a.padrao or []))
    print(f"refazer: python3 .claude/skills/revisar-site/scripts/varrer_site.py contar {pasta}{extra}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("baixar", help="baixa as páginas do mapa do site")
    b.add_argument("url")
    b.add_argument("--pasta", required=True)
    b.add_argument("--max", type=int, default=300)
    b.add_argument("--pausa", type=float, default=1.0, help="segundos entre pedidos (padrão 1)")
    c = sub.add_parser("contar", help="conta os padrões nas páginas baixadas")
    c.add_argument("pasta")
    c.add_argument("--padrao", action="append", help="NOME=REGEX (repetível); sem ele, os padrões comuns")
    c.add_argument("--detalhe", action="append", help="nome do padrão para listar páginas e trechos")
    c.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    return cmd_baixar(a) if a.cmd == "baixar" else cmd_contar(a)


if __name__ == "__main__":
    sys.exit(main())
