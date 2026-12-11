"""Varredura de N disparos do sonar da sala (capacidade `sala`, varredura.py) e o modelo 3D na capacidade.

Confere: um só processo toca e grava (trava, também no `medir`); ~/.controle-ir/PARAR para antes do som; volume
limitado a 70 % e restaurado; validade de cada disparo (saturação, amostras, sincronia, som direto) com id novo para
cada repetição; cinco previsões individuais e cinco acumuladas; refazer 1…4 sem o 5º dá o mesmo que foi gravado;
avaliação com gabarito só depois, com "corrigiu / reforçou / não acrescentou". Os disparos vêm da sala simulada
(testes/sala_simulada.py), com ruído e atraso diferentes a cada um: isso valida o código, não o celular.

Rodar na raiz: python3 -m unittest testes.test_sala_varredura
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

PAREDES = (2.9, 3.4, 3.2, 2.6)  # esquerda, direita, frente, trás a partir do celular (como no test_sala)
H = 2.06
OBJETOS = [((0.0, -0.5, 0.3), 0.15)]
# sem a fusão entre disparos (disparos.fundir) não há estados acumulados: estes testes só pulam num pacote sem ela
SEM_FUSAO = not (CAPS / "sala" / "disparos.py").exists()
PRECISA_FUSAO = unittest.skipIf(SEM_FUSAO, "aguarda controle-ir/capacidades/sala/disparos.py (fusão dos disparos)")


def _carregar_modulo(nome):
    spec = importlib.util.spec_from_file_location("cap_sala_" + nome + "_teste", CAPS / "sala" / (nome + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _carregar(pasta):
    os.environ["CONTROLE_IR_DIR"] = pasta
    try:
        spec = importlib.util.spec_from_file_location("cap_sala_principal_varredura", CAPS / "sala" / "principal.py")
        P = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(P)
    finally:
        del os.environ["CONTROLE_IR_DIR"]
    return P


class Sala:
    """O celular numa sala de mentira: grava o que foi tocado, com ruído e atraso diferentes a cada disparo.
    `saturar`, `falhar` e `atrasos` (pelo número da chamada, 1 = ruído de fundo) criam disparos ruins.
    O sala_simulada.gravar normaliza o pico de cada gravação (como um ganho automático); `linear` desfaz isso:
    o nível gravado acompanha a amplitude tocada."""

    def __init__(self, E, yaw=0.0, saturar=(), falhar=(), atrasos=None, ganho=1.0, linear=True):
        altos, mics = SIM._girar(SIM.ALTOS, yaw), SIM._girar(SIM.MICS, yaw)
        objs = [(np.array(p, float), r) for p, r in OBJETOS]
        self.irs = [[SIM.resposta(altos[s], mics[m], PAREDES, H, objetos=objs, semente=10 * s + m,
                                  ganho_cima=(1.0, 0.6)[s]) for m in range(2)] for s in range(2)]
        self.E, self.n, self.ganho = E, 0, ganho
        self.saturar, self.falhar, self.atrasos = set(saturar), set(falhar), dict(atrasos or {})
        self.picos, self.linear, self.ref = [], linear, None

    def __call__(self, x, tela, wav, **_):
        self.n += 1
        self.picos.append(float(np.max(np.abs(x))) if len(x) else 0.0)
        if self.n in self.falhar:
            return {"erro": "Shizuku parado"}
        lat = self.atrasos.get(self.n, 0.69 + 0.001 * (self.n % 3))
        y = SIM.gravar(x, self.irs, latencia_s=lat, ruido_dbfs=-75.0, semente=100 + self.n)
        if self.linear and self.picos[-1] > 0:
            self.ref = self.ref or self.picos[-1]
            y = y * (self.picos[-1] / self.ref)
        if self.ganho != 1.0:
            y = y * self.ganho
        with wave.open(wav, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(self.E.TAXA)
            w.writeframes(np.clip(np.round(y * 32767), -32768, 32767).astype("<i2").tobytes())
        agora = int(time.time() * 1000)
        return {"fonte": 6, "canais": 2, "taxa": self.E.TAXA, "tocado": len(x),
                "quadros": len(x) + self.E.TAXA // 2 + self.E.TAXA * 1200 // 1000,
                "pico": [int(np.max(np.abs(y[:, m])) * 32767) for m in range(2)],
                "saturadas": [3, 0] if self.n in self.saturar else [0, 0], "t_rec_ms": agora, "t_play_ms": agora + 500,
                "efeitos": {"agc": {"disponivel": True, "ativo": False}, "aec": {"disponivel": True, "ativo": False},
                            "ns": {"disponivel": True, "ativo": False}}}


class Base(unittest.TestCase):
    """Cada teste com a pasta do controle-ir descartável e o celular trocado pela sala simulada."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.P = _carregar(self.tmp.name)
        self.V = self.P.V
        E = self.P.E
        # blocos curtos como os do test_sala (mesmas bandas e janelas), para rodar em segundos
        self.blocos = [dict(E.BLOCOS_COMPLETO[0], dur=0.2, periodo=0.4, reps=2),
                       dict(E.BLOCOS_COMPLETO[1], dur=0.25, periodo=0.45, reps=2),
                       dict(E.BLOCOS_COMPLETO[2], n=100)]
        self.volumes = []

        def run(cmd, **kw):
            if cmd[:2] == ["termux-volume", "music"]:
                self.volumes.append(cmd[-1])
            return mock.Mock(stdout="", stderr="", returncode=0)

        self.patches = [mock.patch.object(E, "BLOCOS_COMPLETO", self.blocos),
                        mock.patch.object(self.P, "volume", return_value=(4, 15)),
                        mock.patch.object(self.P, "orientacao",
                                          return_value={"giro_graus": 10.0, "inclinacao_graus": 1.0, "deitado": True}),
                        mock.patch.object(self.P, "_tela", return_value=None),
                        mock.patch.object(self.P, "resumo_bluetooth", return_value=None),
                        mock.patch.object(self.P.subprocess, "run", side_effect=run),
                        mock.patch.object(self.V.time, "sleep")]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def varrer(self, sala, **arg):
        """Roda a varredura no próprio processo (o trabalhador destacado faz o mesmo)."""
        a = {"temperatura": 20.0, "pose": {"id": "P1"}, "sessao": "s1", "nulo": 6, **arg}
        pedido = self.V.preparar(self.P, a, "varredura")
        pasta = self.V.pasta_pose(self.P, pedido["sessao"], pedido["pose"]["id"])
        os.makedirs(pasta, exist_ok=True)
        self.V.gravar_json(os.path.join(pasta, "pedido.json"), pedido)
        with mock.patch.object(self.P, "gravar", sala):
            self.V.executar(self.P, pedido, pasta)
        return pedido, pasta


class TestValidade(unittest.TestCase):
    """Cada ciclo é conferido: gravador, amostras, saturação, configuração, sincronia e som direto."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.P = _carregar(cls.tmp.name)
        cls.V = cls.P.V

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def _info(self, **k):
        n = 48000
        return dict({"fonte": 6, "canais": 2, "taxa": 48000, "quadros": n + 24000 + 57600, "tocado": n,
                     "saturadas": [0, 0], "avisos": ""}, **k)

    def _r(self, atraso=0.69, snr=40.0):
        return {"deslocamento_s": atraso, "principal": "au", "bandas": {"au": {"qualidade": {"ref_snr_db": snr}}}}

    def test_disparo_bom(self):
        self.assertEqual(self.V.validar(self._info(), self._r(), 48000, 48000, [0.69, 0.691]), (True, []))

    def test_cada_defeito_tem_motivo(self):
        V = self.V
        casos = [(self._info(saturadas=[0, 2]), self._r(), "saturou"),
                 (self._info(quadros=1000), self._r(), "perdeu amostras"),
                 (self._info(tocado=10), self._r(), "tocou"),
                 (self._info(avisos="read -3"), self._r(), "avisou"),
                 (self._info(), self._r(atraso=1.2), "fora da faixa"),
                 (self._info(), self._r(atraso=0.75), "sincronia"),
                 (self._info(), self._r(snr=8.0), "som direto fraco"),
                 (self._info(fonte=9), self._r(), "configuração de áudio mudou"),
                 ({"erro": "Shizuku parado"}, None, "gravador")]
        for info, r, trecho in casos:
            ok, motivos = V.validar(info, r, 48000, 48000, [0.69], {"fonte": 6, "canais": 2, "taxa": 48000})
            self.assertFalse(ok, trecho)
            self.assertTrue(any(trecho in m for m in motivos), (trecho, motivos))

    def test_pausa_pela_reverberacao(self):
        self.assertAlmostEqual(self.V.pausa(0.8, 40.0), 0.64, places=2)  # 1,2 × 0,8 s × 40/60
        self.assertEqual(self.V.pausa(None, None), 1.0)
        self.assertEqual(self.V.pausa(5.0, 90.0), 3.0)  # teto da pausa
        self.assertEqual(self.V.pausa(0.05, 20.0), 0.3)  # piso

    def test_ruido_de_fundo_e_canais(self):
        rng = np.random.default_rng(3)
        taxa = 48000
        t = np.arange(2 * taxa) / taxa
        a = rng.standard_normal(2 * taxa) * 1e-3
        b = rng.standard_normal(2 * taxa) * 1e-3 + 0.01 * np.sin(2 * np.pi * 3000 * t)
        r = self.V.analisar_ruido(np.stack([a, b], 1), taxa)
        self.assertTrue(r["canais_independentes"])
        f = r["por_canal"][1]["faixas_dbfs"]
        self.assertGreater(f["2-5 kHz"], f["9-14 kHz"] + 20)  # o tom de 3 kHz fica na faixa dele
        igual = self.V.analisar_ruido(np.stack([a, a], 1), taxa)
        self.assertFalse(igual["canais_independentes"])  # o mesmo microfone duplicado


class TestTravaEParada(Base):
    def test_trava_barra_outra_medicao_e_solta_a_de_processo_morto(self):
        P, V = self.P, self.V
        self.assertTrue(V.pegar_trava(P, "varredura", "s1"))
        self.assertFalse(V.pegar_trava(P, "medir"))
        r = P.medir({"temperatura": 20.0})
        self.assertIn("já está em uso", r["erro"])
        r = V.iniciar(P, {"temperatura": 20.0, "esperar_s": 0}, "varredura")
        self.assertIn("já está em uso", r["erro"])
        V.soltar_trava(P)
        self.assertIsNone(V.trava_ocupada(P))
        V.gravar_json(V._arq_trava(P), {"pid": 2 ** 22 + 12345, "tipo": "varredura"})  # pid que não existe
        self.assertIsNone(V.trava_ocupada(P))
        self.assertTrue(V.pegar_trava(P, "medir"))
        V.soltar_trava(P)

    def test_parar_existe_nenhum_som(self):
        Path(self.P.BASE).mkdir(parents=True, exist_ok=True)
        (Path(self.P.BASE) / "PARAR").write_text("")
        sala = Sala(self.P.E)
        _, pasta = self.varrer(sala)
        self.assertEqual(sala.n, 0, "com PARAR nada pode tocar")
        est = self.V.ler_json(os.path.join(pasta, "estado.json"))
        self.assertEqual(est["fase"], "parado")
        self.assertEqual(self.volumes, [], "com PARAR nem o volume muda")

    def test_volume_limitado_e_restaurado_mesmo_com_erro(self):
        sala = Sala(self.P.E, falhar={1})
        pedido, pasta = self.varrer(sala, volume=1.0)
        self.assertEqual(pedido["volume"], 0.7)
        self.assertIn("limitado", pedido["aviso_volume"])
        self.assertEqual(self.volumes, ["10", "4"])  # 70 % de 15, depois o de antes
        est = self.V.ler_json(os.path.join(pasta, "estado.json"))
        self.assertEqual(est["fase"], "erro")
        self.assertIn("gravador", est["erro"])

    def test_pose_e_sessao(self):
        V = self.V
        self.assertEqual(V._pose({"pose": "P2/../x"})["id"], "P2x")
        self.assertEqual(V._pose({})["id"], "P1")
        self.assertEqual(V._pose({"pose": {"id": "P3", "x": 0.25}})["x"], 0.25)
        os.makedirs(os.path.join(V.raiz(self.P), "20261210-150000", "P1"))
        V.gravar_json(os.path.join(V.raiz(self.P), "20261210-150000", "P1", "estados.json"), {})
        self.assertEqual(V.sessao_padrao(self.P, "P2"), "20261210-150000")  # continua a sessão recente
        self.assertNotEqual(V.sessao_padrao(self.P, "P1"), "20261210-150000")  # P1 já medida: sessão nova


class TestTrabalhador(Base):
    def test_processo_destacado_passa_a_trava_e_solta_no_fim(self):
        """iniciar abre `principal.py --trabalho`; aqui não há gravador (sem ecj/dx): termina com erro claro."""
        P, V = self.P, self.V
        os.environ["CONTROLE_IR_DIR"] = self.tmp.name
        try:
            with mock.patch.object(P, "volume", return_value=(None, None)):
                r = V.iniciar(P, {"temperatura": 20.0, "sessao": "s9", "esperar_s": 60}, "varredura")
        finally:
            del os.environ["CONTROLE_IR_DIR"]
        self.assertEqual(r["fase"], "erro", r)
        self.assertIn("gravador", r["erro"])
        self.assertIsNone(V.trava_ocupada(P))
        self.assertTrue(os.path.exists(os.path.join(r["pasta"], "pedido.json")))
        log = Path(r["pasta"], "trabalho.log").read_text("utf-8")
        self.assertNotIn("Traceback", log, log)


class TestVarredura(Base):
    """Cinco disparos na sala simulada: registros, estados, refazer, inválidos, avaliação e 3D."""

    @PRECISA_FUSAO
    def test_cinco_individuais_e_cinco_acumuladas(self):
        sala = Sala(self.P.E)
        pedido, pasta = self.varrer(sala)
        self.assertEqual(sala.n, 6)  # ruído de fundo + 5 disparos
        self.assertEqual(sala.picos[0], 0.0)  # o fundo é gravado sem tocar nada
        est = self.V.ler_json(os.path.join(pasta, "estados.json"))
        self.assertEqual(len(est["individuais"]), 5)
        self.assertEqual(len(est["acumulados"]), 5)
        self.assertEqual(est["ids"], [f"P1-d{i}" for i in range(1, 6)])
        for out in est["individuais"] + est["acumulados"]:
            self.assertAlmostEqual(out["teto"]["r"], H, delta=0.03)
        rel = self.V.relatorio(self.P, pasta)
        self.assertEqual(rel["fase"], "fim")
        self.assertEqual([lin["k"] for lin in rel["tabela"]], [1, 2, 3, 4, 5])
        self.assertIn("A_primeiro_disparo", rel["comparacao"])
        self.assertIn("C_mediana_associada", rel["comparacao"])
        self.assertIsNotNone(rel["efeito_ultimo"])
        regs = self.V.ler_disparos(pasta)
        self.assertTrue(all(r["t_disparo_ms"] for r in regs))
        self.assertTrue(all(r["valido"] for r in regs))
        self.assertTrue(os.path.exists(os.path.join(pasta, "ruido.json")))
        self.assertTrue(os.path.exists(os.path.join(pasta, "tabela.md")))
        self.assertTrue(os.path.exists(rel["modelo3d"]["caminhos"]["html"]))
        self.assertFalse(list(Path(self.P.TMP).glob("*.wav")), "o áudio tem que ser apagado")
        self.assertIsNone(self.V.trava_ocupada(self.P))
        # a mesma varredura vira uma sala da galeria "Salas em 3D" (documento do banco do artefato)
        g = self.P.acao_galeria({"sessao": "s1", "pose": "P1", "nome": "Sala simulada", "fonte": "simulação"})
        self.assertNotIn("erro", g, g)
        reg = g["registro"]
        self.assertTrue(reg["id"].endswith("-sala-simulada"), reg["id"])
        self.assertIn(f"salas/{reg['id']}", g["dica"])
        self.assertEqual((reg["fonte"], reg["condicoes"]["disparos"], reg["condicoes"]["poses"]), ("simulação", 5, 1))
        self.assertIn("5 disparos", reg["origem"])
        self.assertAlmostEqual(reg["cena"]["sala"]["altura"], H + 0.75, delta=0.03)
        self.assertIn(reg["qualidade"]["veredito"], ("explica", "ambíguo", "nenhum modelo explica bem"))
        self.assertEqual(set(reg["qualidade"]["paredes"]), {"frente", "fundo", "esquerda", "direita"})
        self.assertNotIn("obj", reg["cena"])
        texto = json.dumps(reg, ensure_ascii=False)
        self.assertLess(len(texto), 60_000)  # cabe folgado num documento do banco
        self.assertNotIn("NaN", texto)
        self.assertGreaterEqual(len(reg["descricao"]), 6)
        self.assertIn("Veredito desta medição", " ".join(reg["descricao"]))
        self.assertIn("erro", self.P.acao_galeria({"sessao": "s1", "pose": "P9"}))

    def test_refazer_1_a_4_sem_o_quinto_da_o_mesmo(self):
        _, pasta = self.varrer(Sala(self.P.E))
        r4 = self.V.refazer(self.P, {"sessao": "s1", "pose": {"id": "P1"}, "ate": 4})
        self.assertTrue(r4["reproduz"], r4)
        self.assertEqual(r4["conferidos"], 4)
        r5 = self.V.refazer(self.P, {"sessao": "s1"})
        self.assertTrue(r5["reproduz"], r5)

    @PRECISA_FUSAO
    def test_disparo_invalido_ganha_id_novo(self):
        sala = Sala(self.P.E, saturar={3}, atrasos={5: 0.74})  # 2º disparo satura; 4º perde a sincronia
        _, pasta = self.varrer(sala)
        est = self.V.ler_json(os.path.join(pasta, "estados.json"))
        self.assertEqual(est["ids"], ["P1-d1", "P1-d3", "P1-d5", "P1-d6", "P1-d7"])
        ruins = {r["id"]: r["motivos"] for r in self.V.ler_disparos(pasta) if not r["valido"]}
        self.assertEqual(set(ruins), {"P1-d2", "P1-d4"})
        self.assertIn("saturou", " ".join(ruins["P1-d2"]))
        self.assertIn("sincronia", " ".join(ruins["P1-d4"]))
        self.assertEqual(len(est["acumulados"]), 5)

    @PRECISA_FUSAO
    def test_avaliar_so_depois_e_diz_o_que_o_ultimo_fez(self):
        _, pasta = self.varrer(Sala(self.P.E))
        self.assertFalse(os.path.exists(os.path.join(pasta, "avaliacao.json")))
        gab = {"teto_acima_do_celular_m": H, "paredes": {"frente": 3.2, "fundo": 2.6, "esquerda": 2.9, "direita": 3.4}}
        r = self.V.avaliar(self.P, {"sessao": "s1", "gabarito": gab})
        self.assertTrue(os.path.exists(os.path.join(pasta, "avaliacao.json")))
        self.assertLess(abs(r["comparacao_cm"]["C_mediana_associada"]["teto"]), 3.0)
        self.assertEqual(set(r["comparacao_cm"]), {"A_primeiro_disparo", "B_media_simples", "C_mediana_associada"})
        respostas = ("não acrescentou informação", "corrigiu", "reforçou o mesmo erro", "piorou", "sem estimativa")
        self.assertIn("teto", r["ultimo_disparo"])
        for v in r["ultimo_disparo"].values():
            self.assertTrue(v.startswith(respostas), v)


class TestEfeitoDoUltimo(unittest.TestCase):
    """Sem e com gabarito: a última captura corrigiu, reforçou o erro ou não acrescentou?"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.V = _carregar(cls.tmp.name).V

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @staticmethod
    def _out(teto, a):
        return {"teto": {"r": teto}, "paredes": [{"vaga": "A", "distancia_m": a, "kappa": 0.98, "confianca": "alta"}]}

    def test_sem_gabarito(self):
        ind = [self._out(2.10, 3.30)] + [self._out(2.06, 3.20)] * 4
        acu = [self._out(2.10, 3.30), self._out(2.08, 3.25), self._out(2.06, 3.22), self._out(2.06, 3.20),
               self._out(2.06, 3.20)]
        r = self.V.efeito_ultimo(ind, acu)
        self.assertEqual(r["teto_m"], "não acrescentou informação")
        self.assertEqual(r["frente"], "não acrescentou informação")
        acu[-1] = self._out(2.06, 3.10)
        self.assertIn("afastou do 1º", self.V.efeito_ultimo(ind, acu)["frente"])
        # S18: números em texto com vírgula, não "(3.3 → 3.1 m)"
        self.assertIn("(3,30 → 3,10 m)", self.V.efeito_ultimo(ind, acu)["frente"])
        acu[-1] = self._out(2.06, 3.29)
        self.assertIn("aproximou do 1º", self.V.efeito_ultimo(ind, acu)["frente"])
        self.assertIn("(3,30 m; 3,20 → 3,29 m)", self.V.efeito_ultimo(ind, acu)["frente"])

    def test_parede_ancora_trocando_de_lado_nao_troca_frente_e_fundo(self):
        """S17 (11/12): a vaga A é a parede que prendeu a caixa; num disparo foi a de trás (2,60 m, kappa -0,95), no
        outro a da frente (3,20 m, kappa 0,95). A tabela e o erro contra a trena liam A como frente: 60 cm de "erro"
        e "afastou do 1º disparo" sem nada ter mudado na sala."""
        V = self.V

        def sala(ka, a, b, c, d):
            s = (1 - ka * ka) ** 0.5
            return {"teto": {"r": 2.06}, "paredes": [
                {"vaga": "A", "distancia_m": a, "kappa": round(ka, 2), "confianca": "alta"},
                {"vaga": "B", "distancia_m": b, "kappa": round(-ka, 2), "confianca": "alta"},
                {"vaga": "C", "distancia_m": c, "kappa": round(s, 2), "confianca": "media"},
                {"vaga": "D", "distancia_m": d, "kappa": round(-s, 2), "confianca": "media"}]}
        presa_atras = sala(-0.95, 2.60, 3.20, 2.90, 3.40)   # A = fundo; a lateral de kappa +0,31 é C (2,90 m)
        presa_na_frente = sala(0.95, 3.20, 2.60, 2.90, 3.40)  # A = frente; a mesma lateral de kappa +0,31 é C
        for out in (presa_atras, presa_na_frente):
            linha = V.resumo(out)
            self.assertEqual((linha["frente"], linha["fundo"], linha["esquerda"], linha["direita"]),
                             (3.20, 2.60, 2.90, 3.40))
        r = V.efeito_ultimo([presa_atras], [presa_atras, presa_na_frente])
        for lado in ("frente", "fundo", "esquerda", "direita"):
            self.assertEqual(r[lado], "não acrescentou informação", lado)
        gab = {"teto_acima_do_celular_m": 2.06, "paredes": {"frente": 3.2, "fundo": 2.6}}
        self.assertEqual(V._erros(V.resumo(presa_atras), gab), {"teto": 0.0, "frente": 0.0, "fundo": 0.0})

    def test_lados_iguais_no_modelo3d_e_na_tabela(self):
        """A tabela da varredura e o modelo 3D usam a mesma regra de lado (S17), para qualquer giro da sala."""
        M = _carregar_modulo("modelo3d")
        for graus in range(-180, 181, 5):
            ka = round(math.cos(math.radians(graus)), 2)
            self.assertEqual(self.V.lados_por_kappa(ka), M.lados_por_kappa(ka), ka)
            med = {"paredes": [{"vaga": v, "distancia_m": 2.0 + i, "kappa": k, "confianca": "alta"} for i, (v, k) in
                               enumerate(zip("ABCD", (ka, -ka, (1 - ka * ka) ** 0.5, -(1 - ka * ka) ** 0.5)))]}
            paredes, _ = M.paredes_do_celular(med)
            _, _, lados = M._lados(paredes)
            self.assertEqual({lado: p["vaga"] for lado, p in lados.items()},
                             {lado: v for v, lado in self.V.lados_por_kappa(ka).items()}, ka)

    def test_com_gabarito(self):
        V = self.V
        ind = [{"teto": 0.05}]
        self.assertEqual(V._efeito_com_gabarito(ind, [{"teto": 0.04}, {"teto": 0.045}])["teto"],
                         "não acrescentou informação")
        self.assertIn("corrigiu", V._efeito_com_gabarito(ind, [{"teto": 0.04}, {"teto": 0.01}])["teto"])
        self.assertIn("reforçou o mesmo erro", V._efeito_com_gabarito(ind, [{"teto": 0.02}, {"teto": 0.05}])["teto"])
        self.assertIn("piorou", V._efeito_com_gabarito(ind, [{"teto": 0.02}, {"teto": -0.05}])["teto"])

    def test_erros_por_lado(self):
        linha = {"teto_m": 2.10, "frente": 3.25, "fundo": 2.55, "esquerda": 3.0, "direita": 3.5}
        gab = {"teto_acima_do_celular_m": 2.06, "paredes": {"frente": 3.2, "fundo": 2.6, "esquerda": 2.9,
                                                             "direita": 3.4}}
        e = self.V._erros(linha, gab)
        self.assertEqual(e, {"teto": 0.04, "frente": 0.05, "fundo": -0.05, "esquerda": 0.1, "direita": 0.1})

    def test_concordaram_e_erraram(self):
        V = self.V
        est = {"individuais": [{"teto": {"r": 2.15 + 0.004 * i}, "paredes": []} for i in range(5)]}
        r = V._concordaram_e_erraram(est, {"teto_acima_do_celular_m": 2.06, "paredes": {}})
        self.assertEqual([x["grandeza"] for x in r], ["teto"])
        self.assertEqual(r[0]["disparos"], 5)


class TestCalibracao(Base):
    """Fundo, 5 disparos iguais e 1 a meia amplitude: atraso repetível, faixas, folga e ganho automático."""

    def calibrar(self, sala, **arg):
        a = {"temperatura": 20.0, "sessao": "cal", "nulo": 0, **arg}
        pedido = self.V.preparar(self.P, a, "calibracao")
        pasta = os.path.join(self.P.MEDICOES, "calibracao", pedido["sessao"])
        os.makedirs(pasta, exist_ok=True)
        self.V.gravar_json(os.path.join(pasta, "pedido.json"), pedido)
        with mock.patch.object(self.P, "gravar", sala):
            self.V.calibrar(self.P, pedido, pasta)
        return self.V.ler_json(os.path.join(pasta, "calibracao.json"))

    def test_caminho_linear(self):
        sala = Sala(self.P.E)
        cal = self.calibrar(sala, parede_m=3.2)
        self.assertEqual(sala.n, 7)  # fundo + 5 + meia amplitude
        self.assertAlmostEqual(sala.picos[-1], sala.picos[1] / 2, places=6)  # a meia amplitude vai no sinal
        self.assertLess(cal["atraso"]["amplitude_ms"], 5.0)
        self.assertTrue(cal["ruido"]["canais_independentes"])
        self.assertIn("linear", cal["linearidade"]["leitura"])
        self.assertAlmostEqual(cal["linearidade"]["queda_db"], -6.02, delta=1.5)
        self.assertEqual(cal["gravador"]["fonte"], 6)
        self.assertFalse(cal["gravador"]["efeitos"]["agc"]["ativo"])
        self.assertTrue(cal["bandas"]["au"]["mics_diferentes"])
        self.assertLess(cal["teto_repetibilidade"]["amplitude_mm"], 10.0)
        self.assertLess(abs(cal["parede"]["erro_cm"]), 3.0, cal["parede"])
        self.assertTrue(os.path.exists(os.path.join(self.P.MEDICOES, "calibracao.json")))

    def test_ganho_automatico_aparece(self):
        """Gravação que volta sempre ao mesmo pico (como um ganho automático): a meia amplitude não cai 6 dB."""
        cal = self.calibrar(Sala(self.P.E, linear=False))
        self.assertIn("ganho automático", cal["linearidade"]["leitura"])
        self.assertGreater(cal["linearidade"]["queda_db"], -2.0)


class TestModelo3D(Base):
    def test_modelo3d_da_medicao_guardada(self):
        P = self.P
        exemplo = CAPS / "sala" / "exemplos" / "sala-2026-12-10.json"
        r = P.acao_modelo3d({"medicao": str(exemplo), "titulo": "Sala de teste"})
        self.assertNotIn("erro", r, r)
        for k in ("pagina", "obj", "cena"):
            self.assertTrue(os.path.exists(r[k]), k)
        html = Path(r["pagina"]).read_text("utf-8")
        self.assertIn("Sala de teste", html)
        self.assertNotIn("__CENA__", html)
        self.assertAlmostEqual(r["pe_direito_m"], 2.064 + 0.75, delta=0.01)
        self.assertIn("erro", P.acao_modelo3d({}))  # nenhuma medição guardada ainda

    def test_registro_da_galeria_e_descricao(self):
        """O documento da galeria e a descrição em texto: números da medição, confiança e o que é incerto."""
        P = self.P
        exemplo = CAPS / "sala" / "exemplos" / "sala-2026-12-10.json"
        self.assertIn("erro", P.acao_galeria({}))  # nenhuma medição guardada ainda
        with mock.patch.object(P, "ULTIMA", str(exemplo)):
            g = P.acao_galeria({"nome": "Sala de aula", "fonte": "real", "origem": "duas gravações no mesmo lugar"})
        reg = g["registro"]
        self.assertEqual(reg["id"], "2026-12-10-sala-de-aula")
        self.assertEqual((reg["nome"], reg["fonte"], reg["quando"]), ("Sala de aula", "real", "2026-12-10"))
        self.assertEqual(reg["qualidade"]["teto"], "alta")
        self.assertEqual(reg["qualidade"]["paredes"]["esquerda"], "alta")
        self.assertEqual(reg["condicoes"]["temperatura_c"], 25.0)
        d = reg["descricao"]
        self.assertEqual(len(d), 7)
        self.assertTrue(all(isinstance(x, str) and x.strip() for x in d))
        tudo = " ".join(d)
        for frase in ("sem câmera", "em 10/12/2026: duas gravações no mesmo lugar", "2,06\u00a0m acima do tampo",
                      "confiança alta", "2,81\u00a0m", "podem estar trocadas", "você (perto do celular)",
                      "acertou 94% das vezes", "girar o celular ~90°", "trena"):
            self.assertIn(frase, tudo)
        for ruim in ("None", "nan", "{", "}"):
            self.assertNotIn(ruim, tudo)
        # a parede de confiança baixa sai com uma casa só e marcada como inferida; a alta com duas e ± em cm
        self.assertRegex(d[2], r"parede da frente a 2,8\u00a0m do celular \(inferida pelo formato da sala, confiança baixa")
        self.assertRegex(d[2], r"parede da esquerda a 3,6\d\u00a0m do celular \(medida, confiança alta, ±\d+\u00a0cm\)")
        self.assertIn("parede do fundo a 3,25", d[2])
        # o id não muda entre chamadas (gravar de novo substitui a mesma sala na galeria)
        with mock.patch.object(P, "ULTIMA", str(exemplo)):
            self.assertEqual(P.acao_galeria({"nome": "Sala de aula"})["registro"]["id"], reg["id"])


if __name__ == "__main__":
    unittest.main()
