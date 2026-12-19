"""Skill revisar-site (checklist_site.py): acusa cada defeito de um site de exemplo e não acusa o site correto.

Os sites de exemplo ficam aqui, no próprio teste, para cada checagem ter um defeito que ela precisa acusar.
Origem: operacao-digital-local (qualidade/checklist_site.py); as duas cópias andam juntas.
"""
import contextlib
import functools
import http.server
import io
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / ".claude" / "skills" / "revisar-site" / "scripts"))
import checklist_site as cs  # noqa: E402

FICHA = {"contatos": [{"papel": "dono", "telefone": "+55 62 90000-1111"}]}
HORARIO = "Seg a Sex 8h-18h; Sáb 8h-13h"

CABECA_BOA = """<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Banho e tosa com hora marcada em Aparecida de Goiânia. Agende pelo WhatsApp e busque o pet no mesmo dia.">
<link rel="canonical" href="https://exemplo.test/"><meta property="og:title" content="Exemplo Pet">
<script async src="https://www.googletagmanager.com/gtag/js?id=G-TESTE"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag('js',new Date());gtag('config','G-TESTE');</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"PetStore","name":"Exemplo Pet"}</script>"""

SITE_BOM = {
    "index.html": f"""<!doctype html><html lang="pt-BR"><head>{CABECA_BOA}
<title>Banho e tosa em Aparecida de Goiânia | Exemplo Pet</title></head><body>
<h1>Banho e tosa</h1>
<img src="img/banho.jpg" alt="Cachorro depois do banho" width="800" height="600">
<a href="https://wa.me/5562900001111?text=Ol%C3%A1%2C%20quero%20agendar" onclick="gtag('event','clique_whatsapp')">WhatsApp</a>
<a href="contato.html">Contato</a> <a href="politica-de-privacidade.html">Privacidade</a>
<p>Atendimento: Seg a Sex 8h às 18h; Sáb 8h às 13h. Telefone (62) 90000-1111.</p><p>© 2026 Exemplo Pet</p>
</body></html>""",
    "contato.html": f"""<!doctype html><html lang="pt-BR"><head>{CABECA_BOA}
<title>Contato e agendamento | Exemplo Pet</title></head><body><h1>Contato</h1>
<form action="https://exemplo.test/webhook" onsubmit="gtag('event','generate_lead')">
<input name="nome" type="text"><input name="telefone" type="tel">
<p>Usamos seu nome e telefone só para responder ao pedido. Veja a <a href="politica-de-privacidade.html">política de privacidade</a>.</p>
<button type="submit">Enviar</button></form></body></html>""",
    "politica-de-privacidade.html": f"""<!doctype html><html lang="pt-BR"><head>{CABECA_BOA}
<title>Política de privacidade | Exemplo Pet</title></head><body><h1>Política de privacidade</h1>
<p>Quem trata os dados, para quê e por quanto tempo.</p></body></html>""",
    "img/banho.jpg": "",
    "robots.txt": "User-agent: *\nAllow: /\nSitemap: https://exemplo.test/sitemap.xml\n",
    "sitemap.xml": "<?xml version=\"1.0\"?><urlset></urlset>\n",
}

SITE_RUIM = {
    "index.html": """<!doctype html><html><head><title>Home</title>
<script src="js/carrossel.js"></script></head><body>
<h1>Bem-vindo</h1><h1>Nossos serviços</h1>
<img src="img/banho.jpg"><img src="http://cdn.exemplo.test/logo.png" alt="Logo">
<a href="servicos.html">Serviços</a> <a href="contato.html">Contato</a>
<a href="https://wa.me/5562900002222">Fale no WhatsApp</a>
<p>Atendimento: Seg a Sex 8h às 17h. Ligue (62) 90000-3333.</p>
<p>Promoção de Natal 2024: banho com 20% de desconto.</p><p>© 2019 Exemplo Pet</p>
</body></html>""",
    "contato.html": """<!doctype html><html lang="pt-BR"><head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Contato e agendamento | Exemplo Pet</title><meta name="description" content="Fale conosco.">
<script async src="https://www.googletagmanager.com/gtag/js?id=G-TESTE"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag('config','G-TESTE');</script>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"PetStore",</script>
</head><body><h1>Contato</h1>
<form action="https://exemplo.test/webhook"><input name="nome"><input name="whatsapp" type="tel">
<button>Enviar</button></form></body></html>""",
    "img/banho.jpg": "",
}

# o que cada checagem precisa acusar no site ruim: (id, nível, página)
ESPERADO_RUIM = {
    ("html-lang", "erro", "index.html"),
    ("viewport", "erro", "index.html"),
    ("title", "erro", "index.html"),
    ("meta-description", "erro", "index.html"),
    ("meta-description", "aviso", "contato.html"),
    ("h1", "aviso", "index.html"),
    ("img-alt", "erro", "index.html"),
    ("img-dimensoes", "aviso", "index.html"),
    ("script-bloqueante", "aviso", "index.html"),
    ("conteudo-misto", "erro", "index.html"),
    ("canonical", "aviso", "index.html"),
    ("canonical", "aviso", "contato.html"),
    ("open-graph", "aviso", "index.html"),
    ("open-graph", "aviso", "contato.html"),
    ("link-quebrado", "erro", "index.html"),
    ("whatsapp-numero", "erro", "index.html"),
    ("whatsapp-texto", "aviso", "index.html"),
    ("telefone-divergente", "erro", "index.html"),
    ("dados-estruturados", "erro", "index.html"),
    ("dados-estruturados", "erro", "contato.html"),
    ("mensuracao", "erro", "index.html"),
    ("mensuracao-evento", "aviso", "contato.html"),
    ("formulario-privacidade", "erro", "contato.html"),
    ("conteudo-desatualizado", "aviso", "index.html"),
    ("conteudo-desatualizado", "erro", "index.html"),
    ("horario-divergente", "erro", "index.html"),
    ("robots", "aviso", "(site)"),
    ("sitemap", "aviso", "(site)"),
    ("politica-privacidade", "erro", "(site)"),
}


def gravar(site: dict, pasta: Path) -> Path:
    for rel, conteudo in site.items():
        alvo = pasta / rel
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(conteudo, encoding="utf-8")
    return pasta


def rodar(alvo: str, *extra: str) -> tuple[int, list]:
    with tempfile.TemporaryDirectory() as t:
        ficha = Path(t) / "ficha.json"
        ficha.write_text(json.dumps(FICHA), encoding="utf-8")
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            codigo = cs.main([alvo, "--ficha", str(ficha), "--horario", HORARIO, "--ano", "2026", "--json", *extra])
    return codigo, json.loads(saida.getvalue())


class ChecklistDePasta(unittest.TestCase):
    def test_site_ruim_tem_cada_defeito_acusado_e_nada_a_mais(self):
        with tempfile.TemporaryDirectory() as t:
            codigo, achados = rodar(str(gravar(SITE_RUIM, Path(t))))
        obtido = {(a["id"], a["nivel"], a["pagina"]) for a in achados if a["nivel"] != "info"}
        self.assertEqual(codigo, 1)
        self.assertEqual(sorted(ESPERADO_RUIM - obtido), [], "defeitos não acusados")
        self.assertEqual(sorted(obtido - ESPERADO_RUIM), [], "acusações a mais")

    def test_site_correto_passa_sem_erro_nem_aviso(self):
        with tempfile.TemporaryDirectory() as t:
            codigo, achados = rodar(str(gravar(SITE_BOM, Path(t))))
        self.assertEqual([a for a in achados if a["nivel"] != "info"], [])
        self.assertEqual(codigo, 0)
        self.assertIn("horario", {a["id"] for a in achados}, "o horário encontrado deve aparecer como informação")

    def test_toda_checagem_de_pagina_tem_defeito_de_exemplo(self):
        ids_no_codigo = set(cs.IDS)
        cobertos = {i for i, _, _ in ESPERADO_RUIM} | {"horario", "https", "pagina-inacessivel"}
        self.assertEqual(sorted(ids_no_codigo - cobertos), [])

    def test_pasta_inexistente_ou_sem_html_sai_com_2(self):
        with tempfile.TemporaryDirectory() as t, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cs.main([str(Path(t) / "nao-existe")]), 2)
            self.assertEqual(cs.main([t]), 2)


class SilencioHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class ChecklistDeUrl(unittest.TestCase):
    """Modo URL contra um servidor local (sem internet): http, link quebrado e página que não abre."""

    def test_url_sem_https_e_link_quebrado(self):
        with tempfile.TemporaryDirectory() as t:
            gravar(SITE_RUIM, Path(t))
            servidor = http.server.ThreadingHTTPServer(
                ("127.0.0.1", 0), functools.partial(SilencioHandler, directory=t))
            threading.Thread(target=servidor.serve_forever, daemon=True).start()
            try:
                with mock.patch.dict(os.environ, {"no_proxy": "127.0.0.1,localhost", "NO_PROXY": "127.0.0.1,localhost"}):
                    codigo, achados = rodar(f"http://127.0.0.1:{servidor.server_address[1]}/index.html")
            finally:
                servidor.shutdown()
                servidor.server_close()
        ids = {a["id"] for a in achados}
        self.assertEqual(codigo, 1)
        self.assertTrue({"https", "link-quebrado", "pagina-inacessivel", "viewport", "mensuracao"} <= ids, ids)
        self.assertNotIn("robots", ids, "robots e sitemap só são conferidos na pasta")


if __name__ == "__main__":
    unittest.main()


# ---------- os outros scripts da skill: contraste, marcar e varrer_site ----------
import contraste  # noqa: E402
try:
    import marcar as marcador  # noqa: E402  (precisa do Pillow)
except ImportError:
    marcador = None
import varrer_site  # noqa: E402


class TestContraste(unittest.TestCase):
    def test_preto_no_branco_e_21(self):
        self.assertAlmostEqual(contraste.proporcao("#000000", "#FFFFFF"), 21.0, places=1)

    def test_cinza_claro_reprova_texto_normal(self):
        self.assertLess(contraste.proporcao("#AAAAAA", "#FFFFFF"), 4.5)


@unittest.skipUnless(marcador, "precisa do Pillow")
class TestMarcar(unittest.TestCase):
    def test_contorna_sem_mudar_o_resto(self):
        from PIL import Image
        im = Image.new("RGB", (100, 80), (255, 255, 255))
        out = marcador.marcar(im, [(10, 10, 60, 50)], espessura=3)
        self.assertEqual(out.size, (100, 80))
        self.assertEqual(out.getpixel((90, 70)), (255, 255, 255))
        self.assertNotEqual(out.getpixel((10, 30)), (255, 255, 255))


class TestVarrer(unittest.TestCase):
    def test_sitemap_ignora_imagem_e_reconhece_indice(self):
        xml = (b'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="x"><url><loc>https://a.test/</loc>'
               b'<image:image><image:loc>https://a.test/f.jpg</image:loc></image:image></url></urlset>')
        self.assertEqual(varrer_site.ler_sitemap(xml), ("paginas", ["https://a.test/"]))
        idx = b'<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><sitemap><loc>https://a.test/s1.xml</loc></sitemap></sitemapindex>'
        self.assertEqual(varrer_site.ler_sitemap(idx)[0], "indice")

    def test_contar_diz_n_de_m(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            (p / "paginas").mkdir()
            (p / "paginas" / "001.html").write_text("<p>Fale no WhatsApp</p>", encoding="utf-8")
            (p / "paginas" / "002.html").write_text("<p>nada</p>", encoding="utf-8")
            (p / "indice.json").write_text(json.dumps({"inicio": "https://a.test/", "paginas": [
                {"url": "https://a.test/1", "arquivo": "paginas/001.html"},
                {"url": "https://a.test/2", "arquivo": "paginas/002.html"},
                {"url": "https://a.test/3"}]}), encoding="utf-8")
            r = varrer_site.contar(p, {"zap": ("whatsapp", "")})
            self.assertEqual(r["lidas"], 2)
            self.assertEqual(r["padroes"]["zap"]["com"], ["https://a.test/1"])
            self.assertEqual(r["falhas"], ["https://a.test/3"])
