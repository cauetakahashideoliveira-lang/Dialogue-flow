"""Sonar da sala (capacidade `sala`): análise dos ecos e geometria numa sala simulada (testes/sala_simulada.py).

Sala de 6,3 × 5,8 m, teto a 2,06 m acima do celular (pé-direito 2,81 m com mesa de 0,75 m), dois objetos e uma
pessoa que respira a 1,75 m. Rodar na raiz: python3 -m unittest testes.test_sala
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
import tempfile
import time
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

AQUI = Path(__file__).resolve().parent
CAPS = AQUI.parent / "controle-ir" / "capacidades"
sys.path.insert(0, str(AQUI))
import sala_simulada as SIM  # noqa: E402


def _mod(arquivo):
    spec = importlib.util.spec_from_file_location(f"cap_sala_{arquivo[:-3]}_teste", CAPS / "sala" / arquivo)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E = _mod("eco.py")
G = _mod("geometria.py")

# blocos mais curtos que os do celular, para o teste rodar em segundos (mesmas bandas e janelas)
BLOCOS = [dict(E.BLOCOS_COMPLETO[0], dur=0.2, periodo=0.4, reps=2),
          dict(E.BLOCOS_COMPLETO[1], dur=0.25, periodo=0.45, reps=2),
          dict(E.BLOCOS_COMPLETO[2], n=100)]
PAREDES = (2.9, 3.4, 3.2, 2.6)  # esquerda (-x), direita (+x), frente (+y), trás (-y), a partir do celular
H = 2.06
OBJETOS = [((0.0, -0.5, 0.3), 0.15), ((1.2, 0.6, 0.5), 0.08)]
PESSOA = (0.4, -1.6, 0.6)  # a 1,75 m, atrás do celular quando ele aponta para +y


def _simular(yaw=0.0, latencia_s=0.69, pessoa=PESSOA):
    y, agenda, _ = SIM.simular(BLOCOS, E.montar_sinal, paredes=PAREDES, h=H, yaw=yaw, latencia_s=latencia_s,
                               objetos=OBJETOS, pessoa=pessoa)
    return y, agenda


class TestSinal(unittest.TestCase):
    def test_velocidade_do_som_pela_temperatura(self):
        self.assertAlmostEqual(E.velocidade_som(20), 343.2, delta=0.1)
        self.assertAlmostEqual(E.velocidade_som(30), 349.0, delta=0.2)
        self.assertAlmostEqual(E.velocidade_som(None), E.velocidade_som(20))

    def test_sinal_alterna_os_alto_falantes(self):
        x, agenda = E.montar_sinal(E.BLOCOS_COMPLETO)
        self.assertEqual(x.shape[1], 2)
        self.assertLessEqual(float(np.max(np.abs(x))), 1.0)
        self.assertTrue(20 < len(x) / E.TAXA < 30, len(x) / E.TAXA)
        var = [(ib, c) for ib, c, _ in agenda if E.BLOCOS_COMPLETO[ib]["tipo"] == "var"]
        self.assertEqual(sum(1 for _, c in var if c == 0), sum(1 for _, c in var if c == 1))
        self.assertTrue(all(c == 2 for ib, c, _ in agenda if E.BLOCOS_COMPLETO[ib]["tipo"] == "chirp"))
        xd, _ = E.montar_sinal(E.BLOCOS_DISCRETO)
        f = np.fft.rfftfreq(len(xd), 1 / E.TAXA)
        esp = np.abs(np.fft.rfft(xd[:, 0])) ** 2
        self.assertLess(esp[f < 14000].sum() / esp.sum(), 1e-3, "o modo discreto não pode tocar abaixo de 14 kHz")


class TestSalaSimulada(unittest.TestCase):
    """Uma análise por orientação, reaproveitada nos testes (cada uma leva ~1,5 s)."""

    @classmethod
    def setUpClass(cls):
        cls.r = {}
        for yaw in (0.0, 90.0):
            y, agenda = _simular(yaw)
            cls.r[yaw] = E.analisar(y, agenda, blocos=BLOCOS, c=343.2)

    def _eco(self, yaw, r, tol=0.01):
        ecos = [e for e in self.r[yaw]["ecos"] if abs(e["r"] - r) <= tol]
        self.assertTrue(ecos, f"sem eco em {r} m (yaw {yaw}): {[e['r'] for e in self.r[yaw]['ecos']]}")
        return ecos[0]

    def test_latencia_de_069_s_encontrada(self):
        # regressão S9: a busca ia só até 0,6 s e a latência real do POCO é 0,62–0,69 s
        self.assertAlmostEqual(self.r[0.0]["deslocamento_s"], 0.69, delta=0.002)

    def test_distancias_dos_ecos_ao_milimetro(self):
        # a soma dos 4 pares tira o viés de até ±8 cm da soma simples nos ecos da frente e de trás
        for r in (2.06, 2.6, 2.9, 3.2):
            self.assertLessEqual(abs(self._eco(0.0, r)["r"] - r), 0.006)

    def test_direcao_ao_longo_do_celular(self):
        self.assertLess(self._eco(0.0, 2.6)["kappa"], -0.8)    # parede de trás
        self.assertGreater(self._eco(0.0, 3.2)["kappa"], 0.8)  # parede da frente
        self.assertLess(abs(self._eco(0.0, 2.06)["kappa"]), 0.2)  # teto
        self.assertGreater(self._eco(90.0, 2.9)["kappa"], 0.8)  # girado 90°: a parede esquerda fica à frente

    def test_teto(self):
        for yaw in (0.0, 90.0):
            t = G.achar_teto(self.r[yaw]["ecos"])
            self.assertLessEqual(abs(t["r"] - H), 0.03)
            self.assertIn(t["confianca"], ("alta", "media"))
            self.assertTrue(any("eco duplo" in p for p in t["pistas"]))

    def test_paredes_de_confianca_alta_ou_media_estao_certas(self):
        verdade = set(PAREDES)
        for yaw in (0.0, 90.0):
            ecos = self.r[yaw]["ecos"]
            teto = G.achar_teto(ecos)
            lista = G.paredes(G.ajustar(ecos, teto), ecos)
            boas = [p for p in lista if p["confianca"] in ("alta", "media")]
            self.assertGreaterEqual(len(boas), 3, lista)
            for p in boas:
                self.assertLessEqual(min(abs(p["distancia_m"] - d) for d in verdade), 0.03, p)

    def test_medidas_girado(self):
        ecos = self.r[90.0]["ecos"]
        teto = G.achar_teto(ecos)
        sala = G.ajustar(ecos, teto)
        m = G.medidas(sala, G.paredes(sala, ecos))
        self.assertAlmostEqual(m["pe_direito_m"], H + 0.75, delta=0.03)
        eixos = sorted([m["eixo_AB_m"]["estimativa"], m["eixo_CD_m"]["estimativa"]])
        self.assertAlmostEqual(eixos[0], 5.8, delta=0.05)
        self.assertAlmostEqual(eixos[1], 6.3, delta=0.05)

    def test_duas_medicoes_resolvem_esquerda_e_direita(self):
        f = G.combinar(self.r[0.0]["ecos"], self.r[90.0]["ecos"], 90.0, H)
        paredes = {round(p["distancia_m"], 1): p["angulo_graus"] for p in f["paredes"] if p["distancia_m"]}
        self.assertEqual(set(paredes), {2.6, 2.9, 3.2, 3.4}, f["paredes"])
        # 0° = topo do celular na 1ª medição; anti-horário: esquerda (-x) em +90°, direita (+x) em -90°
        for d, ang in ((3.2, 0), (2.9, 90), (2.6, 180), (3.4, -90)):
            self.assertLessEqual(abs(((paredes[d] - ang + 180) % 360) - 180), 15, (d, paredes[d]))
        self.assertAlmostEqual(f["eixo_0_180_m"], 5.8, delta=0.04)
        self.assertAlmostEqual(f["eixo_90_270_m"], 6.3, delta=0.04)

    def test_pessoa_que_respira(self):
        mov = self.r[0.0]["mov"]
        alvo = math.dist((0, 0, 0), PESSOA)
        achou = [p for p in mov["picos"] if abs(p["r"] - alvo) <= 0.1]
        self.assertTrue(achou, mov["picos"])
        self.assertLess(achou[0]["kappa"], -0.5)  # atrás do celular
        gente = G.pessoas(mov)["movimento"]
        self.assertEqual(gente[0]["movimento"], "claro")
        self.assertAlmostEqual(gente[0]["distancia_m"], alvo, delta=0.1)

    def test_objetos_perto(self):
        ecos = self.r[0.0]["ecos"]
        teto = G.achar_teto(ecos)
        obj = G.objetos(ecos, G.ajustar(ecos, teto), teto)
        self.assertTrue(any(abs(o["distancia_m"] - 0.583) <= 0.02 and o["kappa"] < -0.6 for o in obj), obj)


class TestRegressoes(unittest.TestCase):
    def test_busca_do_atraso_passa_de_06_s(self):
        """S9 (10/12): com a busca até 0,6 s, a latência de 0,62–0,69 s do POCO ficava de fora e tudo desalinhava."""
        self.assertGreaterEqual(E.MAX_ATRASO_S, 1.2)
        y, agenda = _simular(0.0, latencia_s=0.69, pessoa=None)
        b = BLOCOS[0]
        hs = [E.deconv_analitico(y[:, m], E.modelo(b), b["banda"], b["janela"]) for m in range(2)]
        onsets = [s for (j, c, s) in agenda if j == 0]
        self.assertNotAlmostEqual(E.achar_deslocamento(hs, onsets, max_atraso_s=0.6) / E.TAXA, 0.69, delta=0.01)
        self.assertAlmostEqual(E.achar_deslocamento(hs, onsets) / E.TAXA, 0.69, delta=0.002)

    def test_um_eco_nao_vira_duas_paredes(self):
        """S10 (10/12): o ajuste casava o mesmo eco com duas paredes (as duas laterais na mesma distância) e a sala
        simétrica ganhava pontos em dobro. Cada eco medido vale para um eco previsto só."""
        ecos = [{"r": 2.06, "kappa": 0.0, "confiavel": True, "nivel": -20.0, "cima_db": 4.0},
                {"r": 4.12, "kappa": 0.05, "confiavel": False, "nivel": -24.0},
                {"r": 2.60, "kappa": -1.0, "confiavel": True, "nivel": -18.0},
                {"r": 3.20, "kappa": 1.0, "confiavel": True, "nivel": -21.0},
                {"r": 2.90, "kappa": 0.0, "confiavel": True, "nivel": -19.0},
                {"r": 3.56, "kappa": 0.0, "confiavel": True, "nivel": -24.0},
                {"r": 5.80, "kappa": 0.1, "confiavel": False, "nivel": -27.0}]
        base = {"A": (3.2, 1.0), "B": (2.6, -1.0), "C": (2.9, 0.0)}
        um, pares_um, _ = G.casar({"h": 2.06, "paredes": {**base, "D": None}}, ecos)
        dois, pares_dois, _ = G.casar({"h": 2.06, "paredes": {**base, "D": (2.9, 0.0)}}, ecos)
        indices = [i for _, i, _ in pares_dois]
        self.assertEqual(len(indices), len(set(indices)), pares_dois)
        self.assertLessEqual(dois, um + 1e-9, "a parede repetida não pode somar o mesmo eco de novo")
        sala = G.ajustar(ecos, G.achar_teto(ecos))
        laterais = [sala["paredes"][n] for n in ("C", "D") if sala["paredes"][n]]
        self.assertFalse(len(laterais) == 2 and abs(laterais[0][0] - laterais[1][0]) < 0.05, laterais)

    def test_busca_acha_a_caixa_fora_das_3_hipoteses_mais_fortes(self):
        """S12 (11/12): a busca só combinava as 3 hipóteses mais fortes de cada vaga e, no empate, a quina teto-parede
        vinha antes do eco direto do mesmo eco: a parede verdadeira ficava de fora (2,71 m no lugar de 3,40 m) e a
        caixa saía errada em metade das salas-caixa sintéticas. Cenas em que só a subida coordenada acha a sala."""
        import sala_cenas as SC
        for semente in (3008, 3010, 3016, 3018):
            ex = SC.exemplo(semente)
            sala = G.ajustar(ex["ecos"], G.achar_teto(ex["ecos"]))
            self.assertTrue(SC.certa(sala, ex["cena"]["verdade"]), (semente, sala and sala["paredes"]))

    def test_cobertura_junta_previsoes_mais_perto_que_a_resolucao(self):
        """S13 (11/12): duas previsões fortes a 5 cm uma da outra saem como um eco só no detector (os 4 pares se
        espalham ±8 cm); a cobertura cobrava as duas e punia a sala certa. O grupo conta como visto."""
        sala = {"h": 2.0, "paredes": {"A": (3.0, 1.0), "B": (2.5, -1.0), "C": (2.95, 0.0), "D": None}}
        ecos = [{"r": r, "kappa": 0.0 if k is None else k, "confiavel": k is not None, "nivel": -20.0}
                for nome, r, k, _ in G.prever(sala) if nome != "parede C"]  # a parede C some no eco da A
        _, pares, _ = G.casar(sala, ecos)
        _, cobertura, _, _, _ = G._quanto_explica(dict(sala, pares=pares), ecos, G._piso(ecos))
        self.assertEqual(cobertura, 1.0)

    def test_teto_com_direcao_incerta_ainda_e_teto(self):
        """S14 (11/12): o eco do teto com kappa ruidoso (direção sem confiança) ficava de fora, e o "duplo" era o eco
        mais perto de 2r mesmo vindo da frente."""
        ecos = [{"r": 2.10, "kappa": 0.55, "confiavel": False, "nivel": -19.0, "cima_db": 4.0},
                {"r": 2.60, "kappa": -0.95, "confiavel": True, "nivel": -18.0, "cima_db": -1.0},
                {"r": 3.20, "kappa": 0.97, "confiavel": True, "nivel": -21.0, "cima_db": 0.0},
                {"r": 4.17, "kappa": 0.90, "confiavel": True, "nivel": -22.0},   # mais perto de 2 × 2,10, de frente
                {"r": 4.22, "kappa": 0.05, "confiavel": False, "nivel": -26.0}]  # o duplo de verdade
        t = G.achar_teto(ecos)
        self.assertAlmostEqual(t["r"], 2.10, delta=0.005)
        self.assertEqual(ecos[t["i_duplo"]]["r"], 4.22)

    def test_teto_nao_perde_para_parede_lateral_com_duplo_por_acaso(self):
        """S15 (11/12): o eco duplo teto-mesa-teto valia +6 dB. Ele some em parte das salas e, com ~4 ecos por metro
        depois de 4 m, uma parede lateral (kappa perto de 0) acha um "duplo" por acaso em 2r: o teto certo perdia em
        44 de 150 salas com áudio simulado. Esta é uma delas (paredes 3,38/3,34/2,72/2,79 m, teto 1,95 m): o teto
        saía em 3,34 m, a parede direita."""
        ecos = [{"r": r, "kappa": k, "confiavel": c, "nivel": n, "cima_db": cima} for r, k, c, n, cima in (
            (1.952, 0.0, True, -18.0, 3.0), (2.791, -0.63, False, -18.7, -1.8), (3.031, -0.91, True, -26.4, -3.4),
            (3.343, 0.14, True, -16.7, 1.6), (3.900, -0.07, True, -19.2, -0.4), (4.355, -1.0, False, -22.1, -2.9),
            (4.754, 0.4, False, -18.7, 4.4), (5.160, 0.56, False, -24.6, 4.7), (5.435, 1.0, False, -24.2, -0.6),
            (5.582, -1.0, False, -25.8, 3.7), (5.905, -0.65, False, -26.5, 1.9), (6.090, 0.11, False, -24.9, 0.4),
            (6.508, -0.84, True, -25.3, -4.0), (6.710, -0.14, True, -24.9, 2.0), (6.984, -0.65, False, -26.6, -2.7))]
        t = G.achar_teto(ecos)
        self.assertAlmostEqual(t["r"], 1.952, delta=0.005)
        self.assertEqual(t["confianca"], "alta")

    def test_eco_sem_direcao_vale_o_mesmo_como_parede_ou_quina(self):
        """S16 (11/12): um eco de direção incerta valia 0,5 como parede e 0,8 como quina teto-parede; a caixa
        preferia a parede em √(r² − h²), perto demais (na sala simulada girada 90°, um eixo saía 5,6 m, não 6,3 m)."""
        h = 2.06
        ecos = [{"r": h, "kappa": 0.0, "confiavel": True, "nivel": -20.0, "cima_db": 4.0},
                {"r": 3.40, "kappa": -0.99, "confiavel": False, "nivel": -21.0}]
        direto = {"h": h, "paredes": {"A": (3.40, -1.0), "B": None, "C": None, "D": None}}
        quina = {"h": h, "paredes": {"A": (math.sqrt(3.40 ** 2 - h ** 2), -1.0), "B": None, "C": None, "D": None}}
        self.assertGreater(G.casar(direto, ecos)[0], G.casar(quina, ecos)[0])

    def test_pistas_em_portugues_com_virgula(self):
        """S18 (11/12): as pistas do teto e das paredes saíam com ponto decimal ("eco duplo em 4.12 m (2 × 2.06)",
        "kappa 0.97") e iam assim para a resposta e para o memorial da galeria. Números em texto usam vírgula."""
        import re
        ecos = [{"r": 2.06, "kappa": 0.0, "confiavel": True, "nivel": -20.0, "cima_db": 4.0},
                {"r": 4.12, "kappa": 0.05, "confiavel": False, "nivel": -24.0},
                {"r": 2.60, "kappa": -0.97, "confiavel": True, "nivel": -18.0},
                {"r": 3.20, "kappa": 0.98, "confiavel": True, "nivel": -21.0},
                {"r": 2.90, "kappa": 0.03, "confiavel": True, "nivel": -19.0}]
        teto = G.achar_teto(ecos)
        sala = G.ajustar(ecos, teto)
        textos = list(teto["pistas"]) + [x for p in G.paredes(sala, ecos) for x in p.get("pistas") or []]
        textos.append(G.medidas(sala, G.paredes(sala, ecos), 0.75, None)["nota_altura"])
        self.assertTrue(any("4,12 m (2 × 2,06)" in t for t in textos), textos)
        for t in textos:
            self.assertIsNone(re.search(r"\d\.\d", t), t)

    def test_veredito_ambiguo_com_a_segunda_acima_da_primeira(self):
        """S19 (11/12): a ordem das candidatas é a do ajuste (pontos), e a 2ª pode concordar mais que a 1ª. O veredito
        "ambíguo" dizia "concordam quase o mesmo (95% e 100%)", que não faz sentido para quem lê."""
        v = G.veredito([{"concordancia": 0.952, "explica": 0.95, "cobertura": 0.954}, {"concordancia": 1.0}])
        self.assertEqual(v["veredito"], "ambíguo")
        self.assertIn("até mais que a escolhida (100% contra 95%)", v["leitura"])
        self.assertNotIn("quase o mesmo", v["leitura"])
        v = G.veredito([{"concordancia": 0.95}, {"concordancia": 0.93}])
        self.assertIn("quase o mesmo (95% e 93%)", v["leitura"])


class TestGeometria(unittest.TestCase):
    def test_direcao_de_duas_medicoes(self):
        for alfa, el in ((30.0, 0.0), (-120.0, 20.0), (95.0, 10.0)):
            ce = math.cos(math.radians(el))
            ka = ce * math.cos(math.radians(alfa))
            kb = ce * math.cos(math.radians(alfa - 90))
            a, c = G.direcao(ka, kb, 90.0)
            self.assertAlmostEqual(a, alfa, delta=0.01)
            self.assertAlmostEqual(c, ce, delta=0.01)
        self.assertIsNone(G.direcao(0.5, 0.5, 10.0), "giro pequeno demais não decide nada")

    def test_teto_precisa_do_duplo_ou_do_alto_falante_de_cima(self):
        # parede lateral forte sem eco duplo não vira teto
        ecos = [{"r": 2.4, "kappa": 0.05, "confiavel": True, "nivel": -15.0, "cima_db": -3.0},
                {"r": 2.9, "kappa": 0.0, "confiavel": True, "nivel": -22.0, "cima_db": 6.0},
                {"r": 5.8, "kappa": 0.0, "confiavel": False, "nivel": -28.0, "cima_db": 0.0},
                {"r": 3.3, "kappa": -0.9, "confiavel": True, "nivel": -20.0, "cima_db": 0.0}]
        self.assertAlmostEqual(G.achar_teto(ecos)["r"], 2.9)


class TestCapacidade(unittest.TestCase):
    """principal.py com o gravador trocado pela sala simulada: fluxo completo, volume, áudio apagado, fusão."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        os.environ["CONTROLE_IR_DIR"] = cls.tmp.name
        try:
            cls.P = _mod("principal.py")
        finally:
            del os.environ["CONTROLE_IR_DIR"]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_manifesto(self):
        m = json.loads((CAPS / "sala" / "capacidade.json").read_text("utf-8"))
        self.assertEqual(m["nome"], "sala")
        self.assertEqual(m["executar"], "principal.py")
        self.assertLessEqual(m["tempo_limite"], 300)
        self.assertIn("acao", m["entrada"]["properties"])

    def test_giro_pelo_quaternio(self):
        g, i = self.P.quaternio_para_giro([0, 0, 0, 1])
        self.assertAlmostEqual(g, 0.0)
        self.assertAlmostEqual(i, 0.0)
        s = math.sin(math.radians(45))
        g, i = self.P.quaternio_para_giro([0, 0, s, math.cos(math.radians(45))])
        self.assertAlmostEqual(g, 90.0, delta=0.01)
        g, i = self.P.quaternio_para_giro([math.sin(math.radians(15)), 0, 0, math.cos(math.radians(15))])
        self.assertAlmostEqual(i, 30.0, delta=0.01)

    def test_temperatura_do_termometro_recente(self):
        hist = os.path.join(self.tmp.name, "temp.jsonl")
        agora = time.time()
        with open(hist, "w") as f:
            f.write(json.dumps({"t": agora - 600, "ar_estimado_c": 28.4, "confianca": "media", "quando": "x"}) + "\n")
            f.write(json.dumps({"t": agora - 60, "ar_estimado_c": 35.0, "confianca": "baixa", "quando": "y"}) + "\n")
        with mock.patch.object(self.P, "TEMPERATURA", hist):
            self.assertEqual(self.P.temperatura(None, agora=agora)[0], 28.4)  # a "baixa" (celular quente) não vale
            self.assertEqual(self.P.temperatura(None, agora=agora + 5 * 3600), (None, None))
            self.assertEqual(self.P.temperatura(22.0)[0], 22.0)

    def test_bluetooth_so_contagem(self):
        arq = os.path.join(self.tmp.name, "bt.json")
        with open(arq, "w") as f:
            json.dump({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), "total_vistos": 3, "aparelhos": [
                {"nome": "Galaxy de Fulano", "tipo": "celular", "distancia": "muito perto (até ~1 m)",
                 "endereco": "AA:BB:CC:DD:EE:FF"},
                {"nome": "Watch X", "tipo": "relógio ou pulseira", "distancia": "perto (~1–4 m)", "endereco": "11:22"},
                {"nome": "TV Sala", "tipo": "TV ou streaming", "distancia": "perto (~1–4 m)"}]}, f)
        with mock.patch.object(self.P, "BLUETOOTH", arq):
            r = self.P.resumo_bluetooth()
        texto = json.dumps(r, ensure_ascii=False)
        for proibido in ("Fulano", "Watch X", "AA:BB", "11:22", "endereco", "TV"):
            self.assertNotIn(proibido, texto)
        self.assertEqual(r["por_tipo"]["celular"], {"muito perto": 1})

    def _gravador(self, yaw):
        def gravar(x, tela, wav, **_):
            y, _ = _simular(yaw)
            with wave.open(wav, "wb") as w:
                w.setnchannels(2)
                w.setsampwidth(2)
                w.setframerate(E.TAXA)
                w.writeframes(np.clip(np.round(y * 32767), -32768, 32767).astype("<i2").tobytes())
            return {"fonte": 6, "canais": 2, "taxa": E.TAXA, "saturadas": [0, 0]}
        return gravar

    def test_medir_duas_vezes_girando(self):
        P = self.P
        chamadas = []

        def run(cmd, **kw):
            chamadas.append(cmd)
            return mock.Mock(stdout="", stderr="", returncode=0)

        oris = iter([{"giro_graus": 10.0, "inclinacao_graus": 2.0, "sensor": "bussola", "deitado": True}] * 2 +
                    [{"giro_graus": 100.0, "inclinacao_graus": 2.0, "sensor": "bussola", "deitado": True}] * 2)
        saidas = []
        for yaw in (0.0, 90.0):
            with mock.patch.object(P.E, "BLOCOS_COMPLETO", BLOCOS), \
                    mock.patch.object(P, "gravar", self._gravador(yaw)), \
                    mock.patch.object(P, "volume", return_value=(30, 34)), \
                    mock.patch.object(P, "orientacao", side_effect=lambda: next(oris)), \
                    mock.patch.object(P, "_tela", return_value=None), \
                    mock.patch.object(P.subprocess, "run", side_effect=run):
                saidas.append(P.medir({"temperatura": 20.0, "nulo": 6}))
            time.sleep(1.1)  # cada medição num arquivo
        a, b = saidas
        self.assertNotIn("erro", a, a)
        self.assertAlmostEqual(a["teto"]["r"], H, delta=0.03)
        self.assertAlmostEqual(a["medidas"]["pe_direito_m"], H + 0.75, delta=0.03)
        self.assertIn("dica", a)  # 1ª medição: sugere girar e medir de novo
        # volume: sobe para 60 % de 34 e volta para 30, nas duas medições
        vols = [c[-1] for c in chamadas if c[:2] == ["termux-volume", "music"]]
        self.assertEqual(vols, ["20", "30", "20", "30"])
        self.assertFalse(os.path.exists(os.path.join(P.TMP, "medicao.wav")), "o áudio tem que ser apagado")
        guardado = json.loads(Path(b["guardado"]).read_text("utf-8"))
        self.assertNotIn("audio", json.dumps(guardado))
        f = b["duas_medicoes"]
        self.assertEqual(f["giro_graus"], 90.0)
        self.assertEqual({round(p["distancia_m"], 1) for p in f["paredes"] if p["distancia_m"]}, {2.6, 2.9, 3.2, 3.4})
        # a fusão e a reverberação ficam no registro guardado (o 3D e o `ultima` usam): antes só iam na resposta
        self.assertEqual(guardado["duas_medicoes"]["giro_graus"], 90.0)
        self.assertIn("rt60_s", guardado)
        self.assertNotIn("duas_medicoes", json.loads(Path(a["guardado"]).read_text("utf-8")))
        # o modelo 3D sai junto, já com as paredes da fusão (sem a dúvida esquerda/direita)
        self.assertTrue(os.path.exists(b["modelo3d"]["pagina"]), b["modelo3d"])
        self.assertFalse(b["modelo3d"]["espelho_possivel"])
        self.assertTrue(a["modelo3d"]["espelho_possivel"])

    def test_volume_volta_mesmo_se_o_gravador_falhar(self):
        P = self.P
        chamadas = []

        def run(cmd, **kw):
            chamadas.append(cmd)
            return mock.Mock(stdout="", stderr="", returncode=0)

        with mock.patch.object(P, "gravar", side_effect=RuntimeError("Shizuku parado")), \
                mock.patch.object(P, "volume", return_value=(7, 15)), \
                mock.patch.object(P, "orientacao", return_value={}), \
                mock.patch.object(P, "_tela", return_value=None), \
                mock.patch.object(P.subprocess, "run", side_effect=run):
            with self.assertRaises(RuntimeError):
                P.medir({"temperatura": 20.0})
        self.assertEqual([c[-1] for c in chamadas if c[:2] == ["termux-volume", "music"]], ["9", "7"])


if __name__ == "__main__":
    unittest.main()
