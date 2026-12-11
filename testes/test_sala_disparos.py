"""Testes do controle-ir/capacidades/sala/disparos.py: estatística robusta, associação entre disparos e fusão
(o gabarito numérico do pedido em docs/sala-pedido-varredura.md §2), comparativo média simples, faixas de
frequência (faixa insuficiente), resposta compacta, movimento entre disparos e resolução de cada banda.

Os disparos com áudio vêm da sala simulada (testes/sala_simulada.py); os de fusão são listas de ecos montadas à mão.
"""
from __future__ import annotations

import importlib.util
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
CAP = AQUI.parent / "controle-ir" / "capacidades" / "sala"
sys.path.insert(0, str(AQUI))
import sala_simulada as SIM  # noqa: E402


def _mod(nome):
    spec = importlib.util.spec_from_file_location("cap_sala_" + nome + "_disparos", CAP / (nome + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E = _mod("eco")
D = _mod("disparos")
BLOCOS = [dict(E.BLOCOS_COMPLETO[0], dur=0.2, periodo=0.4, reps=2),
          dict(E.BLOCOS_COMPLETO[1], dur=0.25, periodo=0.45, reps=2)]
PAREDES = (2.9, 3.4, 3.2, 2.6)  # esquerda, direita, frente, trás (como no test_sala)
H = 2.06


def _eco(r, kappa=0.0, nivel=-20.0, confiavel=True):
    return {"r": r, "kappa": kappa, "nivel": nivel, "confiavel": confiavel}


def _tiro(paredes=PAREDES, objetos=(), semente=1, ruido=-75.0, lat=0.69, corte_hz=None, sincronizar=True):
    """Um disparo na sala simulada: (análise do eco.py, faixas do disparos.py)."""
    d, agenda, _ = SIM.simular(BLOCOS, E.montar_sinal, paredes=paredes, h=H, objetos=objetos, semente=semente,
                               ruido_dbfs=ruido, latencia_s=lat)
    if corte_hz:  # um aparelho que não toca nem ouve acima de corte_hz
        F = np.fft.rfft(d, axis=0)
        F[np.fft.rfftfreq(len(d), 1 / SIM.TAXA) > corte_hz] = 0
        d = np.fft.irfft(F, len(d), axis=0)
    r = E.analisar(d, agenda, SIM.TAXA, BLOCOS, 343.2)
    fx = D.analisar_faixas(d, agenda, SIM.TAXA, BLOCOS, 343.2,
                           deslocamento_s=r["deslocamento_s"] if sincronizar else None)
    return r, fx


class TestEstatistica(unittest.TestCase):
    """O gabarito do pedido: chegadas 11,60/11,64/11,68/11,72/23,20 ms com c = 343 m/s."""
    T = (11.60e-3, 11.64e-3, 11.68e-3, 11.72e-3, 23.20e-3)

    def test_gabarito_numerico(self):
        st = D.estatisticas([t * 1000 for t in self.T])
        self.assertAlmostEqual(st["mediana"], 11.68, places=6)
        self.assertAlmostEqual(st["mad"], 0.04, places=6)
        self.assertAlmostEqual(D.ida_volta_m(st["mediana"] / 1000, 343.0), 2.003, delta=0.0005)
        self.assertAlmostEqual(D.ida_volta_m(st["media"] / 1000, 343.0), 2.396, delta=0.0005)
        self.assertEqual([a["indice"] for a in st["atipicos"]], [4])
        motivo = st["atipicos"][0]["motivo"]
        self.assertIn("tardio", motivo)
        self.assertIn("eco duplo", motivo)

    def test_piso_do_mad_nao_marca_milimetros(self):
        st = D.estatisticas([2.000, 2.000, 2.000, 2.000, 2.003], piso_mad=D.PISO_MAD_M)
        self.assertEqual(st["atipicos"], [])
        self.assertEqual([a["indice"] for a in D.estatisticas([2.0] * 4 + [2.003])["atipicos"]], [4])

    def test_fusao_do_gabarito(self):
        """C (associação + mediana) tira o retorno tardio da trilha antes da mediana: 11,66 ms → 2,000 m, apoio 4/5
        (a mediana dos cinco valores, 11,68 ms → 2,003 m, é a do teste acima). O tardio fica numa trilha à parte,
        anotado como possível eco duplo; B (média simples) dá ~2,396 m."""
        disparos = [[_eco(D.ida_volta_m(t, 343.0))] for t in self.T]
        c = D.fundir(disparos)
        self.assertEqual(len(c["ecos"]), 1)
        self.assertAlmostEqual(c["ecos"][0]["r"], D.ida_volta_m(11.66e-3, 343.0), delta=0.0006)
        self.assertEqual((c["ecos"][0]["apoio"], c["ecos"][0]["n"]), (4, 5))
        fora = [t for t in c["trilhas"] if not t["nos_ecos"]]
        self.assertEqual(len(fora), 1)
        self.assertAlmostEqual(fora[0]["r"], D.ida_volta_m(23.2e-3, 343.0), delta=0.001)
        self.assertEqual(fora[0]["valores"][:4], [None] * 4)  # inspecionável: em qual disparo e com que valor
        self.assertAlmostEqual(fora[0]["possivel_eco_duplo_de"], c["ecos"][0]["r"], delta=0.0005)
        b = D.fundir(disparos, metodo="media")
        self.assertAlmostEqual(b["ecos"][0]["r"], 2.396, delta=0.001)


class TestAssociacao(unittest.TestCase):
    def test_segundo_pico_consistente_vira_segunda_hipotese(self):
        """Um 2º pico tardio presente nos cinco disparos junto com o primeiro: duas trilhas 5/5, nada descartado."""
        rng = np.random.default_rng(3)
        disparos = [[_eco(2.000 + rng.normal(0, 0.001)), _eco(2.060 + rng.normal(0, 0.001), nivel=-26.0)]
                    for _ in range(5)]
        f = D.fundir(disparos)
        self.assertEqual([e["apoio"] for e in f["ecos"]], [5, 5])
        self.assertAlmostEqual(f["ecos"][1]["r"] - f["ecos"][0]["r"], 0.06, delta=0.004)

    def test_picos_a_3_cm_nao_se_misturam(self):
        disparos = [[_eco(3.000 + 0.0005 * j), _eco(3.030 - 0.0005 * j)] for j in range(5)]
        f = D.fundir(disparos)
        self.assertEqual(len(f["ecos"]), 2)
        self.assertTrue(all(e["apoio"] == 5 and e["mad_m"] < 0.002 for e in f["ecos"]))

    def test_direcoes_confiaveis_opostas_nao_se_juntam(self):
        disparos = [[_eco(2.5, kappa=0.9)], [_eco(2.505, kappa=-0.9)], [_eco(2.5, kappa=0.9)]]
        trilhas = D.associar(disparos)
        self.assertEqual(len(trilhas), 2)
        # sem confiança na direção, a distância manda
        disparos[1][0]["confiavel"] = False
        self.assertEqual(len(D.associar(disparos)), 1)

    def test_deterministico_e_acumulado_igual_ao_lote(self):
        rng = np.random.default_rng(7)
        disparos = [[_eco(r + rng.normal(0, 0.002), nivel=-20 - 2 * i) for i, r in enumerate((2.06, 2.6, 3.2, 4.12))]
                    for _ in range(5)]
        um, dois = D.fundir(disparos[:4]), D.fundir([list(d) for d in disparos[:4]])
        self.assertEqual(um, dois)
        self.assertEqual(D.apoio_minimo(1), 1)
        self.assertEqual(D.apoio_minimo(4), 2)
        self.assertEqual(D.apoio_minimo(5), 3)

    def test_eco_de_um_disparo_so_fica_fora_mas_inspecionavel(self):
        disparos = [[_eco(2.0)], [_eco(2.0), _eco(1.2, nivel=-15.0)], [_eco(2.0)], [_eco(2.001)], [_eco(1.999)]]
        f = D.fundir(disparos)
        self.assertEqual([e["r"] for e in f["ecos"]], [2.0])
        fora = [t for t in f["trilhas"] if not t["nos_ecos"]]
        self.assertEqual(fora[0]["valores"], [None, 1.2, None, None, None])
        self.assertIn("1 de 5", fora[0]["motivo"])

    def test_ponderada_pende_para_o_eco_mais_forte(self):
        disparos = [[_eco(2.00, nivel=-10.0)], [_eco(2.01, nivel=-30.0)], [_eco(2.00, nivel=-10.0)]]
        self.assertLess(D.fundir(disparos, metodo="ponderada")["ecos"][0]["r"],
                        D.fundir(disparos, metodo="media")["ecos"][0]["r"])


class TestFaixas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r, cls.fx = _tiro()

    def test_paredes_e_teto_nos_picos_da_banda_larga(self):
        picos = [p["r"] for p in D.picos_faixa(self.fx, "au", n=12)]
        for alvo in (H, 2.6, 2.9, 3.2):
            self.assertLessEqual(min(abs(p - alvo) for p in picos), 0.03, (alvo, picos))

    def test_sistema_e_janelas(self):
        res = D.resumo_faixas(self.fx)
        self.assertEqual(res["sistema"]["au"]["faixa"], "útil")
        self.assertEqual(self.fx["insuficientes"], [])
        jan = res["faixas"]["au"]["janelas"]
        self.assertGreater(len(jan), 10)
        self.assertEqual(len(jan[0]), len(res["colunas_janelas"]))

    def test_resposta_compacta_ida_e_volta(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = D.salvar_resposta(self.fx, os.path.join(tmp, "r.npz"))
            self.assertLess(os.path.getsize(arq), 150_000)
            lido = D.ler_resposta(arq)
        for nome in self.fx["ordem"]:
            a, b = np.asarray(self.fx["faixas"][nome]["env"]), lido["faixas"][nome]["env"]
            self.assertLessEqual(float(np.max(np.abs(a - b))), 2e-3 * float(np.max(np.abs(a))) + 1e-12, nome)
        self.assertEqual([p["r"] for p in D.picos_faixa(lido, "au")], [p["r"] for p in D.picos_faixa(self.fx, "au")])

    def test_aparelho_sem_agudos_marca_faixa_insuficiente(self):
        """Sem resposta acima de 14 kHz (e sem o atraso do eco.py): a sincronia vem da banda mais larga e só as faixas
        mudas saem como insuficientes; a ausência de um retorno nelas não conta como "não visto"."""
        _, fx = _tiro(corte_hz=14000, sincronizar=False)
        self.assertIn("us", fx["insuficientes"])
        self.assertIn("au_14-20.5k", fx["insuficientes"])
        self.assertNotIn("au", fx["insuficientes"])
        por = D.retorno_por_faixa(fx, 2.6)
        self.assertEqual(por["us"]["estado"], "faixa insuficiente")
        self.assertEqual(por["au"]["estado"], "visto")


def _serie(cfgs):
    """Cinco disparos seguidos (3 s entre eles) com o que cada um muda na sala."""
    resps = [_tiro(semente=100 + i, lat=0.69 + 0.001 * (i % 3), **c)[1] for i, c in enumerate(cfgs)]
    return D.mudancas(resps, [3.0 * i for i in range(len(cfgs))])


def _pessoa(y):
    return [((0.0, y, 0.3), 0.15)]


class TestMovimento(unittest.TestCase):
    """Nunca conclui "sala vazia"; separa o celular que se mexeu e a interferência de banda larga do movimento."""

    def test_parado_nada_detectavel(self):
        m = _serie([{"objetos": _pessoa(-0.5)}] * 5)
        self.assertEqual(m["nivel"], "nada detectável")
        self.assertIn("não quer dizer sala vazia", m["conclusao"])

    def test_pessoa_andando(self):
        m = _serie([{"objetos": _pessoa(-0.5 - 0.15 * i)} for i in range(5)])
        self.assertEqual(m["nivel"], "movimento", m["conclusao"])
        self.assertGreaterEqual(len(m["movimentos"][0]["disparos"]), 3)
        self.assertLessEqual(m["faixa_m"][0], 0.7)
        self.assertGreaterEqual(m["faixa_m"][1], 0.9)

    def test_mudanca_so_no_ultimo(self):
        m = _serie([{"objetos": _pessoa(-0.5)}] * 4 + [{"objetos": _pessoa(-0.9)}])
        self.assertEqual(m["nivel"], "algo mudou", m["conclusao"])
        self.assertAlmostEqual(m["tempo_ate_detectar_s"], 12.0)

    def test_celular_mexeu(self):
        m = _serie([{}] * 3 + [{"paredes": (2.92, 3.38, 3.17, 2.63)}] * 2)
        self.assertEqual(m["nivel"], "o celular se mexeu", m["conclusao"])
        self.assertEqual(m["disparos_afetados"], [4, 5])

    def test_ruido_de_banda_larga(self):
        m = _serie([{}] * 2 + [{"ruido": -45.0}] + [{}] * 2)
        self.assertEqual(m["nivel"], "interferência de banda larga", m["conclusao"])
        self.assertEqual(m["disparos_afetados"], [3])


class TestResolucao(unittest.TestCase):
    def test_resolucao_por_banda(self):
        """A banda larga separa ~2 cm; a faixa de 14–20,5 kHz, ~5 cm; nenhuma passa do limite teórico c/2B."""
        res = D.resolucao(ganho_b=(1.0,))
        larga, alta = res["au (2–20,5 kHz)"], res["au 14–20,5 kHz"]
        self.assertLessEqual(larga["simulada_cm"], 2.5)
        self.assertLessEqual(alta["simulada_cm"], 6.0)
        for nome, v in res.items():
            self.assertGreaterEqual(v["simulada_cm"], v["teorica_cm"] - 0.1, nome)
        self.assertLess(larga["simulada_cm"], alta["simulada_cm"])

    def test_plano_da_pia(self):
        plano = D.planejar_pia(D.resolucao(ganho_b=(1.0, 0.5)))
        rec = plano["recomendacao"]
        self.assertIn(rec["posicao"], [p["posicao"] for p in plano["posicoes"]])
        self.assertIsNotNone(rec["banda"])
        self.assertIn(rec["banda"], plano["posicoes"][0]["bandas_que_separam"])
        self.assertIn("plano de teste", D.planejar_pia.__doc__)


if __name__ == "__main__":
    unittest.main()
