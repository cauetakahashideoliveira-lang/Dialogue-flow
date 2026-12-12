"""Sonar da sala com várias posições do celular (capacidades/sala/poses.py): teto, paredes e objetos no referencial da
P1, a ambiguidade de espelho de uma pose só e a próxima posição que a separa.

As cenas vêm de testes/sala_cenas.py, no nível de ecos e independente do preditor de poses.py, sempre com semente fixa.
O caso real (CASO_SESSAO) saiu da sala simulada de áudio de test_sala_varredura, fundido pelo disparos.fundir: são os
blocos que a varredura passa a poses.combinar.
"""
from __future__ import annotations

import importlib.util
import json
import random
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CAPS = AQUI.parent / "controle-ir" / "capacidades"
sys.path.insert(0, str(AQUI))
import sala_cenas as C  # noqa: E402


def _carregar():
    spec = importlib.util.spec_from_file_location("cap_sala_poses_teste", CAPS / "sala" / "poses.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


P = _carregar()

# P1, dois deslocamentos laterais e um giro de 90° (como no plano da varredura)
POSES = [{"id": "P1", "x": 0.0, "y": 0.0, "giro_graus": 0.0}, {"id": "P2", "x": 0.5, "y": 0.0, "giro_graus": 0.0},
         {"id": "P3", "x": -0.5, "y": 0.25, "giro_graus": 0.0}, {"id": "P4", "x": 0.25, "y": 0.0, "giro_graus": 90.0}]
SALA = {"esquerda": 2.9, "direita": 3.4, "frente": 3.2, "fundo": 2.6}  # teto 2,06 m acima da mesa
LADO = {"frente": "frente", "esquerda": "esquerda", "trás": "fundo", "direita": "direita"}


def _ang(a):
    return (a + 180.0) % 360.0 - 180.0


def _bloco_livre(c, pose, rng):
    """Uma pose em campo livre: 5 disparos e a fusão mínima do gerador."""
    return {"pose": pose, "ecos": C.fundir_simples(C.disparos(c, pose, rng)), "teto": None}


def _dono(xs, refletores=(1.0, -1.0), semente=11):
    """A cena do dono: refletores pontuais em x = ±1 m (y = 0, na altura do celular), celular em x = xs com giro 0."""
    c = C.vazia([((x, 0.0, 0.0), 0.2) for x in refletores])
    rng = random.Random(semente)
    return P.combinar([_bloco_livre(c, {"id": f"P{i + 1}", "x": x, "y": 0.0, "giro_graus": 0.0}, rng)
                       for i, x in enumerate(xs)])


def _caixa(giro=0.0, poses=POSES, semente=1, direita=3.4, H=2.06, filtro=None):
    c = C.caixa(SALA["esquerda"], direita, SALA["frente"], SALA["fundo"], H=H, giro_graus=giro)
    rng = random.Random(semente)
    blocos = []
    for p in poses:
        ecos = C.ecos(c, p, rng)
        blocos.append({"pose": p, "ecos": filtro(p, ecos) if filtro else ecos, "teto": None})
    return c, blocos


def _espelhos(res):
    return [a for a in res["ambiguidades"] if a["tipo"] == "espelho"]


def _parede(res, lado):
    return next(w for w in res["paredes"] if w["lado"] == lado)


# --------------------------------------------------------------------------- caso real da sessão (varredura)
def _ecos_reais(linhas):
    return [{"r": r, "kappa": k, "confiavel": cf, "nivel": nv, "apoio": ap, "n": 5, "mad_m": mad, "cima_db": cima,
             "repetivel": ap == 5, "atipicos": []} for r, k, cf, nv, ap, mad, cima in linhas]


_P1_REAL = [(0.585, -0.86, True, -11.3, 5, 0.0, -2.5), (2.062, -0.01, True, -20.3, 5, 0.0, 2.4),
            (2.6, -1.0, True, -18.1, 5, 0.0, -0.3), (2.898, -0.13, True, -20.7, 5, 0.0, -0.8),
            (3.199, 0.99, True, -21.3, 5, 0.0, 0.5), (3.403, -0.17, False, -22.8, 5, 0.0, -0.4),
            (3.805, 0.65, False, -24.0, 5, 0.0, 0.1), (4.122, 0.33, False, -23.8, 5, 0.0, -0.7),
            (4.283, -0.49, True, -23.4, 5, 0.0, -2.7), (4.673, None, False, -23.1, 5, 0.0, 0.0),
            (5.105, 0.64, False, -24.4, 5, 0.0, 3.7), (5.215, 0.57, False, -23.1, 5, 0.0, 3.9),
            (5.722, -0.79, False, -25.8, 5, 0.0, 2.1), (5.877, -0.06, False, -23.9, 5, 0.0, 1.1),
            (6.096, 0.55, False, -26.5, 5, 0.0, -1.5), (6.658, -0.1, False, -26.4, 5, 0.0, -0.6),
            (7.531, -0.81, False, -24.8, 5, 0.0, 2.1), (7.97, 0.29, False, -27.3, 4, 0.0, -0.1),
            (8.4, -0.88, False, -28.3, 5, 0.0, 0.0)]
_P2_REAL = [(0.635, -0.84, True, -12.6, 5, 0.0, -1.7), (2.062, -0.01, True, -20.2, 5, 0.0, 2.6),
            (2.6, -1.0, True, -18.0, 5, 0.0, -0.1), (2.804, 0.5, False, -26.4, 5, 0.0, -1.5),
            (3.156, 0.16, False, -17.0, 5, 0.0, -2.0), (3.33, 0.93, False, -23.8, 5, 0.0, -0.1),
            (3.769, 0.41, False, -19.7, 5, 0.0, 1.6), (4.081, -0.64, True, -20.8, 5, 0.0, -2.2),
            (4.491, None, False, -21.0, 5, 0.0, -0.4), (4.781, 0.82, False, -24.0, 5, 0.0, 1.5),
            (4.939, 0.72, False, -24.5, 5, 0.0, 1.9), (5.2, 0.66, False, -23.4, 5, 0.0, 0.4),
            (5.722, -0.79, False, -25.7, 5, 0.0, 2.4), (5.877, -0.06, False, -23.8, 5, 0.0, 1.2),
            (6.096, 0.55, False, -26.4, 5, 0.0, -1.2), (6.531, -0.66, True, -23.8, 5, 0.001, -3.2),
            (6.669, 0.2, False, -23.5, 5, 0.0, -0.9), (7.531, -0.81, False, -24.7, 5, 0.0, 2.3),
            (7.97, 0.29, False, -27.2, 4, 0.0, 0.1), (8.4, -0.88, False, -28.2, 5, 0.0, 0.2)]


def _caso_real(com_p2):
    inc = {"xy_m": 0.01, "z_m": 0.01, "giro_graus": 3.0}
    blocos = [{"pose": {"id": "P1", "x": 0.0, "y": 0.0, "z": 0.0, "giro_graus": 0.0, "incerteza": inc,
                        "fonte": "marca manual"},
               "ecos": _ecos_reais(_P1_REAL), "teto": {"r": 2.062, "confianca": "alta"}}]
    if com_p2:  # P2 = a próxima posição que o próprio poses pediu; o teto do bloco veio errado (3,156 "baixa")
        blocos.append({"pose": {"id": "P2", "x": 0.25, "y": 0.0, "z": 0.0, "giro_graus": 0.0, "incerteza": inc,
                                "fonte": "marca manual"},
                       "ecos": _ecos_reais(_P2_REAL), "teto": {"r": 3.156, "confianca": "baixa"}})
    return P.combinar(blocos, altura_mesa=0.75)


# --------------------------------------------------------------------------- testes
class TestAmbiguidadeDoDono(unittest.TestCase):
    """Refletores em x = ±1 m: uma pose só não separa esquerda de direita; a P2 a 25 cm separa, poucos mm não."""

    def test_uma_pose_fica_ambigua_e_pede_25_cm(self):
        res = _dono([0.0])
        amb = _espelhos(res)
        self.assertEqual(len(amb), 1)
        self.assertFalse(amb[0]["resolvida"])
        self.assertIsNone(amb[0]["escolhida"])
        xs = sorted(h["posicao"][0] for h in amb[0]["hipoteses"])
        self.assertAlmostEqual(xs[0], -1.0, delta=0.03)
        self.assertAlmostEqual(xs[1], 1.0, delta=0.03)
        self.assertIn("uma pose só não separa", amb[0]["motivo"])
        self.assertEqual(res["objetos"][0]["categoria"], "inferida")
        prox = res["proxima_posicao"]
        self.assertEqual((prox["id"], prox["x"], prox["y"], prox["giro_graus"]), ("P2", 0.25, 0.0, 0.0))
        self.assertIn(amb[0]["id"], prox["separa"])
        self.assertTrue(prox["instrucao"].startswith("Mova o celular 25 cm para a direita (de quem olha a tela"))
        self.assertIn("marque o lugar com fita", prox["instrucao"])
        self.assertIn("Se não couber na mesa", prox["instrucao"])

    def test_p2_a_25_cm_resolve_e_os_dois_existem(self):
        res = _dono([0.0, 0.25])
        amb = _espelhos(res)
        self.assertEqual(len(amb), 1)
        self.assertTrue(amb[0]["resolvida"])
        self.assertEqual(amb[0]["confirmadas"], [0, 1])  # os dois refletores existem, cada um no seu lado
        objs = sorted(res["objetos"], key=lambda o: o["posicao"][0])
        self.assertEqual(len(objs), 2)
        for o, x, r_p2 in zip(objs, (-1.0, 1.0), (1.25, 0.75)):
            self.assertAlmostEqual(o["posicao"][0], x, delta=0.03)
            self.assertEqual(o["categoria"], "medida")
            na_p2 = [s["eco"]["r"] for s in o["sustentacao"] if s["pose"] == "P2"]
            self.assertEqual(len(na_p2), 1)
            self.assertAlmostEqual(na_p2[0], r_p2, delta=0.01)  # as previsões passam a 0,75 / 1,25
        self.assertIsNone(res["proxima_posicao"])

    def test_poucos_milimetros_nao_resolvem(self):
        res = _dono([0.0, 0.003])
        amb = _espelhos(res)
        self.assertEqual(len(amb), 1)
        self.assertFalse(amb[0]["resolvida"])
        self.assertLess(amb[0]["separacao_m"], P.RESOLUCAO_M)
        self.assertIsNotNone(res["proxima_posicao"])

    def test_um_refletor_a_p2_confirma_o_lado(self):
        res = _dono([0.0, 0.25], refletores=(1.0,))
        amb = _espelhos(res)
        self.assertEqual(len(amb), 1)
        self.assertTrue(amb[0]["resolvida"])
        self.assertEqual(amb[0]["escolhida"], 0)
        self.assertAlmostEqual(amb[0]["hipoteses"][0]["posicao"][0], 1.0, delta=0.03)   # confirmada
        self.assertAlmostEqual(amb[0]["hipoteses"][1]["posicao"][0], -1.0, delta=0.03)  # descartada
        self.assertEqual([round(o["posicao"][0]) for o in res["objetos"]], [1])
        self.assertIsNone(res["proxima_posicao"])

    def test_seguir_a_proxima_posicao_resolve(self):
        c = C.vazia([((1.0, 0.0, 0.0), 0.2)])
        rng = random.Random(3)
        blocos = [_bloco_livre(c, {"id": "P1"}, rng)]
        prox = P.combinar(blocos)["proxima_posicao"]
        blocos.append(_bloco_livre(c, {k: prox[k] for k in ("id", "x", "y", "giro_graus")}, rng))
        res = P.combinar(blocos)
        self.assertTrue(all(a["resolvida"] for a in res["ambiguidades"]))
        self.assertIsNone(res["proxima_posicao"])


class TestSalaCaixa(unittest.TestCase):
    """Sala-caixa esq 2,9 / dir 3,4 / frente 3,2 / fundo 2,6, teto 2,06 m acima da mesa."""

    def test_p1_sozinha_fica_ambigua(self):
        _, blocos = _caixa(poses=POSES[:1], semente=7)
        res = P.combinar(blocos)
        self.assertTrue(any(not a["resolvida"] for a in _espelhos(res)))
        self.assertNotIn("medida", {_parede(res, l)["categoria"] for l in ("esquerda", "direita")})
        self.assertIsNotNone(res["proxima_posicao"])
        self.assertTrue(res["proxima_posicao"]["separa"])

    def test_quatro_poses_acham_as_quatro_paredes(self):
        for giro in (0.0, 20.0):
            with self.subTest(giro=giro):
                c, blocos = _caixa(giro=giro)
                res = P.combinar(blocos)
                self.assertAlmostEqual(res["teto"]["acima_da_mesa_m"], 2.06, delta=0.03)
                self.assertEqual(len(res["paredes"]), 4)
                for v in c["verdade"]["paredes"]:
                    w = min(res["paredes"], key=lambda w: abs(_ang(w["angulo_graus"] - v["angulo_graus"])))
                    self.assertLessEqual(abs(_ang(w["angulo_graus"] - v["angulo_graus"])), 3.0)
                    self.assertAlmostEqual(w["distancia_m"], v["D"], delta=0.03)
                    self.assertEqual(w["lado"], LADO[v["lado"]])
                    self.assertEqual(w["categoria"], "medida")
                    self.assertGreaterEqual(len({s["pose"] for s in w["sustentacao"]}), 2)
                    for s in w["sustentacao"]:
                        self.assertIn(s["pose"], ("P1", "P2", "P3", "P4"))
                        self.assertIn(s["eco"]["tipo"], ("direto", "quina teto"))
                self.assertTrue(all(a["resolvida"] for a in res["ambiguidades"]))
                self.assertIsNone(res["proxima_posicao"])
                self.assertAlmostEqual(res["medidas"]["largura_m"], 5.8, delta=0.05)
                self.assertAlmostEqual(res["medidas"]["comprimento_m"], 6.3, delta=0.05)


class TestCasoRealDaSessao(unittest.TestCase):
    """Os blocos que a varredura passou: ecos de quina parede-parede e sem kappa não viram parede, e uma parede
    "medida" nunca está errada."""

    def _confere(self, res):
        self.assertAlmostEqual(res["teto"]["acima_da_mesa_m"], 2.06, delta=0.03)
        self.assertEqual(sorted(w["lado"] for w in res["paredes"]), ["direita", "esquerda", "frente", "fundo"])
        for w in res["paredes"]:
            self.assertAlmostEqual(w["distancia_m"], SALA[w["lado"]], delta=0.03, msg=w["lado"])
            for s in w["sustentacao"]:  # 4,673 e 4,283 m são quinas parede-parede (√(d1² + d2²)), não paredes
                self.assertNotIn(s["eco"]["r"], (4.673, 4.283, 5.105, 5.722))

    def test_so_p1(self):
        res = _caso_real(False)
        self._confere(res)
        self.assertTrue(all(w["categoria"] == "inferida" for w in res["paredes"]))  # uma pose: lado não resolvido
        self.assertEqual(res["proxima_posicao"]["x"], 0.25)

    def test_p1_e_p2(self):
        res = _caso_real(True)
        self._confere(res)
        self.assertTrue({"frente", "fundo"} <= {w["lado"] for w in res["paredes"] if w["categoria"] == "medida"})
        self.assertTrue(all(a["resolvida"] for a in res["ambiguidades"]))
        self.assertIsNone(res["proxima_posicao"])
        self.assertAlmostEqual(res["medidas"]["area_m2"], 5.8 * 6.3, delta=0.5)
        obj = res["objetos"][0]  # o objeto a 0,58 m, atrás do celular
        self.assertAlmostEqual(obj["posicao"][0], 0.0, delta=0.05)
        self.assertLess(obj["posicao"][1], -0.4)


class TestCategorias(unittest.TestCase):
    def test_inferida_parede_vista_so_pelo_eco_direto_na_p1(self):
        """A parede direita só aparece na P1, pelo eco direto (sem a quina teto-parede); nas outras poses, nada dela."""
        def filtro(p, ecos):
            def dela(e):
                return any("direita" in t for t in e["tipos"])
            return [e for e in ecos if not dela(e) or (p["id"] == "P1" and "direita+teto" not in e["tipos"])]
        _, blocos = _caixa(semente=3, filtro=filtro)
        res = P.combinar(blocos)
        w = _parede(res, "direita")
        self.assertEqual(w["categoria"], "inferida")
        self.assertAlmostEqual(w["distancia_m"], 3.4, delta=0.03)
        self.assertEqual([(s["pose"], s["eco"]["tipo"]) for s in w["sustentacao"]], [("P1", "direto")])
        self.assertAlmostEqual(w["sustentacao"][0]["eco"]["r"], 3.4, delta=0.01)
        for lado in ("frente", "esquerda", "fundo"):
            self.assertEqual(_parede(res, lado)["categoria"], "medida")

    def test_sem_cobertura_parede_alem_do_alcance(self):
        """Parede direita a 9,5 m (o sonar procura até 8,5 m): a direção da caixa fica sem evidência."""
        _, blocos = _caixa(direita=9.5, semente=1)
        res = P.combinar(blocos)
        w = _parede(res, "direita")
        self.assertEqual(w["categoria"], "sem_cobertura")
        self.assertEqual(w["sustentacao"], [])
        self.assertIsNone(w["incerteza_m"])
        self.assertIn("8,5 m", w["nota"])
        for lado in ("frente", "esquerda", "fundo"):
            m = _parede(res, lado)
            self.assertEqual(m["categoria"], "medida")
            self.assertAlmostEqual(m["distancia_m"], SALA[lado], delta=0.03)
            self.assertTrue(m["sustentacao"] and all(s["pose"] in ("P1", "P2", "P3", "P4") for s in m["sustentacao"]))
        self.assertNotIn("area_m2", res["medidas"])  # sem a parede direita, só um par de opostas


class TestProximaPosicao(unittest.TestCase):
    def test_grade_sem_separacao_diz_que_nao_separa(self):
        res = _dono([0.0])
        prox = P.proxima_posicao(res, grade=[(0.0, 0.5, 0.0)])  # para a frente: as duas hipóteses continuam iguais
        self.assertEqual(prox["separa"], [])
        self.assertTrue(prox["motivo"].startswith("nenhum movimento da grade separa"))
        self.assertIn("50 cm para a frente", prox["instrucao"])

    def test_giro_separa_pelo_kappa(self):
        res = _dono([0.0])
        prox = P.proxima_posicao(res, grade=[(0.0, 0.0, 90.0)])
        self.assertEqual(prox["separa"], [res["ambiguidades"][0]["id"]])
        self.assertTrue(prox["instrucao"].startswith("Gire o celular 90° no sentido anti-horário no mesmo lugar"))
        self.assertEqual(prox["giro_graus"], 90.0)

    def test_sem_ambiguidade_aberta_da_none(self):
        self.assertIsNone(P.proxima_posicao(_dono([0.0, 0.25])))
        self.assertIsNone(P.proxima_posicao(None))
        self.assertIsNone(P.proxima_posicao({"poses": [], "ambiguidades": []}))


# a P1 do celular (11/12, banda de 16–20,5 kHz, 5 disparos fundidos pela 1.0.132): r, kappa, confiável, nível, apoio,
# MAD e cima_db. O candidato a teto (1,8255 m) não vem mais forte pelo alto-falante de cima e o kappa dele não é confiável
_P1_CELULAR = [(0.661, 0.45, False, -17.2, 5, 0.003, 3.1), (1.1485, 0.23, False, -21.6, 4, 0.0155, 4.4),
               (1.8255, -0.21, False, -20.8, 4, 0.0105, -0.4), (2.151, -0.78, False, -20.7, 4, 0.0045, -3.8),
               (2.511, -1.0, True, -22.8, 3, 0.0015, -4.2), (3.777, 0.64, True, -25.2, 3, 0.007, 2.4),
               (4.828, 1.0, False, -26.1, 3, 0.01, 3.1), (5.543, -0.33, False, -27.5, 3, 0.002, 2.7),
               (6.445, -0.16, False, -31.2, 3, 0.005, -2.9), (7.54, 0.1, False, -25.2, 3, 0.001, -1.8)]


def _bloco_celular(extra=()):
    return {"pose": {"id": "P1", "fonte": "marca manual"}, "ecos": _ecos_reais(_P1_CELULAR + list(extra)),
            "teto": {"r": 1.8255, "confianca": "media"}}


def _teto_como_no_celular(H):
    """Filtro de _caixa: o eco do teto (e o duplo) como na P1 real, sem vir de cima e com o kappa não confiável."""
    def filtro(p, ecos):
        return [dict(e, cima_db=-0.4, confiavel=False) if min(abs(e["r"] - H), abs(e["r"] - 2 * H)) < 0.03 else e
                for e in ecos]
    return filtro


def _amb_teto(res):
    return next((a for a in res["ambiguidades"] if a["tipo"] == "teto ou parede"), None)


class TestTetoOuParede(unittest.TestCase):
    """Regressão S21 (a P1 real de 11/12): o eco candidato a teto não vem mais forte pelo alto-falante de cima, e o
    teste do alto-falante recusava o teto em qualquer número de poses. A P2 pedida (25 cm de lado) dava o mesmo
    resultado com o teto ou com uma parede de lado: nada a separar. Agora a geometria das poses decide (o eco fica na
    mesma distância onde nenhuma parede ficaria), e "teto ou parede" vira uma ambiguidade que a próxima posição separa."""

    POSES = [{"id": "P1", "x": 0.0, "y": 0.0, "giro_graus": 0.0}, {"id": "P2", "x": 0.25, "y": 0.0, "giro_graus": 0.0},
             {"id": "P3", "x": 0.25, "y": 0.25, "giro_graus": 0.0}]

    def _sessao(self, n, H=2.06, direita=3.4, semente=21):
        _, blocos = _caixa(poses=self.POSES[:n], semente=semente, H=H, direita=direita,
                           filtro=_teto_como_no_celular(H if H else direita))
        blocos[0]["teto"] = {"r": H if H else direita, "confianca": "media"}  # a P1 propõe, como no celular
        return P.combinar(blocos)

    def test_p1_do_celular_fica_teto_ou_parede_e_pede_a_direita(self):
        res = P.combinar([_bloco_celular()])
        self.assertIsNone(res["teto"]["acima_da_mesa_m"])
        pend = res["teto"]["pendente"]
        self.assertAlmostEqual(pend["candidato_m"], 1.8255, delta=0.002)
        self.assertEqual(pend["lados_possiveis"], ["frente", "esquerda", "fundo", "direita"])
        amb = _amb_teto(res)
        self.assertIsNotNone(amb)
        self.assertFalse(amb["resolvida"])
        self.assertIn("-0,4 dB", amb["motivo"])
        prox = res["proxima_posicao"]
        self.assertEqual((prox["x"], prox["y"], prox["giro_graus"]), (0.25, 0.0, 0.0))
        self.assertTrue(prox["instrucao"].startswith("Mova o celular 25 cm para a direita"))
        self.assertIn("da frente ou de trás", prox["motivo"])  # o que esse passo ainda não separa
        self.assertIn("para a frente", prox["motivo"])

    def test_p2_de_lado_tira_a_parede_de_lado_e_pede_a_frente(self):
        res = self._sessao(2)
        self.assertIsNone(res["teto"]["acima_da_mesa_m"])
        self.assertEqual(res["teto"]["pendente"]["lados_possiveis"], ["frente", "fundo"])
        self.assertEqual(res["teto"]["pendente"]["poses"], ["P1", "P2"])
        amb = _amb_teto(res)
        prox = res["proxima_posicao"]
        self.assertEqual((prox["x"], prox["y"], prox["giro_graus"]), (0.25, 0.25, 0.0))
        self.assertTrue(prox["instrucao"].startswith("Mova o celular 25 cm para a frente"))
        self.assertIn(amb["id"], prox["separa"])
        self.assertGreater(prox["separacao_prevista_m"][amb["id"]], 0.04)

    def test_p3_para_a_frente_confirma_o_teto_pela_geometria(self):
        res = self._sessao(3)
        self.assertAlmostEqual(res["teto"]["acima_da_mesa_m"], 2.06, delta=0.03)
        self.assertEqual(res["teto"]["por"], "geometria")
        self.assertEqual(res["teto"]["poses"], ["P1", "P2", "P3"])
        self.assertIn("-0,4 dB", res["teto"]["nota"])
        self.assertIsNone(_amb_teto(res))

    def test_parede_de_lado_nao_vira_teto(self):
        """O motivo do teste do alto-falante continua valendo: sem teto, a parede da direita a 2,06 m (eco sem kappa,
        como o do teto) fica pendente com uma pose e cai quando a P2 anda 25 cm na direção dela."""
        res = self._sessao(1, H=None, direita=2.06)
        self.assertIsNone(res["teto"]["acima_da_mesa_m"])
        self.assertIsNotNone(_amb_teto(res))
        for n in (2, 3):
            res = self._sessao(n, H=None, direita=2.06)
            self.assertIsNone(res["teto"]["acima_da_mesa_m"], n)
            self.assertNotIn("pendente", res["teto"])
            self.assertIsNone(_amb_teto(res))

    def test_objeto_perto_vindo_de_cima_nao_vira_teto(self):
        """Regressão S22: um eco a 0,41 m e outro a 0,82 m, os dois vindos de cima (um objeto perto e o eco dele),
        viravam o teto pelo par teto-duplo, que não tinha a faixa do geometria.achar_teto (1,2–4,5 m)."""
        res = P.combinar([_bloco_celular([(0.41, 0.02, True, -15.0, 5, 0.002, 3.0),
                                          (0.82, -0.03, True, -19.0, 5, 0.002, 2.5)])])
        self.assertIsNone(res["teto"]["acima_da_mesa_m"])
        self.assertAlmostEqual(res["teto"]["pendente"]["candidato_m"], 1.8255, delta=0.002)


class TestSaida(unittest.TestCase):
    def test_mesma_entrada_mesmo_json(self):
        _, blocos = _caixa(giro=20.0, semente=2)
        a = json.dumps(P.combinar(json.loads(json.dumps(blocos))), sort_keys=True, ensure_ascii=False)
        b = json.dumps(P.combinar(json.loads(json.dumps(blocos))), sort_keys=True, ensure_ascii=False)
        self.assertEqual(a, b)
        self.assertEqual(_dono([0.0])["proxima_posicao"], _dono([0.0])["proxima_posicao"])

    def test_saida_serializavel_com_os_campos_que_a_varredura_le(self):
        for res in (_caso_real(False), _dono([0.0]), P.combinar([])):
            self.assertEqual(json.loads(json.dumps(res)), res)  # só listas e dicts: nenhuma tupla
            for k in ("referencial", "poses", "assistencia", "teto", "paredes", "objetos", "ambiguidades",
                      "proxima_posicao", "medidas", "notas"):
                self.assertIn(k, res)
            for k in ("acima_da_mesa_m", "confianca", "incerteza_m", "sustentacao", "poses"):
                self.assertIn(k, res["teto"])
            for w in res["paredes"]:
                for k in ("id", "angulo_graus", "distancia_m", "normal", "categoria", "incerteza_m", "sustentacao",
                          "lado"):
                    self.assertIn(k, w)
                self.assertIn(w["categoria"], ("medida", "inferida", "sem_cobertura"))
                self.assertIn(w["lado"], ("frente", "fundo", "esquerda", "direita"))
                for s in w["sustentacao"]:
                    self.assertTrue({"r", "apoio", "tipo", "kappa"} <= set(s["eco"]) and "pose" in s)
            for a in res["ambiguidades"]:
                for k in ("id", "tipo", "hipoteses", "poses", "separacao_m", "resolvida", "escolhida", "motivo"):
                    self.assertIn(k, a)
            for o in res["objetos"]:
                self.assertEqual(len(o["posicao"]), 2)
                self.assertIn(o["categoria"], ("medida", "inferida"))
            if res["proxima_posicao"]:
                for k in ("id", "x", "y", "z", "giro_graus", "instrucao", "separa", "separacao_prevista_m", "motivo"):
                    self.assertIn(k, res["proxima_posicao"])

    def test_pose_normal_e_assistencia(self):
        p = P.pose_normal("P3")
        self.assertEqual(p, {"id": "P3", "x": 0.0, "y": 0.0, "z": 0.0, "giro_graus": 0.0,
                             "incerteza": {"xy_m": 0.01, "z_m": 0.01, "giro_graus": 3.0}, "fonte": "marca manual"})
        self.assertEqual(P.pose_normal({"giro_graus": 270, "fonte": "imu"})["giro_graus"], -90.0)
        self.assertEqual(P.pose_normal({"giro_graus": 270, "fonte": "imu"})["fonte"], "IMU")
        c = C.vazia([((1.0, 0.0, 0.0), 0.2)])
        rng = random.Random(4)
        res = P.combinar([_bloco_livre(c, {"id": "P1"}, rng),
                          _bloco_livre(c, {"id": "P2", "x": 0.25, "fonte": "IMU"}, rng)])
        self.assertEqual(res["assistencia"], ["P2"])
        self.assertEqual(_dono([0.0])["assistencia"], "só áudio e marcas manuais")

    def test_p1_fora_da_origem_vira_o_referencial(self):
        c = C.com_pontos(C.vazia(), [((1.0, 2.0, 0.0), 0.2)])
        rng = random.Random(5)
        res = P.combinar([_bloco_livre(c, {"id": "P1", "x": 0.0, "y": 1.0, "giro_graus": 0.0}, rng)])
        self.assertEqual((res["poses"][0]["x"], res["poses"][0]["y"]), (0.0, 0.0))
        self.assertTrue(any("referencial" in n for n in res["notas"]))


class TestRobustez(unittest.TestCase):
    def test_kappa_none_em_todos_os_ecos(self):
        """Sem direção nenhuma não há semente de parede (nada é inventado); o teto do bloco ainda vale."""
        _, blocos = _caixa(filtro=lambda p, ecos: [dict(e, kappa=None, confiavel=False) for e in ecos])
        res = P.combinar(blocos)
        self.assertEqual(json.loads(json.dumps(res)), res)
        self.assertEqual(res["paredes"], [])
        for b in blocos:
            b["teto"] = {"r": 2.06, "confianca": "media"}
        res = P.combinar(blocos)
        self.assertAlmostEqual(res["teto"]["acima_da_mesa_m"], 2.06, delta=0.03)

    def test_sala_sem_eco_de_teto(self):
        _, blocos = _caixa(H=None)
        res = P.combinar(blocos)
        self.assertIsNone(res["teto"]["acima_da_mesa_m"])
        self.assertEqual(res["teto"]["confianca"], "nao_visto")
        self.assertEqual(res["teto"]["poses"], [])
        self.assertEqual(json.loads(json.dumps(res)), res)

    def test_teto_do_bloco_vale_quando_os_ecos_confirmam(self):
        _, blocos = _caixa(poses=POSES[:2])
        for b in blocos:
            b["teto"] = {"r": 2.06, "confianca": "alta"}
        res = P.combinar(blocos)
        self.assertAlmostEqual(res["teto"]["acima_da_mesa_m"], 2.06, delta=0.03)
        self.assertEqual(res["teto"]["confianca"], "alta")

    def test_teto_proposto_errado_em_todas_as_poses(self):
        """Regressão (estresse com 6 ecos espúrios por pose): o achar_teto de cada pose escolheu um eco espúrio e o teto
        certo nem entrou na disputa. O par teto + duplo dos próprios ecos agora também propõe um H."""
        _, blocos = _caixa()
        for b, errado in zip(blocos, (1.5, 1.3, 1.7, 1.6)):
            b["teto"] = {"r": errado, "confianca": "baixa"}
        res = P.combinar(blocos)
        self.assertIsNotNone(res["teto"]["acima_da_mesa_m"])
        self.assertAlmostEqual(res["teto"]["acima_da_mesa_m"], 2.06, delta=0.03)
        self.assertEqual(res["teto"]["poses"], ["P1", "P2", "P3", "P4"])

    def test_ecos_vazios_e_lixo(self):
        res = P.combinar([{"pose": "P1", "ecos": [], "teto": None}, {"pose": {"id": "P2", "x": 0.25}, "ecos": None}])
        self.assertEqual((res["paredes"], res["objetos"], res["ambiguidades"]), ([], [], []))
        self.assertIsNone(res["proxima_posicao"])
        self.assertEqual(res["teto"]["confianca"], "nao_visto")
        res = P.combinar([{"pose": "P1", "ecos": ["x", None, {"r": None}, {"r": -1.0}, {"r": "abc"}]}])
        self.assertEqual(res["paredes"], [])
        for vazio in (P.combinar([]), P.combinar(None), P.combinar([None, 3])):
            self.assertEqual(vazio["poses"], [])
            self.assertIsNone(vazio["proxima_posicao"])


if __name__ == "__main__":
    unittest.main()
