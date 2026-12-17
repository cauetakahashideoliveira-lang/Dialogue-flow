"""Testes dos scripts da skill abertura-cinematografica (.claude/skills/abertura-cinematografica/scripts/).

Só numpy é obrigatório (como no CI); o que depende de Pillow, OpenCV ou ffmpeg é pulado quando faltar.
Nenhum material pessoal: áudio de cliques, imagens e máscaras sintéticas.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / ".claude" / "skills" / "abertura-cinematografica" / "scripts"
sys.path.insert(0, str(SCRIPTS))


def _carregar(nome):
    spec = importlib.util.spec_from_file_location(f"abertura_{nome}", SCRIPTS / f"{nome}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ritmo = _carregar("ritmo")
cor = _carregar("cor")
polaroid = _carregar("polaroid")
camadas = _carregar("camadas")
camera = _carregar("camera")
letreiro = _carregar("letreiro")
folha = _carregar("folha")
comum = _carregar("comum")

TEM_PIL = comum.Image is not None
TEM_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def _cliques(arq, bpm, t0=0.3, dur=12.0, sr=22050):
    """WAV de cliques (o 1º de cada compasso mais forte) sobre ruído baixo."""
    rng = np.random.default_rng(0)
    y = rng.standard_normal(int(sr * dur)).astype(np.float32) * 0.01
    L = int(0.03 * sr)
    env = np.sin(2 * np.pi * 1000 * np.arange(L) / sr) * np.exp(-np.arange(L) / (0.008 * sr))
    for i, t in enumerate(np.arange(t0, dur - 0.05, 60.0 / bpm)):
        n = int(t * sr)
        y[n:n + L] += env * (1.0 if i % 4 == 0 else 0.5)
    with wave.open(arq, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    return [round(float(t), 3) for t in np.arange(t0, dur - 0.05, 60.0 / bpm)]


class TestRitmo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_acha_o_tempo_e_as_batidas_de_cliques(self):
        for bpm in (100, 136):
            arq = os.path.join(self.tmp, f"c{bpm}.wav")
            reais = _cliques(arq, bpm)
            d = ritmo.batidas_do_audio(arq)
            self.assertAlmostEqual(d["bpm"], bpm, delta=bpm * 0.03)
            # cada batida achada está a menos de 1 quadro (33 ms) de um clique real
            for b in d["batidas"]:
                self.assertLess(min(abs(b - r) for r in reais), 0.034, (bpm, b))
            self.assertGreaterEqual(len(d["batidas"]), len(reais) - 2)
            self.assertEqual(d["fortes"], d["batidas"][d["batidas"].index(d["fortes"][0])::4][: len(d["fortes"])])

    def test_le_wav_estereo_de_24_bits(self):
        arq = os.path.join(self.tmp, "s24.wav")
        sr = 8000
        x = (np.sin(np.arange(sr) / 10) * 0.5 * (1 << 23)).astype(np.int32)
        b = np.stack([x & 255, (x >> 8) & 255, (x >> 16) & 255], 1).astype(np.uint8)
        fr = np.concatenate([b, b], 1).tobytes()
        with wave.open(arq, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(3)
            w.setframerate(sr)
            w.writeframes(fr)
        y, s = ritmo.ler_wav(arq)
        self.assertEqual(s, sr)
        self.assertEqual(len(y), sr)
        self.assertAlmostEqual(float(np.abs(y).max()), 0.5, delta=0.01)

    def test_encaixe_respeita_minimo_batidas_e_tempo_forte(self):
        bats = [round(i * 0.44, 3) for i in range(30)]          # ~136 bpm
        fortes = bats[::4]
        cenas = [{"id": "abre", "alvo": 2.3, "min": 1.6, "max": 2.7}] + \
                [{"id": f"set-{i}", "alvo": 1.15} for i in range(6)] + \
                [{"id": "titulo", "forte": True, "min": 1.8, "max": 0}]
        r = ritmo.encaixar(bats, cenas, inicio=0.0, fim=12.76, fortes=fortes)
        cs = r["cortes"]
        self.assertEqual([c["id"] for c in cs], [c["id"] for c in cenas])
        self.assertEqual(cs[0]["inicio"], 0.0)
        self.assertEqual(cs[-1]["fim"], 12.76)
        meias = {round((bats[i] + bats[i + 1]) / 2, 3) for i in range(len(bats) - 1)}
        for a, b in zip(cs, cs[1:]):
            self.assertEqual(a["fim"], b["inicio"])
            self.assertTrue(a["fim"] in bats or a["fim"] in meias, a)
        for c, cena in zip(cs, cenas):
            self.assertGreaterEqual(c["duracao"] + 1e-6, cena.get("min", ritmo.MIN_LEGIVEL))
        self.assertIn(cs[-1]["inicio"], fortes)
        self.assertEqual(cs[-1]["entra_em"], "forte")

    def test_sem_contratempo_so_corta_na_batida(self):
        bats = [round(i * 0.5, 3) for i in range(20)]
        r = ritmo.encaixar(bats, [{"alvo": 1.3}] * 5, fim=bats[-1], contratempo=False)
        for c in r["cortes"][1:]:
            self.assertIn(c["inicio"], bats)

    def test_musica_curta_demais_da_erro_claro(self):
        with self.assertRaises(ValueError):
            ritmo.encaixar([0, 0.5, 1.0, 1.5, 2.0], [{"id": "a"}, {"id": "b"}, {"id": "c"}])

    def test_deslocar_para_o_tempo_do_filme(self):
        d = ritmo.deslocar({"batidas": [0.07, 0.51], "fortes": [0.07]}, 3.73)
        self.assertEqual(d["batidas"], [3.8, 4.24])
        self.assertEqual(d["fortes"], [3.8])

    def test_cli_encaixar_devolve_json(self):
        b = os.path.join(self.tmp, "b.json")
        c = os.path.join(self.tmp, "c.json")
        with open(b, "w") as f:
            json.dump({"batidas": [i * 0.5 for i in range(16)], "fortes": [0, 2.0, 4.0, 6.0]}, f)
        with open(c, "w") as f:
            json.dump([{"id": "x", "alvo": 1.5}, {"id": "y", "alvo": 1.5}, {"id": "z", "forte": True, "min": 1.5}], f)
        out = subprocess.run([sys.executable, str(SCRIPTS / "ritmo.py"), "encaixar", "--batidas", b, "--cenas", c],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        d = json.loads(out.stdout)
        self.assertEqual(d["cortes"][-1]["entra_em"], "forte")


class TestCor(unittest.TestCase):
    def test_cube_identidade_le_escreve_e_nao_muda_a_imagem(self):
        img = np.random.default_rng(1).random((24, 16, 3)).astype(np.float32)
        with tempfile.TemporaryDirectory() as d:
            arq = cor.escrever_cube(os.path.join(d, "id.cube"), cor.cube_identidade(9))
            lut = cor.ler_cube(arq)
        self.assertEqual(lut[0].shape, (9, 9, 9, 3))
        self.assertLess(float(np.abs(cor.aplicar_cube(img, lut) - img).max()), 1e-5)

    def test_cube_respeita_a_ordem_r_mais_rapido(self):
        tab = cor.cube_identidade(5)
        tab[..., 0] = 1 - tab[..., 0]          # inverte só o vermelho
        px = np.array([[[0.25, 0.5, 0.75]]], np.float32)
        out = cor.aplicar_cube(px, tab)
        np.testing.assert_allclose(out[0, 0], [0.75, 0.5, 0.75], atol=1e-5)

    def test_cube_invalido_da_erro(self):
        with tempfile.TemporaryDirectory() as d:
            arq = os.path.join(d, "ruim.cube")
            with open(arq, "w") as f:
                f.write("LUT_3D_SIZE 3\n0 0 0\n")
            with self.assertRaises(ValueError):
                cor.ler_cube(arq)

    def test_balanco_esquenta_parede_branca_e_sem_parametro_nao_mexe(self):
        cinza = np.full((4, 4, 3), 0.7, np.float32)
        self.assertIs(cor.balanco_set(cinza), cinza)
        q = cor.balanco_set(cinza, balanco=[1.12, 1.0, 0.80])
        self.assertGreater(q[0, 0, 0], q[0, 0, 1])
        self.assertGreater(q[0, 0, 1], q[0, 0, 2])
        self.assertLess(cor.balanco_set(cinza, pretos=0.05)[0, 0, 0], 0.7)

    def test_cadeia_completa_letreiro_branco_e_borda_escura(self):
        H, W = 96, 64
        img = np.full((H, W, 3), 0.45, np.float32)
        alfa = np.zeros((H, W), np.float32)
        alfa[40:56, 16:48] = 1
        out = cor.cadeia(img, cor.cube_identidade(9), quadro=0, look={"grao": 0.0, "tremulacao": 0.0,
                                                                       "vinheta": 0.0}, letreiro=alfa)
        self.assertEqual(out.shape, (H, W, 3))
        self.assertGreater(out[48, 32].mean(), 0.9)                 # letra branca depois da LUT
        self.assertLess(out[38, 32].mean(), out[10, 10].mean())      # anel escuro logo acima da letra

    def test_grao_muda_a_cada_quadro_e_preto_fica_preto(self):
        img = np.full((32, 32, 3), 0.5, np.float32)
        a, b = cor.grao(img, 1), cor.grao(img, 2)
        self.assertGreater(float(np.abs(a - b).mean()), 1e-3)
        preto = cor.grao(np.zeros((32, 32, 3), np.float32), 1)
        self.assertLess(float(np.abs(preto).mean()), float(np.abs(a - img).mean()))

    def test_gate_weave_e_subpixel_e_continuo(self):
        xs = [cor.gate_weave(t / 30)[0] for t in range(90)]
        self.assertLess(max(abs(x) for x in xs), 1.5)
        self.assertLess(max(abs(a - b) for a, b in zip(xs, xs[1:])), 0.5)


class TestPolaroid(unittest.TestCase):
    def test_textura_tem_moldura_de_papel_e_base_larga(self):
        img = np.full((300, 400, 3), 0.2, np.float32)
        tex = polaroid.textura(img, lado=200)
        k = 200 / polaroid.LADO
        self.assertEqual(tex.shape[2], 4)
        self.assertEqual(tex.shape[0], 200 + int(polaroid.TOPO * k) + int(polaroid.BASE * k))
        self.assertGreater(tex[-5, tex.shape[1] // 2, :3].mean(), 0.8)        # papel na base
        self.assertLess(tex[tex.shape[0] // 3, tex.shape[1] // 2, :3].mean(), 0.4)  # foto no meio

    def test_secundaria_fica_mais_escura_que_a_principal(self):
        img = np.full((120, 120, 3), 0.6, np.float32)
        p = polaroid.textura(img, lado=100)
        s = polaroid.textura(img, lado=100, escurecer=0.5, desfoque_px=1.6)
        self.assertLess(s[..., :3].mean(), p[..., :3].mean() * 0.8)

    def test_faisca_acende_e_pele_nao(self):
        img = np.full((100, 100, 3), [0.85, 0.65, 0.5], np.float32)
        img[48:52, 48:52] = 1.0
        out = polaroid.realce_faisca(img, 0.7)
        self.assertGreater(out[50, 56, 0], img[50, 56, 0] + 0.01)
        self.assertAlmostEqual(float(out[5, 5, 0]), float(img[5, 5, 0]), places=3)

    def test_plano_cascata_atras_maiores_e_aviso_de_rosto(self):
        r = polaroid.planejar({"id": "principal", "tela": [0.55, 0.62, 0.92, 0.88], "z": -4.0},
                              [{"id": "a", "tela": [0.04, 0.04, 0.24, 0.20]},
                               {"id": "b", "tela": [0.30, 0.25, 0.50, 0.42]}],
                              rostos=[[0.33, 0.28, 0.48, 0.40]], t0=2.0)
        pr, a, b = r["polaroids"]
        self.assertEqual(pr["escurecer"], 0.0)
        self.assertEqual(pr["desfoque"], 0.0)
        self.assertEqual(a["escurecer"], 0.5)
        self.assertAlmostEqual(a["z"], -4.7)
        self.assertGreater(a["tela"][2] - a["tela"][0], 0.20 * 1.25)
        self.assertAlmostEqual(b["entrada"]["t"] - a["entrada"]["t"], 0.12)
        self.assertEqual(a["entrada"]["yaw"], -b["entrada"]["yaw"])
        self.assertTrue(any(av.startswith("b tampa") for av in r["avisos"]))
        self.assertFalse(any(av.startswith("a ") for av in r["avisos"]))

    def test_entrada_assenta_no_fim(self):
        ent = polaroid.cascata(1, 1.0)[0]
        de, yaw, pitch, op = polaroid.pose_entrada(ent, 0.5)
        self.assertEqual(op, 0.0)
        de, yaw, pitch, op = polaroid.pose_entrada(ent, 1.0 + ent["dur"] + 0.1)
        self.assertEqual((yaw, pitch, op), (0.0, 0.0, 1.0))
        self.assertEqual(de, [0.0, 0.0, 0.0])


class TestCamadas(unittest.TestCase):
    def test_placa_mediana_tira_a_pessoa_que_se_move(self):
        quadros, mascaras = [], []
        for i in range(6):
            q = np.full((30, 40, 3), 0.3, np.float32)
            m = np.zeros((30, 40), np.float32)
            q[10:20, 4 + i * 5:10 + i * 5] = 1.0
            m[10:20, 4 + i * 5:10 + i * 5] = 1.0
            quadros.append(q)
            mascaras.append(m)
        placa, buraco = camadas.placa_mediana(quadros, mascaras, folga=1)
        self.assertFalse(buraco.any())
        self.assertAlmostEqual(float(placa[15, 20, 0]), 0.3, places=5)

    def test_buraco_onde_a_pessoa_nunca_saiu_e_preenchido(self):
        q = np.full((30, 30, 3), 0.3, np.float32)
        q[10:20, 10:20] = 1.0
        m = np.zeros((30, 30), np.float32)
        m[10:20, 10:20] = 1
        placa, buraco = camadas.placa_mediana([q] * 3, [m] * 3, folga=1)
        self.assertTrue(buraco[15, 15])
        cheia = camadas.preencher_simples(placa, buraco)
        self.assertAlmostEqual(float(cheia[15, 15, 0]), 0.3, places=3)

    def test_mascara_suavizada_no_tempo_nao_pisca(self):
        ms = [np.ones((8, 8), np.float32) for _ in range(5)]
        ms[2] = np.zeros((8, 8), np.float32)          # um quadro com o recorte falhando
        out = camadas.suavizar_no_tempo(ms, sigma=0)
        self.assertGreater(float(out[2].mean()), 0.5)

    def test_fatias_primeira_inteira_e_perto_so_no_claro(self):
        d = np.tile(np.linspace(0, 1, 50, dtype=np.float32), (10, 1))
        fs = camadas.fatias(d)
        self.assertEqual(len(fs), 3)
        self.assertTrue(np.all(fs[0][0] == 1))
        self.assertLess(fs[2][0][0, 0], 0.01)
        self.assertGreater(fs[2][0][0, -1], 0.99)
        self.assertGreater(fs[0][1], fs[2][1])        # o fundo recua mais

    def test_rampa_de_borda_zera_na_beira(self):
        r = camadas.rampa_borda(40, 30)
        self.assertEqual(float(r[0, 15]), 0.0)
        self.assertEqual(float(r[20, 15]), 1.0)

    def test_mistura_da_ampliacao(self):
        a = np.zeros((2, 2, 3), np.float32)
        b = np.ones((2, 2, 3), np.float32)
        self.assertAlmostEqual(float(camadas.misturar_ampliacao(a, b, 0.55)[0, 0, 0]), 0.55)


class TestCamera(unittest.TestCase):
    def test_visita_atravessa_pelo_ombro_e_nao_para(self):
        ks = [{"t": 0.0, "pos": [0, 0, 1.0], "alvo": [0, 0, -5]}]
        ks += camera.visita([0, 0, 0], [0.8, 0.4, -9.4], 0.0, 1.3, lado=1)
        ks += camera.visita([0.8, 0.4, -9.4], [0, 0, -18], 1.3, 2.6, lado=-1)[1:]
        trav = ks[3]
        self.assertAlmostEqual(trav["t"], 1.3)
        self.assertGreater(abs(trav["pos"][0] - 0.0), 0.3)          # passa ao lado, não pelo rosto
        r = camera.verificar(ks)
        self.assertEqual(r["parada"], [])

    def test_verificar_acha_camera_parada(self):
        fixo = {"pos": [0, 0, 0], "alvo": [0, 0, -5]}
        ks = [dict(fixo, t=0.0), dict(fixo, t=0.5), dict(fixo, t=1.0), dict(fixo, t=1.5),
              {"t": 2.0, "pos": [0, 0, -1], "alvo": [0, 0, -6]}]
        r = camera.verificar(ks)
        self.assertTrue(r["parada"])
        self.assertLessEqual(r["parada"][0][0], 0.1)
        self.assertEqual(camera.verificar(ks, segura=[[0, 1.6]])["parada"], [])


class TestLetreiro(unittest.TestCase):
    def test_encaixe_com_entrelinha_negativa(self):
        # linha 1: barra baixa e larga; linha 2 com uma "ascendente" só à direita
        l1 = np.zeros((40, 100), bool)
        l1[20:40, 0:60] = True
        l2 = np.zeros((60, 100), bool)
        l2[20:60, :] = True
        l2[0:20, 80:90] = True               # ascendente
        pos = letreiro.encaixar([(l1, 40), (l2, 60)], folga_px=2, recuos=[0, 0])
        x, base = pos[1]
        self.assertEqual(x, 0)
        # topo da máscara da linha 2 em relação ao topo da linha 1 (bases: 40 na linha 1, 60 na linha 2)
        topo_l2 = (base - 60) - (0 - 40)
        # a ascendente entra no vão (sobe acima do pé da linha 1), mas o corpo fica abaixo com a folga
        self.assertLess(topo_l2, 40)
        self.assertGreaterEqual(topo_l2 + 20, 40)
        self.assertLessEqual(topo_l2 + 20, 40 + 2 + 2)
        self.assertFalse(letreiro.colide(l1, l2, 0, topo_l2))

    def test_recuo_automatico_procura_o_encaixe_mais_apertado(self):
        l1 = np.zeros((20, 80), bool)
        l1[:, 0:30] = True                    # linha 1 curta à esquerda
        l2 = np.zeros((20, 30), bool)
        l2[:, :] = True
        pos = letreiro.encaixar([(l1, 20), (l2, 20)], folga_px=1, recuos=[0, None], recuo_max=60)
        self.assertGreater(pos[1][0], 30)      # foi para o vão à direita
        self.assertLess(pos[1][1], 20)          # e subiu ao lado da linha 1

    def test_largura_no_quadro(self):
        m = np.zeros((10, 500), bool)
        self.assertAlmostEqual(letreiro.largura_no_quadro(m, 1000, 0.75), 1.5)

    @unittest.skipUnless(TEM_PIL and os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
                         "precisa do Pillow e de uma fonte do sistema")
    def test_diagramar_com_fonte_real(self):
        m, info = letreiro.diagramar(["linha um", "dois", "palavra"], "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
        self.assertEqual(len(info), 3)
        self.assertGreater(info[2]["base"], info[1]["base"])
        self.assertTrue(m.any())


class TestFolha(unittest.TestCase):
    def test_tempos_no_meio_de_cada_passo(self):
        self.assertEqual(folha.tempos(1.0, 0.25), [0.125, 0.375, 0.625, 0.875])
        with self.assertRaises(ValueError):
            folha.tempos(1.0, 0)

    def test_montar_grade_completa_a_ultima_linha(self):
        qs = [np.full((10, 20, 3), i * 20, np.uint8) for i in range(7)]
        f = folha.montar(qs, colunas=3, margem=2)
        self.assertEqual(f.shape, (3 * 10 + 4 * 2, 3 * 20 + 4 * 2, 3))
        self.assertEqual(int(f[2 + 5, 2 + 21 + 5, 0]), 20)

    @unittest.skipUnless(TEM_FFMPEG and TEM_PIL, "precisa do ffmpeg e do Pillow")
    def test_contato_de_um_video_sintetico(self):
        with tempfile.TemporaryDirectory() as d:
            v = os.path.join(d, "teste.mp4")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=160x284:rate=30",
                            "-t", "2", "-pix_fmt", "yuv420p", v], check=True)
            r = folha.contato(v, os.path.join(d, "folhas"), passo=0.25, por_folha=4, colunas=2, largura=80)
            self.assertEqual(r["quadros"], 8)
            self.assertEqual(len(r["folhas"]), 2)
            self.assertTrue(all(os.path.exists(x) for x in r["folhas"]))


if __name__ == "__main__":
    unittest.main()
