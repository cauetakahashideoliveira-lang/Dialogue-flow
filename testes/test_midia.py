"""Capacidade midia: ouvir (tom, volume, ritmo, eventos), ler legendas, escolher quadros e montar o dossiê."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
MIDIA = RAIZ / "controle-ir" / "capacidades" / "midia"
sys.path.insert(0, str(MIDIA))

import numpy as np  # noqa: E402

import audio  # noqa: E402
import transcrever  # noqa: E402
import video  # noqa: E402

TEM_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def tom(hz, seg=1.0, amp=0.3, taxa=16000):
    t = np.arange(int(seg * taxa)) / taxa
    return (amp * np.sin(2 * np.pi * hz * t)).astype(np.float32)


class TestOuvir(unittest.TestCase):
    def test_yin_acerta_tons_puros(self):
        for hz in (85, 140, 220, 330):
            f = audio.f0_yin(tom(hz))
            self.assertAlmostEqual(float(np.median(f[f > 0])), hz, delta=hz * 0.02)

    def test_tom_constante_nao_vira_silencio(self):
        # regressão: o corte de silêncio usava só o piso de energia; num sinal constante o piso = o nível
        f = audio.f0_yin(tom(180))
        self.assertGreater(float(np.mean(f > 0)), 0.8)

    def test_volume_constante_nao_e_silencio(self):
        # regressão: eventos() marcava áudio de nível constante (música contínua) inteiro como silêncio
        self.assertNotIn("silencio", audio.eventos(tom(220, 3)))

    def test_silencio_nao_tem_voz(self):
        self.assertEqual(float(audio.f0_yin(np.zeros(16000, np.float32)).max()), 0.0)

    def test_final_subindo_e_descendo(self):
        taxa = 16000
        t = np.arange(taxa) / taxa
        sobe = (0.3 * np.sin(2 * np.pi * np.cumsum(np.linspace(150, 260, taxa)) / taxa)).astype(np.float32)
        desce = (0.3 * np.sin(2 * np.pi * np.cumsum(np.linspace(260, 150, taxa)) / taxa)).astype(np.float32)
        for x, sinal in ((sobe, 1), (desce, -1)):
            c = audio.caracteristicas(x, 0, 1, audio.f0_yin(x), audio.energia_db(x))
            self.assertGreater(c["final_st_s"] * sinal, 3, c)
        self.assertEqual(t.size, taxa)

    def test_rotulos_comparam_com_o_proprio_falante(self):
        base = {"volume_db": -20.0, "tom_hz": 120.0, "faixa_st": 4.0, "silabas_s": 4.0}
        trechos = [dict(base, ini=i, fim=i + 1) for i in range(6)]
        trechos.append(dict(ini=6, fim=7, volume_db=-10.0, tom_hz=170.0, faixa_st=8.0, silabas_s=6.5))
        trechos.append(dict(ini=7, fim=8, volume_db=-32.0, tom_hz=100.0, faixa_st=2.0, silabas_s=2.5))
        out, b = audio.rotular(trechos)
        self.assertEqual(b["tom_hz"], 120.0)
        self.assertIn("energia ALTA", out[6]["leitura"])
        self.assertIn("bem mais alto", out[6]["leitura"])
        self.assertIn("energia BAIXA", out[7]["leitura"])
        self.assertEqual(out[0]["leitura"], "neutro para este falante")

    def test_hesitacao_pelo_texto(self):
        t = [{"ini": 0, "fim": 1, "texto": "Mas, é... talvez"}, {"ini": 1, "fim": 2, "texto": "certo"}]
        out, _ = audio.rotular(t)
        self.assertIn("hesitação", out[0]["leitura"])

    def test_eventos_separam_silencio_e_fala(self):
        x = np.concatenate([np.zeros(32000, np.float32), tom(140, 2) * (1 + np.sin(np.arange(32000) / 16000 * 2 *
                                                                              np.pi * 5)) / 2])
        ev = audio.resumir_eventos(audio.eventos(x))
        self.assertEqual(ev[0][0], "silencio")
        self.assertNotEqual(ev[-1][0], "silencio")


class TestLegendas(unittest.TestCase):
    def test_json3_junta_linhas_repetidas(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.pt.json3")
            json.dump({"events": [{"tStartMs": 0, "dDurationMs": 1500, "segs": [{"utf8": "olá pessoal"}]},
                                  {"tStartMs": 1500, "dDurationMs": 10, "segs": [{"utf8": "\n"}]},
                                  {"tStartMs": 1500, "dDurationMs": 1000, "segs": [{"utf8": "olá pessoal"}]},
                                  {"tStartMs": 2600, "dDurationMs": 1000, "segs": [{"utf8": "tudo "}, {"utf8": "bem"}]}]},
                      open(p, "w"))
            s = transcrever.ler_legenda(p)
        self.assertEqual([x["texto"] for x in s], ["olá pessoal", "tudo bem"])
        self.assertEqual(s[0]["fim"], 2.5)

    def test_vtt_com_rolagem(self):
        vtt = ("WEBVTT\n\n00:00:00.000 --> 00:00:02.000\n<c>bom dia</c>\n\n"
               "00:00:02.000 --> 00:00:04.000\nbom dia\ngente boa\n\n01:00:04.500 --> 01:00:05.000\nfim\n")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.vtt")
            open(p, "w").write(vtt)
            s = transcrever.ler_legenda(p)
        self.assertEqual(s[0]["texto"], "bom dia")
        self.assertEqual(s[1]["texto"], "gente boa")
        self.assertEqual(s[2]["ini"], 3604.5)

    def test_sem_motor_explica_como_instalar(self):
        with unittest.mock.patch.object(transcrever, "motores_disponiveis", return_value=[]):
            r = transcrever.transcrever("/nao/existe.wav")
        self.assertIsNone(r["motor"])
        self.assertIn("como_instalar", r)


class TestQuadros(unittest.TestCase):
    def test_tempos_incluem_cortes_intervalos_e_fim(self):
        t = video.escolher_tempos(20.0, [(5.0, 10.4), (5.2, 30.0), (9.0, 30.0), (12.0, 3.0)])
        motivos = dict(t)
        self.assertEqual(t[0], (0.0, "inicio"))
        self.assertIn(5.15, motivos)          # corte acima do limiar, um instante depois
        self.assertNotIn(5.35, motivos)       # corte a menos de 0,5 s do anterior
        self.assertEqual(motivos.get(9.15), "corte")
        self.assertEqual(t[-1][1], "fim")
        self.assertTrue(any(m == "intervalo" for _, m in t))

    def test_teto_de_quadros_guarda_os_cortes_fortes(self):
        cortes = [(float(i), 20.0 + i) for i in range(1, 200)]
        t = video.escolher_tempos(200.0, cortes, maximo=10)
        self.assertEqual(len(t), 10)
        self.assertEqual(t, sorted(t))


@unittest.skipUnless(TEM_FFMPEG, "ffmpeg ausente")
class TestPontaAPonta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.base = os.path.join(cls.tmp, "cir")
        v = os.path.join(cls.tmp, "v.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=navy:s=320x240:d=3",
                        "-f", "lavfi", "-i", "testsrc2=s=320x240:d=3", "-f", "lavfi", "-i",
                        "sine=f=180:d=6:sample_rate=16000", "-filter_complex", "[0][1]concat=n=2:v=1:a=0[v]",
                        "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-c:a", "aac", "-shortest", v], check=True)
        cls.video = v

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def rodar(self, pedido):
        env = dict(os.environ, CONTROLE_IR_DIR=self.base)
        r = subprocess.run([sys.executable, str(MIDIA / "principal.py")], input=json.dumps(pedido), env=env,
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_dossie_pelo_conector(self):
        r = self.rodar({"acao": "assistir", "arquivo": self.video, "esperar": True, "transcrever": False,
                        "ocr": False})
        self.assertEqual(r["status"], "pronto", r)
        pasta = os.path.join(self.base, "midia", r["id"])
        d = json.load(open(os.path.join(pasta, "dossie.json")))
        self.assertGreaterEqual(d["cortes_de_cena"], 1)
        self.assertTrue(d["mosaicos"])
        # um seno contínuo é tom sustentado sem ritmo de sílabas: música, não fala (sem fala, sem trechos)
        dur = {}
        for x in d["sons"]:
            dur[x["tipo"]] = dur.get(x["tipo"], 0) + x["fim"] - x["ini"]
        self.assertEqual(max(dur, key=dur.get), "musica", d["sons"])
        self.assertTrue(os.path.exists(self.video), "arquivo do dono não é apagado")
        md = open(os.path.join(pasta, "dossie.md"), encoding="utf-8").read()
        self.assertIn("Paisagem sonora", md)
        self.assertIn("quadros/q", md)

        v = self.rodar({"acao": "ver", "id": r["id"], "parte": "resumo"})
        self.assertIn("dossie", v)
        self.assertLess(len(json.dumps(v, ensure_ascii=False)), 200_000)  # LIMITE_SAIDA do registro
        self.assertLessEqual(len(v["_imagem"]["base64"]) * 3 / 4, 110_000)
        q = self.rodar({"acao": "ver", "id": r["id"], "parte": "quadro", "indice": 2})
        self.assertEqual(q["quadro"], 2)
        self.assertIn("_imagem", q)
        self.assertIn("erro", self.rodar({"acao": "ver", "id": r["id"], "parte": "quadro", "indice": 99}))
        self.assertIn("erro", self.rodar({"acao": "ver", "id": "../../etc"}))
        self.assertEqual(self.rodar({"acao": "listar"})["analises"][0]["id"], r["id"])

    def test_imagem_grande_e_reduzida_para_caber(self):
        import principal
        p = os.path.join(self.tmp, "grande.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=2560x1440", "-frames:v",
                        "1", p], check=True)
        self.assertGreater(os.path.getsize(p), 110_000)
        self.assertLessEqual(len(principal.imagem_b64(p)) * 3 / 4, 110_000)


class TestRegistro(unittest.TestCase):
    def test_midia_e_capacidade_embutida_valida(self):
        sys.path.insert(0, str(RAIZ / "controle-ir"))
        from controle_ir.capacidades import Registro
        with tempfile.TemporaryDirectory() as d:
            caps = {c["nome"]: c for c in Registro(RAIZ / "controle-ir" / "capacidades", Path(d)).listar()}
        self.assertEqual(caps["midia"]["estado"], "ativa", caps.get("midia"))
        self.assertIn("url", caps["midia"]["entrada"]["properties"])


import unittest.mock  # noqa: E402

if __name__ == "__main__":
    unittest.main()


class TestEstudar(unittest.TestCase):
    """Estudo de página/site contra um servidor local (sem internet, sem navegador)."""

    @classmethod
    def setUpClass(cls):
        import http.server
        import threading
        import docx
        cls.raiz = tempfile.mkdtemp()
        r = Path(cls.raiz)
        (r / "blog").mkdir()
        (r / "blog" / "index.html").write_text(
            "<html><head><title>Blog de IA</title></head><body><nav>menu</nav><main><h1>Blog de IA</h1>"
            "<p>Agentes e modelos.</p><a href='/blog/2002/'>arquivo</a> "
            "<a href='/blog/como-avaliar-agentes-de-ia/'>artigo</a> <a href='/blog/feed/'>feed</a> "
            "<a href='/blog/relatorio.docx'>relatório</a> <a href='https://outro.site/x'>fora</a>"
            "<iframe src='https://www.youtube.com/embed/abcdefghijk'></iframe>"
            "<a href='https://youtu.be/abcdefghijk?t=3'>mesmo vídeo</a></main></body></html>", encoding="utf-8")
        for p, t in (("2002", "Arquivo 2002"), ("como-avaliar-agentes-de-ia", "Como avaliar agentes")):
            (r / "blog" / p).mkdir()
            (r / "blog" / p / "index.html").write_text(f"<html><title>{t}</title><body><main><h1>{t}</h1>"
                                                       f"<p>{'texto ' * 50}</p></main></body></html>",
                                                       encoding="utf-8")
        d = docx.Document()
        d.add_heading("Relatório anual", 1)
        d.add_paragraph("Receita subiu 30 por cento.")
        d.save(r / "blog" / "relatorio.docx")
        (r / "robots.txt").write_text("User-agent: *\nDisallow: /privado/\n")
        handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=cls.raiz, **k)  # noqa: E731
        http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}/blog/"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        shutil.rmtree(cls.raiz, ignore_errors=True)

    def test_estuda_paginas_documentos_e_acha_videos(self):
        import estudar
        with tempfile.TemporaryDirectory() as saida, unittest.mock.patch.object(estudar.time, "sleep"):
            c = estudar.estudar(self.url, saida, paginas=2, profundidade=1, analisar_midia=False, navegador=False,
                                log=lambda m: None)
            idx = open(os.path.join(saida, "INDICE.md"), encoding="utf-8").read()
            doc = open(c["documentos"][0]["arquivo"], encoding="utf-8").read()
            pag1 = open(c["paginas"][0]["arquivo"], encoding="utf-8").read()
        self.assertEqual([p["titulo"] for p in c["paginas"]], ["Blog de IA", "Como avaliar agentes"],
                         "artigo antes do arquivo por ano; feed e site de fora não entram")
        self.assertIn("Receita subiu 30", doc)
        self.assertEqual(len(c["midias"]), 1, "o mesmo vídeo (embed e youtu.be?t=) conta uma vez")
        self.assertIn("Documentos e relatórios", idx)
        self.assertNotIn("menu", pag1)

    def test_links_viram_endereco_de_leitura(self):
        import estudar
        self.assertEqual(estudar.normalizar("https://youtu.be/abcdefghijk?t=9"),
                         estudar.normalizar("https://www.youtube.com/embed/abcdefghijk"))
        self.assertLess(estudar.prioridade("https://x.com/blog/um-artigo-com-titulo/"),
                        estudar.prioridade("https://x.com/blog/2002/"))
        self.assertFalse(estudar.mesmo_escopo("https://x.com/blog/feed/", "https://x.com/blog/", "/blog/"))
        self.assertTrue(estudar.mesmo_escopo("https://www.x.com/blog/a", "https://x.com/blog/", "/blog/"))


class TestSemDownload(unittest.TestCase):
    def test_link_que_nao_baixa_vira_dossie_por_legenda(self):
        import principal
        with tempfile.TemporaryDirectory() as pasta:
            def falso_sem_download(url, p, cookies=False):
                leg = os.path.join(p, "origem.pt.json3")
                json.dump({"events": [{"tStartMs": 0, "dDurationMs": 2000, "segs": [{"utf8": "bom dia"}]}]},
                          open(leg, "w"))
                return None, {"title": "Vídeo", "duration": 2}, [leg], None
            with unittest.mock.patch.object(principal, "baixar", side_effect=RuntimeError("HTTP Error 403")), \
                    unittest.mock.patch.object(principal, "sem_download", side_effect=falso_sem_download):
                d = principal.analisar(pasta, {"url": "https://www.youtube.com/watch?v=abcdefghijk", "ocr": False})
            md = open(os.path.join(pasta, "dossie.md"), encoding="utf-8").read()
        self.assertEqual(d["modo"], "sem_download")
        self.assertEqual(d["fala"][0]["texto"], "bom dia")
        self.assertIn("sem download", md)
        self.assertIn("403", md)


class TestAchadosNoPC(unittest.TestCase):
    """Erros achados no teste real no PC Windows (16/12)."""

    def test_carimbo_escapa_os_dois_pontos_do_caminho_windows(self):
        f = video.filtro_carimbo("C:\\Windows\\Fonts\\arial.ttf", 61.5)
        self.assertIn("fontfile='C\\:/Windows/Fonts/arial.ttf'", f)
        self.assertIn("01\\:01.5", f)

    @unittest.skipUnless(TEM_FFMPEG, "ffmpeg ausente")
    def test_carimbo_com_caminho_escapado_funciona_no_ffmpeg(self):
        fonte = video.fonte()
        if not fonte:
            self.skipTest("sem fonte")
        with tempfile.TemporaryDirectory() as d:
            v, q = os.path.join(d, "v.mp4"), os.path.join(d, "q.jpg")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=blue:s=320x240:d=1",
                            "-c:v", "libx264", v], check=True)
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-frames:v", "1", "-vf",
                                video.filtro_carimbo(fonte, 0.5), q], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_busca_usa_o_info_do_video_e_nao_o_da_lista(self):
        import principal
        with tempfile.TemporaryDirectory() as d:
            json.dump({"title": "ytsearch1:tema", "_type": "playlist"}, open(os.path.join(d, "origem.info.json"), "w"))
            json.dump({"title": "Vídeo certo", "duration": 114, "webpage_url": "https://youtu.be/x"},
                      open(os.path.join(d, "origem.v.info.json"), "w"))
            meta, _ = principal._meta_e_legendas(d)
        self.assertEqual(meta["title"], "Vídeo certo")

    def test_cabecalho_com_data_e_numeros_legiveis(self):
        import principal
        with tempfile.TemporaryDirectory() as d:
            md = principal.dossie_md({"id": "x", "fonte": {"title": "T", "upload_date": "20260525",
                                                           "view_count": 43421}}, d)
        self.assertIn("**Publicado:** 25/05/2026", md)
        self.assertIn("**Visualizações:** 43.421", md)

    def test_modelo_whisper_baixa_sozinho_e_retoma_apos_queda(self):
        # M6: o download do huggingface_hub (e o hf_xet) travou o 1º uso no PC sem erro nem progresso;
        # agora é HTTP simples com retomada (Range) para uma pasta comum, carregada direto pelo faster-whisper
        import io
        import transcrever
        conteudo = {"model.bin": bytes(range(256)) * 40, "config.json": b"{}"}
        pedidos = []

        class Resposta(io.BytesIO):
            def __init__(self, dados, status, cair=False):
                super().__init__(dados)
                self.status, self.cair = status, cair

            def read(self, n=-1):
                if self.cair and self.tell() >= 3000:
                    raise ConnectionResetError("queda no meio")
                return super().read(min(n, 1000) if n and n > 0 else n)

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def abrir(pedido, timeout=None):
            nome = pedido.full_url.rsplit("/", 1)[-1]
            faixa = pedido.get_header("Range")
            pedidos.append((nome, faixa))
            if nome not in conteudo:
                raise urllib.error.HTTPError(pedido.full_url, 404, "nao", {}, None)
            dados = conteudo[nome]
            if faixa:
                return Resposta(dados[int(faixa.split("=")[1].rstrip("-")):], 206)
            return Resposta(dados, 200, cair=(nome == "model.bin"))

        with tempfile.TemporaryDirectory() as d, unittest.mock.patch.object(transcrever, "PASTA_MODELOS", d), \
                unittest.mock.patch("time.sleep"):
            modelo, pasta = transcrever.baixar_modelo("small", abrir=abrir)
            self.assertEqual(open(os.path.join(pasta, "model.bin"), "rb").read(), conteudo["model.bin"])
            self.assertFalse(any(f.endswith(".parcial") for f in os.listdir(pasta)))
        self.assertIn(("model.bin", "bytes=3000-"), pedidos)  # retomou do byte em que caiu

    def test_som_com_ritmo_de_silaba_nao_e_ruido(self):
        # M7: fala comprimida com trilha (YouTube, anúncio) tem espectro quase plano numa janela de 1 s e virava
        # "ruido" (168 s num vídeo de pessoa falando). Ruído exige espectro MUITO plano e sem ritmo de sílaba.
        r = np.random.default_rng(1)
        t = np.arange(4 * audio.TAXA) / audio.TAXA
        silabado = (r.standard_normal(t.size) * 0.2 * (0.15 + np.clip(np.sin(2 * np.pi * 5 * t), 0, None)))
        self.assertNotIn("ruido", audio.eventos(silabado.astype(np.float32)))
        self.assertEqual(set(audio.eventos((r.standard_normal(t.size) * 0.2).astype(np.float32))), {"ruido"})

    def test_janelas_com_palavras_viram_fala(self):
        # M7: onde a transcrição tem palavras é fala, mesmo que o espectro engane
        rot = ["ruido", "fundo", "ruido", "silencio", "musica"]
        segs = [{"ini": 0.2, "fim": 2.6, "texto": "oi tudo bem",
                 "palavras": [{"p": "oi", "ini": 0.2, "fim": 0.9}, {"p": "tudo", "ini": 1.1, "fim": 1.6},
                              {"p": "bem", "ini": 2.4, "fim": 2.6}]}]
        self.assertEqual(audio.com_fala(rot, segs), ["fala", "fala", "ruido", "silencio", "musica"])

    def test_youtube_no_navegador_vai_pela_pagina_normal(self):
        # M8: o player embutido aberto direto deu "Erro 153" no teste ao vivo (17/12); vai a página + tela cheia
        import captura_pc
        self.assertTrue(captura_pc.e_youtube("https://www.youtube.com/watch?v=c_xODAnin_Y&t=60"))
        self.assertTrue(captura_pc.e_youtube("https://youtu.be/c_xODAnin_Y"))
        self.assertFalse(captura_pc.e_youtube("https://www.instagram.com/reel/abc/"))
        self.assertFalse(hasattr(captura_pc, "url_para_assistir"))

    @unittest.skipUnless(TEM_FFMPEG, "ffmpeg ausente")
    def test_gravacao_da_tela_nao_corta_o_som(self):
        # M8: tela parada não gera quadros; com -shortest o som de 25 s virou 15 s
        import captura_pc
        with tempfile.TemporaryDirectory() as d:
            tela, som, saida = (os.path.join(d, n) for n in ("tela.mp4", "som.wav", "saida.mp4"))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=blue:s=320x240:r=4:d=2",
                            "-c:v", "libx264", tela], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=440:d=6", "-ac", "2",
                            "-ar", "48000", som], check=True)
            captura_pc.juntar(tela, som, saida, 6)
            durs = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
                                   "-of", "csv=p=0", saida], capture_output=True, text=True).stdout.split()
        tempos = {t: float(v) for v, t in (x.split(",")[::-1] for x in durs)}
        self.assertGreater(tempos["video"], 5.5)
        self.assertGreater(tempos["audio"], 5.5)

    def test_fecha_so_o_navegador_do_perfil_dedicado(self):
        # M9: fechar só o processo inicial do Chrome deixou 21 processos do perfil vivos (travando o Playwright);
        # agora fecha os do perfil dedicado e nunca o navegador do dono
        import captura_pc
        perfil = r"C:\Users\dono\.controle-ir\navegador"
        procs = [{"pid": 1, "cmd": '"chrome.exe" --user-data-dir=C:\\Users\\dono/.controle-ir\\navegador --app=x'},
                 {"pid": 2, "cmd": r"chrome.exe --user-data-dir=C:\Users\dono\AppData\Local\Google\Chrome\User Data"},
                 {"pid": 3, "cmd": r"chrome.exe --type=renderer --user-data-dir=C:\Users\dono\.controle-ir\navegador"},
                 {"pid": 4, "cmd": None}]
        self.assertEqual(captura_pc.do_perfil(procs, perfil), [1, 3])

    def test_whisper_sem_fala_nao_devolve_a_dica(self):
        # M8: sem som, o Whisper "transcreveu" a própria dica ("Transcrição em português do Brasil")
        import transcrever
        segs = [{"texto": "Transcrição em português do Brasil"}, {"texto": "Bom dia, pessoal."}]
        self.assertEqual(transcrever.sem_eco_da_dica(segs), [{"texto": "Bom dia, pessoal."}])

    @unittest.skipUnless(TEM_FFMPEG, "ffmpeg ausente")
    def test_mosaico_sem_linhas_vazias(self):
        with tempfile.TemporaryDirectory() as d:
            qs = []
            for i in range(4):
                q = os.path.join(d, f"q{i}.jpg")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=320x180:d=1",
                                "-frames:v", "1", q], check=True)
                qs.append({"arquivo": q, "t": float(i)})
            folha = video.mosaicos(qs, d, largura_celula=96)[0]["arquivo"]
            alt = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=height", "-of", "csv=p=0",
                                  folha], capture_output=True, text=True).stdout.strip()
        self.assertEqual(int(alt), 2 * (96 * 9 // 16))  # 4 quadros = 2 linhas, não 3

    def test_legendas_sem_faixas_traduzidas(self):
        import principal
        self.assertNotIn("*", principal.SUB_LANGS)  # 'pt.*' puxava faixas traduzidas automáticas → HTTP 429


class TestLote(unittest.TestCase):
    """Vários vídeos de uma vez, em paralelo (pedido do dono, 17/12: pesquisas longas, muitos vídeos rápido)."""

    def test_busca_e_canal_viram_lista_de_videos(self):
        import lote
        chamadas = []

        def falso(cmd, **kw):
            chamadas.append(cmd)
            saida = {"entries": [{"ie_key": "Youtube", "url": "aaaaaaaaaaa"},
                                 {"webpage_url": "https://www.youtube.com/watch?v=bbbbbbbbbbb"}]}
            return unittest.mock.Mock(stdout=json.dumps(saida), returncode=0)

        with unittest.mock.patch.object(lote, "_ytdlp", return_value=["yt-dlp"]):
            itens = lote.expandir(["ytsearch:agentes de ia", "https://www.youtube.com/@canal",
                                   "https://www.youtube.com/watch?v=ccccccccccc", "# comentário", ""], maximo=10,
                                  rodar=falso)
        self.assertEqual(itens, ["https://www.youtube.com/watch?v=aaaaaaaaaaa",
                                 "https://www.youtube.com/watch?v=bbbbbbbbbbb",
                                 "https://www.youtube.com/watch?v=ccccccccccc"])
        self.assertIn("ytsearch10:agentes de ia", chamadas[0])  # busca sem número pega o máximo pedido

    @unittest.skipUnless(TEM_FFMPEG, "ffmpeg ausente")
    def test_lote_roda_em_paralelo_e_faz_indice(self):
        import lote
        with tempfile.TemporaryDirectory() as d:
            arqs = []
            for i in range(3):
                a = os.path.join(d, f"v{i}.mp4")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=10:d=3",
                                "-f", "lavfi", "-i", "sine=f=300:d=3", "-c:v", "libx264", "-c:a", "aac",
                                "-shortest", a], check=True)
                arqs.append(a)
            res, total = lote.rodar_lote(arqs, os.path.join(d, "lote"), 3, ["--sem-ocr", "--sem-transcricao"], log=lambda m: None)
            md = open(os.path.join(d, "lote", "lote.md"), encoding="utf-8").read()
        self.assertTrue(all(r["ok"] for r in res), res)
        self.assertEqual([r["n"] for r in res], [1, 2, 3])
        self.assertIn("3/3 prontos", md)

    def test_le_os_cortes_impressos_pelo_ffmpeg(self):
        texto = ("[Parsed_metadata_2 @ 0x1] frame:0 pts:0 pts_time:0\n[Parsed_metadata_2 @ 0x1] lavfi.scd.score=0.000\n"
                 "[Parsed_metadata_2 @ 0x1] lavfi.scd.time=0\n[Parsed_metadata_2 @ 0x1] frame:1 pts:9 pts_time:4.5\n"
                 "[Parsed_metadata_2 @ 0x1] lavfi.scd.score=37.5\n[Parsed_metadata_2 @ 0x1] lavfi.scd.time=4.5\n")
        self.assertEqual(video._ler_scdet(texto), [(0.0, 0.0), (4.5, 37.5)])

    @unittest.skipUnless(TEM_FFMPEG, "ffmpeg ausente")
    def test_video_longo_usa_so_quadros_chave(self):
        with tempfile.TemporaryDirectory() as d:
            v = os.path.join(d, "v.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=20",
                            "-c:v", "libx264", "-g", "50", v], check=True)
            curto = video.pontuar_cortes(v, duracao=20)
            longo = video.pontuar_cortes(v, duracao=600)  # finge ser longo: só os quadros-chave (a cada 2 s)
        self.assertGreater(len(curto), 70)  # 4 por segundo
        self.assertLess(len(longo), 15)

    @unittest.skipUnless(TEM_FFMPEG, "ffmpeg ausente")
    def test_video_longo_extrai_os_quadros_numa_passada(self):
        # no PC, 60 ffmpeg (um por quadro) levavam 50–80 s com o lote cheio; agora uma passada só nos quadros-chave
        with tempfile.TemporaryDirectory() as d:
            v = os.path.join(d, "v.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=20",
                            "-c:v", "libx264", "-g", "50", v], check=True)
            chaves = [t for t, _ in video.pontuar_cortes(v, duracao=600)]
            qs = video.extrair_quadros_chave(v, [(0.0, "inicio"), (4.3, "corte"), (9.9, "intervalo")], chaves, d,
                                             para_ocr=True)
            self.assertEqual([q["t"] for q in qs], [0.0, 4.0, 10.0])  # cada um no quadro-chave mais próximo
            self.assertTrue(all(os.path.exists(q["arquivo"]) and os.path.exists(q["arquivo"] + ".ocr.png")
                                for q in qs))



class TestSkillPortatil(unittest.TestCase):
    """A skill /assistir instalada na conta leva os scripts junto e não pode ficar para trás do código."""

    def test_zip_tem_skill_e_todos_os_scripts(self):
        import importlib.util
        import io
        import zipfile
        raiz = Path(__file__).resolve().parent.parent
        spec = importlib.util.spec_from_file_location("skill_assistir", raiz / "ferramentas" / "skill_assistir.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        nomes = zipfile.ZipFile(io.BytesIO(m.montar())).namelist()
        self.assertIn("assistir/SKILL.md", nomes)
        for f in ("principal.py", "lote.py", "estudar.py", "audio.py", "video.py", "transcrever.py"):
            self.assertIn(f"assistir/scripts/{f}", nomes)
        skill = (raiz / "ferramentas" / "skill-assistir" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: assistir\n"))
        descricao = next(l for l in skill.splitlines() if l.startswith("description: "))
        self.assertLessEqual(len(descricao) - len("description: "), 1024)
        self.assertEqual(m.main(["--verificar"]), 0, "rode bash ferramentas/empacotar.sh")
class TestLoteOpcoes(unittest.TestCase):
    """L1 (17/12, canal com 249 vídeos): `--max-quadros 16` fez o "16" virar o item 1 do lote, e a falha dele
    derrubou o lote inteiro ao gravar erro.txt numa pasta que não existia."""

    def test_valor_de_opcao_nao_vira_item_e_e_repassado(self):
        import lote
        with tempfile.TemporaryDirectory() as d:
            lista = os.path.join(d, "links.txt")
            with open(lista, "w", encoding="utf-8") as f:
                f.write("https://www.tiktok.com/@x/video/1\nhttps://www.tiktok.com/@x/video/2\n")
            visto = {}

            def falso(itens, pasta, paralelo, extra, log):
                visto.update(itens=itens, extra=extra)
                return [{"ok": True}], 0

            with unittest.mock.patch.object(lote, "rodar_lote", side_effect=falso):
                lote.main(["--lista", lista, "--max-quadros", "16", "--perfil", "fala", "--sem-ocr", "--max", "5",
                           "--saida", os.path.join(d, "l")])
        self.assertEqual(visto["itens"], ["https://www.tiktok.com/@x/video/1", "https://www.tiktok.com/@x/video/2"])
        self.assertIn("--sem-ocr", visto["extra"])
        self.assertEqual(visto["extra"][visto["extra"].index("--max-quadros") + 1], "16")
        self.assertEqual(visto["extra"][visto["extra"].index("--perfil") + 1], "fala")

    def test_item_que_falha_antes_de_criar_a_pasta_nao_derruba_o_lote(self):
        import lote
        with tempfile.TemporaryDirectory() as d:
            res, _ = lote.rodar_lote(["--opcao-que-nao-existe"], os.path.join(d, "l"), 1, [], log=lambda m: None)
            self.assertFalse(res[0]["ok"])
            self.assertTrue(os.path.exists(os.path.join(d, "l", "01", "erro.txt")))


class TestVagaGPU(unittest.TestCase):
    """L2 (17/12, 249 vídeos do TikTok sem legenda): 6 Whisper ao mesmo tempo numa placa de 8 GB ficaram parados,
    sem erro, por minutos. Agora cada processo pega uma vaga da GPU antes de carregar o modelo."""

    def test_whisper_na_gpu_espera_uma_vaga(self):
        import contextlib
        usadas = []

        @contextlib.contextmanager
        def vaga(*a, **k):
            usadas.append(1)
            yield 0

        with unittest.mock.patch.object(transcrever, "tem_cuda", return_value=True), \
                unittest.mock.patch.object(transcrever, "_dlls_cuda_windows"), \
                unittest.mock.patch.object(transcrever, "vaga_gpu", side_effect=vaga), \
                unittest.mock.patch.object(transcrever, "_faster_whisper", return_value={"ok": 1}) as fw:
            self.assertEqual(transcrever.faster_whisper("x.wav"), {"ok": 1})
        self.assertEqual(usadas, [1])
        self.assertTrue(fw.call_args[0][-1])  # cuda=True

    def test_vagas_entre_processos(self):
        codigo = ("import sys,time;sys.path.insert(0,sys.argv[1]);import transcrever as t\n"
                  "with t.vaga_gpu(vagas=1,pasta=sys.argv[2],espera=0.05):\n"
                  "  a=time.time();time.sleep(0.6);print(a,time.time())")
        with tempfile.TemporaryDirectory() as d:
            ps = [subprocess.Popen([sys.executable, "-c", codigo, str(MIDIA), d], stdout=subprocess.PIPE, text=True)
                  for _ in range(2)]
            faixas = sorted(tuple(map(float, p.communicate(timeout=30)[0].split())) for p in ps)
        self.assertGreaterEqual(faixas[1][0], faixas[0][1] - 0.01)  # o segundo só entrou quando o primeiro saiu


class TestVideoVertical(unittest.TestCase):
    """L3 (17/12, 249 vídeos do TikTok, HEVC 1080x1920): cada quadro saía de um ffmpeg próprio (2,3 s com o lote
    cheio) e o OCR ampliava 2x para 2160x3840 (4 s por quadro). Agora vídeo curto tira os quadros numa passada e o
    OCR amplia até o lado maior chegar a 2560 px."""

    @unittest.skipUnless(TEM_FFMPEG, "ffmpeg ausente")
    def test_quadros_numa_passada_e_ocr_proporcional(self):
        with tempfile.TemporaryDirectory() as d:
            v = os.path.join(d, "v.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=540x960:r=30:d=6",
                            "-c:v", "libx264", v], check=True)
            tempos = [(x * 0.37, "m") for x in range(12)]
            qs = video.extrair_quadros_juntos(v, tempos, d, para_ocr=True)
            self.assertEqual(len(qs), 12)
            self.assertTrue(all(os.path.exists(q["arquivo"] + ".ocr.png") for q in qs))
            alto = os.path.join(d, "alto.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=1080x1920:d=1",
                            "-c:v", "libx264", alto], check=True)
            self.assertTrue(video.extrair_quadro(alto, 0, os.path.join(d, "q.jpg"), para_ocr=True))
            tam = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                                  os.path.join(d, "q.jpg.ocr.png")], capture_output=True, text=True).stdout.strip()
        self.assertEqual(tam, "1440,2560")

    @unittest.skipUnless(TEM_FFMPEG, "ffmpeg ausente")
    def test_quadro_depois_do_fim_da_imagem_nao_derruba_a_passada(self):
        # no TikTok o áudio dura mais que a imagem: o quadro "fim" caía depois do último quadro e tudo voltava a
        # ser um ffmpeg por quadro (lento)
        with tempfile.TemporaryDirectory() as d:
            v = os.path.join(d, "v.mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x568:r=30:d=4",
                            "-f", "lavfi", "-i", "sine=f=300:d=6", "-c:v", "libx264", "-c:a", "aac", v], check=True)
            qs = video.extrair_quadros_juntos(v, [(0.0, "inicio"), (2.0, "intervalo"), (5.7, "fim")], d)
        self.assertIsNotNone(qs)
        self.assertEqual(len(qs), 3)
        self.assertLess(qs[-1]["t"], 4.0)
