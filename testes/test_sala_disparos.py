"""Disparos do sonar da sala (capacidade `sala`, disparos.py): o que se repete e o que muda entre os disparos.

Confere:
- o gabarito numérico do dono (c = 343 m/s; chegadas 11,60 / 11,64 / 11,68 / 11,72 / 23,20 ms → mediana 11,68 ms,
  MAD 0,04 ms, ≈ 2,003 m; média simples ≈ 2,396 m), com o retorno tardio marcado e inspecionável;
- o segundo pico consistente nos 5 disparos, que fica como segunda reflexão;
- dois refletores a 3 cm, que dão duas trilhas;
- a associação que não usa a amplitude (o kappa só veta);
- o estado k reproduzível;
- "faixa insuficiente" num aparelho que não toca acima de ~14 kHz;
- os níveis de mudança por cenário (sala parada, voluntário parado e andando, celular que escorregou, porta,
  ventilador, água correndo, barulho), sem alarme falso na sala parada;
- o ensaio de resolução e a resposta guardada (.npz).

Tudo simulado (testes/sala_simulada.py): uma simulação aprovada valida o algoritmo naquele cenário; a capacidade do
telefone requer medição física.

Rodar na raiz: python3 -m unittest testes.test_sala_disparos
"""
from __future__ import annotations

import importlib.util
import json
import os
import random
import statistics
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
CAPS = AQUI.parent / "controle-ir" / "capacidades"
sys.path.insert(0, str(AQUI))
import sala_simulada as SIM  # noqa: E402


def _carregar():
    spec = importlib.util.spec_from_file_location("cap_sala_disparos_teste", CAPS / "sala" / "disparos.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


D = _carregar()
E = D._eco()
C = 343.0
T_MS = (11.60, 11.64, 11.68, 11.72, 23.20)  # o gabarito do dono


def r_de(t_ms, c=C):
    return t_ms / 1000.0 * c / 2.0


def eco(r, kappa=0.9, nivel=-20.0, confiavel=True):
    return {"r": r, "kappa": kappa, "nivel": nivel, "confiavel": confiavel}


# =========================================================================== gabarito e fusão (no nível dos ecos)
class TestGabarito(unittest.TestCase):
    """O exemplo numérico do pedido: a mediana fica em 2,003 m; a média simples é puxada para 2,396 m."""

    def test_estatisticas_do_gabarito(self):
        st = D.estatisticas(T_MS)
        self.assertAlmostEqual(st["mediana"], 11.68, places=9)
        self.assertAlmostEqual(st["mad"], 0.04, places=9)
        self.assertAlmostEqual(st["media"], 13.968, places=9)
        self.assertAlmostEqual(r_de(st["mediana"]), 2.003, delta=0.0005)
        self.assertAlmostEqual(r_de(st["media"]), 2.396, delta=0.0005)
        self.assertEqual([a["i"] for a in st["atipicos"]], [4])
        motivo = st["atipicos"][0]["motivo"]
        self.assertTrue(motivo.startswith("tardio"), motivo)
        self.assertIn("2× a mediana", motivo)  # ≈ 2×: pode ser o eco de 2ª ordem
        self.assertEqual(st["sem_atipicos"]["n"], 4)
        em_m = D.estatisticas([r_de(t) for t in T_MS])
        self.assertAlmostEqual(em_m["mediana"], 2.00312, places=5)
        self.assertAlmostEqual(em_m["mad"], 0.00686, places=5)
        self.assertAlmostEqual(em_m["media"], 2.395512, places=5)

    def test_fundir_marca_o_tardio_e_deixa_inspecionar(self):
        f = D.fundir([[eco(r_de(t))] for t in T_MS])
        self.assertEqual(len(f["ecos"]), 1)
        e = f["ecos"][0]
        self.assertEqual((e["apoio"], e["n"], e["repetivel"]), (4, 5, False))
        self.assertAlmostEqual(e["r"], 2.0, delta=0.002)
        self.assertEqual(e["disparos"], [1, 2, 3, 4])
        dentro = next(t for t in f["trilhas"] if t["nos_ecos"])
        self.assertEqual(dentro["faltou_em"], [5])
        self.assertEqual(dentro["no_lugar"][0]["disparo"], 5)
        mesmo = dentro["se_fosse_o_mesmo"]  # se o 5º fosse o mesmo retorno: as duas contas do gabarito
        self.assertAlmostEqual(mesmo["r_mediana"], 2.0031, delta=0.0001)
        self.assertAlmostEqual(mesmo["r_media"], 2.3955, delta=0.0001)
        self.assertEqual([a["disparo"] for a in mesmo["atipicos"]], [5])
        self.assertIn("tardio", mesmo["atipicos"][0]["motivo"])
        solto = next(t for t in f["trilhas"] if not t["nos_ecos"])
        self.assertEqual((solto["apoio"], solto["disparos"]), (1, [5]))
        self.assertIn("tardio: 1,99×", solto["leitura"])
        self.assertIn("visto em 1 de 5", solto["motivo_fora"])
        # sem associação, a média simples do gabarito
        self.assertAlmostEqual(statistics.fmean(r_de(t) for t in T_MS), 2.3955, delta=0.0001)

    def test_segundo_pico_consistente_fica_como_segunda_reflexao(self):
        rng = random.Random(3)
        for tardio in (3.31, 2 * r_de(11.66)):  # uma segunda superfície, ou o eco duplo visto nos 5 disparos
            disp = [[eco(r_de(t) + rng.uniform(-0.001, 0.001)),
                     eco(tardio + rng.uniform(-0.001, 0.001), nivel=-32.0)] for t in T_MS[:4] + (11.66,)]
            f = D.fundir(disp)
            self.assertEqual(len(f["ecos"]), 2, f["trilhas"])
            self.assertEqual([x["apoio"] for x in f["ecos"]], [5, 5])
            self.assertTrue(all(x["repetivel"] for x in f["ecos"]))
            self.assertAlmostEqual(f["ecos"][1]["r"], tardio, delta=0.002)
            self.assertFalse(f["ecos"][1]["atipicos"])

    def test_dois_refletores_a_3_cm_sao_duas_trilhas(self):
        rng = random.Random(5)
        disp = [[eco(2.000 + rng.gauss(0, 0.001)), eco(2.030 + rng.gauss(0, 0.001))] for _ in range(5)]
        f = D.fundir(disp)
        self.assertEqual(len(f["ecos"]), 2)
        self.assertEqual([x["apoio"] for x in f["ecos"]], [5, 5])
        self.assertAlmostEqual(f["ecos"][1]["r"] - f["ecos"][0]["r"], 0.03, delta=0.004)

    def test_amplitude_nunca_associa(self):
        base = [eco(2.0 + 0.001 * i, nivel=nv) for i, nv in enumerate((-10.0, -45.0, -20.0, -60.0, -15.0))]
        f = D.fundir([[e] for e in base])
        self.assertEqual(len(f["ecos"]), 1)
        self.assertEqual(f["ecos"][0]["apoio"], 5)
        trocado = [dict(e, nivel=-30.0) for e in base]  # outras amplitudes: a mesma associação e a mesma mediana
        g = D.fundir([[e] for e in trocado])
        self.assertEqual(g["ecos"][0]["r"], f["ecos"][0]["r"])
        self.assertEqual(g["ecos"][0]["disparos"], f["ecos"][0]["disparos"])

    def test_kappa_so_veta(self):
        f = D.fundir([[eco(2.0, kappa=0.9)], [eco(2.001, kappa=-0.9)], [eco(2.0, kappa=0.9)]])
        self.assertEqual(len(f["trilhas"]), 2)  # mesma distância, direções opostas: refletores diferentes
        g = D.fundir([[eco(2.0, kappa=0.9)], [eco(2.001, kappa=-0.9, confiavel=False)], [eco(2.0, kappa=0.9)]])
        self.assertEqual(len(g["trilhas"]), 1)  # direção sem confiança não veta

    def test_metodos_e_pesos(self):
        rs = (2.000, 2.001, 2.002, 2.008, 2.009)
        niveis = (-40.0, -40.0, -40.0, -10.0, -10.0)  # os dois últimos muito mais fortes
        disp = [[eco(r, nivel=n)] for r, n in zip(rs, niveis)]
        med, media, pond = (D.fundir(disp, m)["ecos"][0]["r"] for m in D.METODOS)
        self.assertAlmostEqual(med, 2.002, places=4)
        self.assertAlmostEqual(media, statistics.fmean(rs), places=4)
        self.assertGreater(pond, 2.007)
        with self.assertRaises(ValueError):
            D.fundir(disp, "moda")

    def test_estado_k_reproduzivel(self):
        rng = random.Random(11)
        disp = [[eco(2.0 + rng.gauss(0, 0.002)), eco(3.3 + rng.gauss(0, 0.002), kappa=-0.8),
                 eco(rng.uniform(0.6, 6.0), nivel=-45.0, confiavel=False)] for _ in range(5)]
        a = json.dumps(D.fundir(disp[:4]), sort_keys=True)
        D.fundir(disp)  # o 5º disparo não muda o estado 4
        self.assertEqual(json.dumps(D.fundir(disp[:4]), sort_keys=True), a)
        embaralhado = [list(reversed(x)) for x in disp[:4]]  # a ordem dentro do disparo não importa
        self.assertEqual(json.dumps(D.fundir(embaralhado), sort_keys=True), a)


# =========================================================================== áudio simulado: blocos curtos
def _blocos():
    return [dict(E.BLOCOS_COMPLETO[0], dur=0.2, periodo=0.4, reps=2),
            dict(E.BLOCOS_COMPLETO[1], dur=0.25, periodo=0.45, reps=2)]


def _passa_baixa(x, fc, taxa=E.TAXA):
    X = np.fft.rfft(x, axis=0)
    X[np.fft.rfftfreq(len(x), 1.0 / taxa) > fc] = 0
    return np.fft.irfft(X, len(x), axis=0)


class Audio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocos = _blocos()
        cls.x, cls.agenda = E.montar_sinal(cls.blocos)
        cls.c = 343.2

    @classmethod
    def analisar(cls, gravacoes, **kw):
        return [D.analisar_faixas(g, cls.agenda, E.TAXA, cls.blocos, cls.c, **kw) for g in gravacoes]

    @classmethod
    def cena(cls, nome, semente=0, x=None, n=5):
        gravs, tempos = SIM.cena_disparos(cls.x if x is None else x, nome, n=n, semente=semente)
        return cls.analisar(gravs), tempos


class TestFaixas(Audio):
    """A resposta de cada disparo por faixa, canal e janela de atraso."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.fx, _ = cls.cena("sala_parada", n=1)
        cls.fx = cls.fx[0]

    def test_faixas_janelas_e_teto(self):
        fx = self.fx
        self.assertAlmostEqual(fx["deslocamento_s"], 0.69, delta=0.002)
        self.assertEqual(set(fx["faixas"]), {"us:16-20.5", "au:2-5", "au:5-9", "au:9-14", "au:14-20.5", "au:2-20.5"})
        self.assertFalse(fx["insuficientes"])
        for nome, f in fx["faixas"].items():
            self.assertEqual(f["faixa"], "útil", nome)
            self.assertEqual(set(f["janelas"]), {"a0m0", "a0m1", "a1m0", "a1m1"})
            for canal, js in f["janelas"].items():
                for j in js:  # o pico de cada janela fica dentro dela
                    self.assertTrue(j["de_m"] - 0.01 <= j["r_m"] <= j["ate_m"] + 0.01, (nome, canal, j))
        teto = next(j for j in fx["faixas"]["au:2-20.5"]["janelas"]["a0m0"] if j["de_m"] == 2.0)
        self.assertAlmostEqual(teto["r_m"], 2.06, delta=0.03)
        self.assertEqual(teto["q"], "boa")

    def test_resumo_vai_para_json(self):
        r = D.resumo_faixas(self.fx)
        texto = json.dumps(r, ensure_ascii=False)  # sem float32 do numpy (quebrava o registro do disparo)
        self.assertIn("sistema", json.loads(texto))
        self.assertEqual(json.loads(texto)["insuficientes"], [])

    def test_salvar_e_ler_a_resposta(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = D.salvar_resposta(self.fx, os.path.join(tmp, "sub", "disparo-P1-d1.npz"))
            self.assertTrue(os.path.exists(caminho))
            self.assertFalse(os.path.exists(caminho + ".tmp.npz"))
            lido = D.ler_resposta(caminho)
        self.assertEqual(set(lido["env"]), set(self.fx["faixas"]))
        for nome, f in self.fx["faixas"].items():
            a, b = np.asarray(f["env_db"], float), lido["env"][nome].astype(float)
            ok = a > -120
            self.assertLess(float(np.max(np.abs(a[ok] - b[ok]))), 0.06, nome)  # float16: ~0,03 dB
        for nome, h in self.fx["integral"].items():
            self.assertTrue(np.array_equal(lido["integral"][nome], h))
        self.assertEqual(lido["meta"]["deslocamento_s"], self.fx["deslocamento_s"])

    def test_faixa_insuficiente_num_aparelho_que_nao_toca_agudo(self):
        surdo = _passa_baixa(self.x, 14000.0)  # o alto-falante não toca acima de ~14 kHz
        fxs, tempos = self.cena("sala_parada", x=surdo, n=3)
        fx = fxs[0]
        self.assertEqual(set(fx["insuficientes"]), {"au:14-20.5", "us:16-20.5"})
        for nome in ("au:2-5", "au:5-9", "au:9-14", "au:2-20.5"):
            self.assertEqual(fx["sistema"][nome]["faixa"], "útil", nome)
        for nome in fx["insuficientes"]:
            self.assertEqual(fx["sistema"][nome]["faixa"], "insuficiente")
            qs = {j["q"] for js in fx["faixas"][nome]["janelas"].values() for j in js}
            self.assertEqual(qs, {"faixa insuficiente"})
        m = D.mudancas(fxs, tempos)
        self.assertNotIn("us:16-20.5", m["faixas"])  # faixa insuficiente fica fora da comparação
        self.assertNotIn("au:14-20.5", m["faixas"])
        self.assertEqual(m["nivel"], "nada detectável")


class TestMudancas(Audio):
    """O que mudou entre os disparos, por cenário. Nunca "sala vazia"."""

    _feitas = {}

    def nivel(self, nome, semente=0):
        if (nome, semente) not in self._feitas:  # cada cena é simulada uma vez só
            self._feitas[(nome, semente)] = self.cena(nome, semente)
        fxs, tempos = self._feitas[(nome, semente)]
        m = D.mudancas(fxs, tempos)
        sem_nota = m["conclusao"].replace("não quer dizer sala vazia", "")
        self.assertNotIn("vazia", sem_nota, m["conclusao"])
        self.assertIn("não quer dizer sala vazia", m["nota"])
        return m

    def test_sala_parada_sem_alarme_falso(self):
        for semente in (0, 1, 2):
            m = self.nivel("sala_parada", semente)
            self.assertEqual(m["nivel"], "nada detectável", (semente, m["conclusao"], m["achados"]))
            self.assertFalse(m["achados"])
            self.assertIn("não quer dizer sala vazia", m["conclusao"])

    def test_voluntario_parado_some_na_parte_estavel(self):
        m = self.nivel("voluntario_parado")
        self.assertEqual(m["nivel"], "nada detectável", m["conclusao"])

    def test_voluntario_andando(self):
        m = self.nivel("voluntario_andando")
        self.assertTrue(m["nivel"].startswith("movimento perto de "), m["conclusao"])
        x = float(m["nivel"].split("perto de ")[1].split(" m")[0].replace(",", "."))
        self.assertTrue(1.1 <= x <= 2.4, x)
        self.assertIn("o sonar não diz o quê", m["conclusao"])

    def test_celular_que_escorregou(self):
        m = self.nivel("celular_mexeu")
        self.assertEqual(m["nivel"], "o celular se mexeu", m["conclusao"])
        self.assertEqual(m["celular_mexeu_em"], [4, 5])

    def test_porta_que_abriu_e_ficou(self):
        m = self.nivel("porta_aberta")
        self.assertEqual(m["nivel"], "algo mudou", m["conclusao"])
        a = m["achados"][0]
        self.assertEqual(a["tipo"], "degrau")
        self.assertAlmostEqual(a["r_m"], 1.71, delta=0.1)
        self.assertIn("ficou assim", m["conclusao"])
        # a porta abriu do 3º disparo em diante: a mediana dos 5 já tem a porta, e quem difere são o 1º e o 2º.
        # O dono precisa ler QUANDO mudou, não a lista dos disparos que diferem da parte estável.
        self.assertEqual(a["mudou_entre"], [2, 3])
        self.assertIn("entre o disparo 2 e o 3", m["conclusao"])

    def test_ventilador(self):
        m = self.nivel("ventilador")
        self.assertEqual(m["nivel"], "movimento perto de 1,1 m", m["conclusao"])

    def test_agua_correndo_e_barulho(self):
        parada = self.nivel("sala_parada")
        agua = self.nivel("agua_correndo")
        self.assertEqual(agua["nivel"], "nada detectável", agua["conclusao"])
        self.assertGreater(agua["sensibilidade"]["ruido_db_rel_direto"],
                           parada["sensibilidade"]["ruido_db_rel_direto"] + 10)  # pior: só mudanças fortes
        barulho = self.nivel("barulho")
        self.assertEqual(barulho["nivel"], "interferência de banda larga", barulho["conclusao"])
        self.assertIn("disparo 3", barulho["conclusao"])

    def test_um_disparo_so_nao_compara(self):
        fxs, _ = self.cena("sala_parada", n=1)
        self.assertIn("só um disparo", D.mudancas(fxs, [0.0])["conclusao"])

    def test_aceita_a_resposta_guardada(self):
        fxs, tempos = self.cena("porta_aberta")
        with tempfile.TemporaryDirectory() as tmp:
            lidas = [D.ler_resposta(D.salvar_resposta(f, os.path.join(tmp, f"d{i}.npz"))) for i, f in enumerate(fxs)]
        self.assertEqual(D.mudancas(lidas, tempos)["nivel"], "algo mudou")


# =========================================================================== resolução (ensaio de bancada simulado)
class TestResolucao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = D.resolucao()

    def test_cada_banda_respeita_a_fisica(self):
        for nome, b in self.r["bandas"].items():
            self.assertGreaterEqual(b["ensaio_cm"], b["limite_c_2b_cm"], nome)  # nada separa abaixo de c/2B
            self.assertGreaterEqual(b["ensaio_cm"], 0.7 * b["teorica_cm"], nome)
            self.assertGreaterEqual(b["ensaio_detector_varredura_cm"], b["ensaio_cm"], nome)  # suavizar não ajuda

    def test_banda_larga_e_a_mais_fina(self):
        b = self.r["bandas"]
        self.assertLessEqual(b["au:2-20.5"]["ensaio_cm"], 3.0)
        self.assertEqual(min(b, key=lambda n: b[n]["ensaio_cm"]), "au:2-20.5")
        self.assertGreaterEqual(b["au:2-5"]["ensaio_cm"], 10.0)  # 3 kHz de banda: ~10 cm
        self.assertEqual(self.r["pia"]["melhor_banda"], "au:2-20.5")

    def test_leitura_da_pia(self):
        for par in self.r["pia"]["separacoes"]:
            self.assertTrue(set(par["pelo_detector_da_varredura"]) <= set(par["bandas_que_separam"]), par)
        self.assertIn("DISTÂNCIA", self.r["pia"]["leitura"])

    def test_reproduzivel(self):
        so_au = [E.BLOCOS_COMPLETO[1]]
        a = D.resolucao(so_au, separacoes_cm=(1.0, 2.0, 3.0, 5.0), fases=4, semente=7)
        b = D.resolucao(so_au, separacoes_cm=(1.0, 2.0, 3.0, 5.0), fases=4, semente=7)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))


if __name__ == "__main__":
    unittest.main()
