#!/usr/bin/env python3
"""Checklist técnico de site: recebe uma pasta (site salvo ou em construção) ou uma URL e lista os problemas.

Uso:
  python3 .claude/skills/revisar-site/scripts/checklist_site.py PASTA_OU_URL [--ficha ficha.json] [--horario "Seg a Sex 8h-18h; Sáb 8h-13h"]
                                      [--ano 2026] [--json] [--max-paginas 20]

- Pasta: lê todos os .html, sem rede. URL: baixa a página e as páginas internas ligadas a ela (até --max-paginas),
  com um User-Agent que se identifica; não envia formulário nem executa JavaScript.
- --ficha: JSON com contatos[].telefone (o telefone confirmado pelo dono) para comparar o telefone do site com o telefone confirmado.
- --horario: horário real informado pelo dono, para comparar com o horário escrito no site.
Sai com código 1 se houver erro. Não mede desempenho real (para isso: Lighthouse).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from pathlib import Path

UA = "checklist-site/1.0 (verificacao tecnica)"
TITULOS_GENERICOS = {"home", "início", "inicio", "página inicial", "pagina inicial", "untitled", "document",
                     "sem título", "meu site", "site", "index"}
TIPOS_LOCAL = {"localbusiness", "store", "petstore", "animalshelter", "veterinarycare", "restaurant", "barbershop",
               "beautysalon", "hairsalon", "optician", "liquorstore", "clothingstore", "hardwarestore",
               "autopartsstore", "healthandbeautybusiness", "professionalservice", "foodestablishment",
               "homeandconstructionbusiness", "medicalbusiness", "automotivebusiness", "bookstore", "grocerystore"}
CAMPOS_PESSOAIS = re.compile(r"nome|name|tel|fone|phone|whats|e-?mail|cpf|endere|address", re.I)
# evento de conversão de verdade; o "dataLayer.push(arguments)" do trecho de instalação do gtag não conta
RE_EVENTO = re.compile(r"gtag\(\s*['\"]event['\"]|dataLayer\.push\(\s*\{[^)]*\bevent\b|fbq\(\s*['\"]track(?:Custom)?['\"]")
IDS = ("html-lang", "viewport", "title", "meta-description", "h1", "img-alt", "img-dimensoes", "script-bloqueante",
       "conteudo-misto", "canonical", "open-graph", "link-quebrado", "whatsapp-numero", "whatsapp-texto",
       "telefone-divergente", "dados-estruturados", "mensuracao", "mensuracao-evento", "formulario-privacidade",
       "conteudo-desatualizado", "horario-divergente", "horario", "robots", "sitemap", "politica-privacidade",
       "https", "pagina-inacessivel")


@dataclass
class Achado:
    id: str
    nivel: str  # erro | aviso | info
    pagina: str
    detalhe: str

    def __post_init__(self):
        assert self.id in IDS, f"checagem sem registro em IDS: {self.id}"


@dataclass
class Pagina:
    caminho: str
    lang: str | None = None
    viewport: bool = False
    title: str | None = None
    description: str | None = None
    canonical: str | None = None
    og: bool = False
    h1: int = 0
    imgs: list = field(default_factory=list)          # dicts com src, alt, width, height
    scripts_head: list = field(default_factory=list)  # dicts com src, async, defer, type
    scripts_texto: list = field(default_factory=list)
    links: list = field(default_factory=list)         # hrefs
    recursos: list = field(default_factory=list)      # (tag, url) de src/href que carregam recurso
    jsonld: list = field(default_factory=list)
    forms: list = field(default_factory=list)         # dicts com campos, texto
    texto: str = ""
    onclicks: list = field(default_factory=list)


class Leitor(HTMLParser):
    def __init__(self, caminho: str):
        super().__init__(convert_charrefs=True)
        self.p = Pagina(caminho)
        self.no_head = False
        self.no_title = False
        self.no_script = None
        self.form = None
        self.partes_texto: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        p = self.p
        if tag == "html":
            p.lang = a.get("lang") or None
        elif tag == "head":
            self.no_head = True
        elif tag == "title":
            self.no_title = True
            p.title = ""
        elif tag == "meta":
            nome = (a.get("name") or a.get("property") or "").lower()
            if nome == "viewport":
                p.viewport = True
            elif nome == "description":
                p.description = a.get("content", "")
            elif nome.startswith("og:"):
                p.og = True
        elif tag == "link":
            rel = a.get("rel", "").lower()
            if rel == "canonical":
                p.canonical = a.get("href")
            if "stylesheet" in rel or "icon" in rel or "preload" in rel:
                p.recursos.append(("link", a.get("href", "")))
        elif tag == "h1":
            p.h1 += 1
        elif tag == "img":
            p.imgs.append({"src": a.get("src", ""), "alt": a.get("alt"), "width": a.get("width"),
                           "height": a.get("height"), "loading": a.get("loading")})
            p.recursos.append(("img", a.get("src", "")))
        elif tag in ("iframe", "video", "audio", "source"):
            p.recursos.append((tag, a.get("src", "")))
        elif tag == "script":
            self.no_script = {"src": a.get("src"), "async": "async" in a, "defer": "defer" in a,
                              "type": a.get("type", ""), "texto": ""}
            if a.get("src"):
                p.recursos.append(("script", a["src"]))
                if self.no_head:
                    p.scripts_head.append(self.no_script)
        elif tag == "a":
            p.links.append(a.get("href", ""))
            if a.get("onclick"):
                p.onclicks.append(a["onclick"])
        elif tag in ("button",) and a.get("onclick"):
            p.onclicks.append(a["onclick"])
        elif tag == "form":
            self.form = {"campos": [], "texto": "", "action": a.get("action", ""), "onsubmit": a.get("onsubmit", "")}
        elif tag in ("input", "select", "textarea") and self.form is not None:
            self.form["campos"].append(" ".join(filter(None, [a.get("name"), a.get("id"), a.get("type"),
                                                             a.get("placeholder"), a.get("autocomplete")])))
            if a.get("type", "").lower() == "checkbox":
                self.form["campos"].append("checkbox")

    def handle_endtag(self, tag):
        if tag == "head":
            self.no_head = False
        elif tag == "title":
            self.no_title = False
        elif tag == "script" and self.no_script is not None:
            if self.no_script["type"] == "application/ld+json":
                self.p.jsonld.append(self.no_script["texto"])
            elif not self.no_script["src"]:
                self.p.scripts_texto.append(self.no_script["texto"])
            self.no_script = None
        elif tag == "form" and self.form is not None:
            self.p.forms.append(self.form)
            self.form = None

    def handle_data(self, data):
        if self.no_script is not None:
            self.no_script["texto"] += data
            return
        if self.no_title:
            self.p.title = (self.p.title or "") + data
        self.partes_texto.append(data)
        if self.form is not None:
            self.form["texto"] += " " + data

    def fechar(self) -> Pagina:
        self.close()
        self.p.texto = re.sub(r"\s+", " ", " ".join(self.partes_texto)).strip()
        return self.p


def ler_pagina(html: str, caminho: str) -> Pagina:
    leitor = Leitor(caminho)
    leitor.feed(html)
    return leitor.fechar()


# ---------------------------------------------------------------- origem: pasta ou URL

def paginas_da_pasta(pasta: Path):
    for p in sorted(pasta.rglob("*.html")):
        yield p.relative_to(pasta).as_posix(), p.read_text(encoding="utf-8", errors="replace")


def baixar(url: str) -> tuple[str, str, dict]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        corpo = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", errors="replace")
        return r.geturl(), corpo, dict(r.headers)


def paginas_da_url(url: str, maximo: int):
    host = urllib.parse.urlparse(url).netloc
    fila, vistos = [url], set()
    while fila and len(vistos) < maximo:
        u = fila.pop(0).split("#")[0]
        if u in vistos:
            continue
        vistos.add(u)
        try:
            final, html, cab = baixar(u)
        except Exception as e:  # noqa: BLE001
            yield u, None, {"erro": str(e)}
            continue
        yield final, html, cab
        for href in re.findall(r'href=["\']([^"\'#]+)', html):
            alvo = urllib.parse.urljoin(final, href)
            if urllib.parse.urlparse(alvo).netloc == host and not re.search(r"\.(pdf|jpe?g|png|gif|svg|webp|css|js|zip)$", alvo, re.I):
                fila.append(alvo)


# ---------------------------------------------------------------- checagens

def digitos(tel: str) -> str:
    d = re.sub(r"\D", "", tel or "")
    return d[2:] if d.startswith("55") and len(d) >= 12 else d


def telefones_da_ficha(ficha: dict) -> set[str]:
    return {digitos(c.get("telefone", "")) for c in ficha.get("contatos", []) if c.get("telefone")}


def horas(texto: str) -> set[int]:
    return {int(h) for h in re.findall(r"\b([01]?\d|2[0-3])\s*(?:h|:00)", texto or "", re.I)}


def trechos_de_horario(texto: str) -> list[str]:
    padrao = r"((?:seg|ter|qua|qui|sex|s[áa]b|dom)[^.|]{0,60}?\d{1,2}\s*(?:h|:00)[^.|]{0,40}?\d{1,2}\s*(?:h|:00))"
    return [m.group(1).strip() for m in re.finditer(padrao, texto, re.I)]


def checar_pagina(p: Pagina, a: argparse.Namespace, ficha: dict | None, existe) -> list[Achado]:
    r: list[Achado] = []
    add = lambda i, n, d: r.append(Achado(i, n, p.caminho, d))  # noqa: E731
    if not p.lang:
        add("html-lang", "erro", "<html> sem atributo lang (leitor de tela e buscador não sabem o idioma)")
    if not p.viewport:
        add("viewport", "erro", "sem <meta name=\"viewport\">: a página não se ajusta ao celular")
    t = (p.title or "").strip()
    if not t:
        add("title", "erro", "sem <title>")
    elif t.lower() in TITULOS_GENERICOS or len(t) < 10:
        add("title", "erro", f"título genérico ou curto demais: '{t}' (diga o serviço e a cidade)")
    elif len(t) > 65:
        add("title", "aviso", f"título com {len(t)} caracteres (o buscador corta perto de 60)")
    if p.description is None or not p.description.strip():
        add("meta-description", "erro", "sem meta description")
    elif not 50 <= len(p.description) <= 160:
        add("meta-description", "aviso", f"meta description com {len(p.description)} caracteres (ideal 50 a 160)")
    if p.h1 != 1:
        add("h1", "aviso", f"{p.h1} títulos <h1> (o esperado é 1)")
    sem_alt = [i["src"] for i in p.imgs if i["alt"] is None]
    if sem_alt:
        add("img-alt", "erro", f"{len(sem_alt)} imagem(ns) sem alt: {', '.join(sem_alt[:5])}")
    sem_dim = [i["src"] for i in p.imgs if not (i["width"] and i["height"])]
    if sem_dim:
        add("img-dimensoes", "aviso", f"{len(sem_dim)} imagem(ns) sem width e height (a página pula ao carregar, CLS): "
                                      f"{', '.join(sem_dim[:5])}")
    bloqueantes = [s["src"] for s in p.scripts_head if not s["async"] and not s["defer"] and s["type"] != "module"]
    if bloqueantes:
        add("script-bloqueante", "aviso", f"script síncrono no <head> atrasa a primeira pintura: {', '.join(bloqueantes)}")
    mistos = [u for _, u in p.recursos if u.lower().startswith("http://")]
    if mistos:
        add("conteudo-misto", "erro", f"recurso carregado por http:// (o navegador bloqueia ou alerta em https): "
                                      f"{', '.join(mistos[:5])}")
    if p.canonical is None:
        add("canonical", "aviso", "sem <link rel=\"canonical\">")
    if not p.og:
        add("open-graph", "aviso", "sem tags Open Graph (o link compartilhado no WhatsApp sai sem imagem e título)")
    # links internos
    for href in p.links:
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")) or re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I):
            continue
        if not existe(p.caminho, href):
            add("link-quebrado", "erro", f"link interno para '{href}' não existe")
    # WhatsApp
    whats = [h for h in p.links if re.search(r"wa\.me/|api\.whatsapp\.com/send|whatsapp://send", h or "", re.I)]
    for h in whats:
        num = re.search(r"(?:wa\.me/|phone=)(\+?\d+)", h)
        if num and ficha:
            if digitos(num.group(1)) not in telefones_da_ficha(ficha):
                add("whatsapp-numero", "erro", f"botão de WhatsApp com número que não é o da ficha: {num.group(1)}")
        if "text=" not in h:
            add("whatsapp-texto", "aviso", f"link de WhatsApp sem mensagem pré-preenchida: {h}")
    # telefones no texto
    if ficha:
        for m in re.finditer(r"(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}[-\s.]?\d{4}", p.texto):
            if digitos(m.group(0)) not in telefones_da_ficha(ficha):
                add("telefone-divergente", "erro", f"telefone no texto que não é o da ficha: {m.group(0)}")
    # dados estruturados
    tipos = set()
    for bloco in p.jsonld:
        try:
            dados = json.loads(bloco)
        except json.JSONDecodeError:
            add("dados-estruturados", "erro", "JSON-LD inválido")
            continue
        for item in (dados if isinstance(dados, list) else dados.get("@graph", [dados]) if isinstance(dados, dict) else []):
            if isinstance(item, dict):
                tp = item.get("@type")
                tipos |= {x.lower() for x in (tp if isinstance(tp, list) else [tp]) if isinstance(x, str)}
    if not tipos & TIPOS_LOCAL:
        add("dados-estruturados", "erro", "sem dados estruturados de negócio local (JSON-LD LocalBusiness ou subtipo)")
    # mensuração
    js = " ".join(p.scripts_texto) + " " + " ".join(s or "" for _, s in p.recursos) + " " + " ".join(p.onclicks)
    tem_medicao = re.search(r"googletagmanager\.com|gtag\(|google-analytics\.com|fbq\(|connect\.facebook\.net|dataLayer", js)
    if not tem_medicao:
        add("mensuracao", "erro", "nenhuma tag de mensuração (GA4, Tag Manager ou Pixel): cliques e pedidos não são medidos")
    elif (whats or p.forms) and not RE_EVENTO.search(js + " " + " ".join(f.get("onsubmit", "") for f in p.forms)):
        add("mensuracao-evento", "aviso", "há tag de mensuração, mas nenhum evento no clique de WhatsApp ou no formulário")
    # formulários com dado pessoal
    for f in p.forms:
        coleta = any(CAMPOS_PESSOAIS.search(c) for c in f["campos"])
        avisa = re.search(r"privacidade|privacy|lgpd|consent|finalidade", f["texto"] + " " + " ".join(p.links), re.I)
        if coleta and not avisa:
            add("formulario-privacidade", "erro", "formulário coleta dado pessoal sem aviso de finalidade nem link para a "
                                                  "política de privacidade (LGPD)")
    # conteúdo desatualizado
    for m in re.finditer(r"©\s*(\d{4})", p.texto):
        if int(m.group(1)) < a.ano - 1:
            add("conteudo-desatualizado", "aviso", f"rodapé com © {m.group(1)}")
    for m in re.finditer(r"(black friday|natal|promo[cç][aã]o|páscoa|dia das m[aã]es|dia dos pais)[^.]{0,40}?\b(20\d{2})\b", p.texto, re.I):
        if int(m.group(2)) < a.ano:
            add("conteudo-desatualizado", "erro", f"promoção vencida no ar: '{m.group(0)}'")
    # horário
    trechos = trechos_de_horario(p.texto)
    if trechos and a.horario and horas(" ".join(trechos)) != horas(a.horario):
        add("horario-divergente", "erro", f"horário no site ({'; '.join(trechos)}) difere do informado ({a.horario})")
    elif trechos:
        add("horario", "info", f"horário escrito no site: {'; '.join(trechos)} (confira com o Perfil da Empresa)")
    return r


def checar_site(paginas: list[Pagina], arquivos: set[str], pasta: bool) -> list[Achado]:
    r: list[Achado] = []
    if pasta:
        if "robots.txt" not in arquivos:
            r.append(Achado("robots", "aviso", "(site)", "sem robots.txt"))
        if "sitemap.xml" not in arquivos:
            r.append(Achado("sitemap", "aviso", "(site)", "sem sitemap.xml"))
    if any(p.forms for p in paginas) and not any(re.search(r"privacidade|privacy", p.caminho, re.I) for p in paginas):
        r.append(Achado("politica-privacidade", "erro", "(site)", "o site coleta dados e não tem página de política de privacidade"))
    return r


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("alvo")
    ap.add_argument("--ficha", type=Path)
    ap.add_argument("--horario")
    ap.add_argument("--ano", type=int, default=dt.date.today().year)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--max-paginas", type=int, default=20)
    a = ap.parse_args(argv)
    ficha = json.loads(a.ficha.read_text(encoding="utf-8")) if a.ficha else None
    achados: list[Achado] = []
    paginas: list[Pagina] = []
    if re.match(r"^https?://", a.alvo):
        if a.alvo.startswith("http://"):
            achados.append(Achado("https", "erro", a.alvo, "endereço sem https"))
        urls = set()
        brutas = list(paginas_da_url(a.alvo, a.max_paginas))
        for u, html, cab in brutas:
            if html is not None:
                urls.add(u.rstrip("/"))
        for u, html, cab in brutas:
            if html is None:
                achados.append(Achado("pagina-inacessivel", "erro", u, cab.get("erro", "")))
                continue
            if not u.startswith("https://"):
                achados.append(Achado("https", "erro", u, "página servida sem https"))
            p = ler_pagina(html, u)
            paginas.append(p)

            def existe(origem, href, _u=u):
                alvo = urllib.parse.urljoin(_u, href).split("#")[0].rstrip("/")
                if urllib.parse.urlparse(alvo).netloc != urllib.parse.urlparse(_u).netloc or alvo in urls:
                    return True
                try:
                    baixar(alvo)
                    return True
                except Exception:  # noqa: BLE001
                    return False
            achados += checar_pagina(p, a, ficha, existe)
        achados += checar_site(paginas, set(), pasta=False)
    else:
        pasta = Path(a.alvo)
        if not pasta.is_dir():
            print(f"pasta não encontrada: {pasta}", file=sys.stderr)
            return 2
        arquivos = {p.relative_to(pasta).as_posix() for p in pasta.rglob("*") if p.is_file()}

        def existe(origem, href):
            caminho = urllib.parse.unquote(href.split("#")[0].split("?")[0])
            if not caminho:
                return True
            base = (pasta / origem).parent
            alvo = (pasta / caminho.lstrip("/")) if caminho.startswith("/") else (base / caminho)
            return alvo.exists() or (alvo / "index.html").exists()
        for rel, html in paginas_da_pasta(pasta):
            p = ler_pagina(html, rel)
            paginas.append(p)
            achados += checar_pagina(p, a, ficha, existe)
        if not paginas:
            print("nenhum .html na pasta", file=sys.stderr)
            return 2
        achados += checar_site(paginas, arquivos, pasta=True)
    if a.json:
        print(json.dumps([asdict(x) for x in achados], ensure_ascii=False, indent=1))
    else:
        for nivel in ("erro", "aviso", "info"):
            grupo = [x for x in achados if x.nivel == nivel]
            if grupo:
                print(f"## {nivel.upper()} ({len(grupo)})")
                for x in grupo:
                    print(f"- [{x.id}] {x.pagina}: {x.detalhe}")
        print(f"{len(paginas)} página(s); {sum(x.nivel == 'erro' for x in achados)} erro(s), "
              f"{sum(x.nivel == 'aviso' for x in achados)} aviso(s).")
    return 1 if any(x.nivel == "erro" for x in achados) else 0


if __name__ == "__main__":
    sys.exit(main())
