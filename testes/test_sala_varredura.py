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
import io
import json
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


class SalaPose(Sala):
    """A mesma sala, com o celular noutra pose do referencial da P1: (x, y) em metros e giro anti-horário."""

    def __init__(self, E, x=0.0, y=0.0, giro=0.0, **kw):
        super().__init__(E, yaw=giro, **kw)
        altos = SIM._girar(SIM.ALTOS, giro) + np.array([x, y, 0.0])
        mics = SIM._girar(SIM.MICS, giro) + np.array([x, y, 0.0])
        objs = [(np.array(p, float), r) for p, r in OBJETOS]
        self.irs = [[SIM.resposta(altos[s], mics[m], PAREDES, H, objetos=objs, semente=10 * s + m,
                                  ganho_cima=(1.0, 0.6)[s]) for m in range(2)] for s in range(2)]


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

    def test_atraso_que_alterna_um_periodo_de_audio_vale(self):
        """S17. No POCO (11/12) o atraso alternou entre ~660 e ~680 ms, um período de áudio (20,4–20,9 ms), e o limite
        de 20 ms jogava fora disparos bons. Cada disparo se alinha pelo próprio som direto, então um período não é
        sincronia perdida; dois ou mais continuam sendo."""
        ant, cfg = [0.6627, 0.678, 0.6805], {"fonte": 6, "canais": 2, "taxa": 48000}
        self.assertEqual(self.V.validar(self._info(), self._r(atraso=0.6576), 48000, 48000, ant, cfg), (True, []))
        ok, motivos = self.V.validar(self._info(), self._r(atraso=0.636), 48000, 48000, ant, cfg)
        self.assertFalse(ok)
        self.assertIn("sincronia", " ".join(motivos))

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

    def test_refazer_1_a_4_sem_o_quinto_da_o_mesmo(self):
        _, pasta = self.varrer(Sala(self.P.E))
        r4 = self.V.refazer(self.P, {"sessao": "s1", "pose": {"id": "P1"}, "ate": 4})
        self.assertTrue(r4["reproduz"], r4)
        self.assertEqual(r4["conferidos"], 4)
        r5 = self.V.refazer(self.P, {"sessao": "s1"})
        self.assertTrue(r5["reproduz"], r5)

    def test_refazer_gravar_regrava_com_a_analise_atual(self):
        """refazer gravar=true: estados de uma análise antiga (aqui, um teto apagado) são refeitos com o código atual,
        os de antes ficam guardados, e o refazer seguinte reproduz o que foi gravado."""
        _, pasta = self.varrer(Sala(self.P.E))
        arq = os.path.join(pasta, "estados.json")
        est = self.V.ler_json(arq)
        est["acumulados"][-1]["teto"] = None
        self.V.gravar_json(arq, est)
        self.assertIn("erro_gravar", self.V.refazer(self.P, {"sessao": "s1", "ate": 3, "gravar": True}))
        r = self.V.refazer(self.P, {"sessao": "s1", "gravar": True})
        self.assertFalse(r["reproduz"])
        self.assertTrue(os.path.exists(os.path.join(pasta, r["regravado"]["estados_antes"])))
        self.assertAlmostEqual(self.V.ler_json(arq)["acumulados"][-1]["teto"]["r"], H, delta=0.03)
        self.assertEqual(self.V.ler_json(arq)["ids"], [f"P1-d{i}" for i in range(1, 6)])
        self.assertTrue(self.V.refazer(self.P, {"sessao": "s1"})["reproduz"])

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
        return {"teto": {"r": teto}, "paredes": [{"vaga": "A", "distancia_m": a, "confianca": "alta"}]}

    def test_sem_gabarito(self):
        ind = [self._out(2.10, 3.30)] + [self._out(2.06, 3.20)] * 4
        acu = [self._out(2.10, 3.30), self._out(2.08, 3.25), self._out(2.06, 3.22), self._out(2.06, 3.20),
               self._out(2.06, 3.20)]
        r = self.V.efeito_ultimo(ind, acu)
        self.assertEqual(r["teto_m"], "não acrescentou informação")
        self.assertEqual(r["frente"], "não acrescentou informação")  # sem kappa: A à frente (convenção antiga)
        acu[-1] = self._out(2.06, 3.10)
        self.assertIn("afastou do 1º", self.V.efeito_ultimo(ind, acu)["frente"])
        acu[-1] = self._out(2.06, 3.29)
        self.assertIn("aproximou do 1º", self.V.efeito_ultimo(ind, acu)["frente"])

    def test_com_gabarito(self):
        V = self.V
        ind = [{"teto": 0.05}]
        self.assertEqual(V._efeito_com_gabarito(ind, [{"teto": 0.04}, {"teto": 0.045}])["teto"],
                         "não acrescentou informação")
        self.assertIn("corrigiu", V._efeito_com_gabarito(ind, [{"teto": 0.04}, {"teto": 0.01}])["teto"])
        self.assertIn("reforçou o mesmo erro", V._efeito_com_gabarito(ind, [{"teto": 0.02}, {"teto": 0.05}])["teto"])
        self.assertIn("piorou", V._efeito_com_gabarito(ind, [{"teto": 0.02}, {"teto": -0.05}])["teto"])

    def test_erros_por_lado(self):
        linha = {"teto_m": 2.10, "A": 3.25, "B": 2.55, "C": 3.0, "D": 3.5}
        gab = {"teto_acima_do_celular_m": 2.06, "paredes": {"frente": 3.2, "fundo": 2.6, "esquerda": 2.9,
                                                             "direita": 3.4}}
        e = self.V._erros(linha, gab)
        self.assertEqual(e, {"teto": 0.04, "frente": 0.05, "fundo": -0.05, "esquerda": 0.1, "direita": 0.1})

    @staticmethod
    def _sala(a, b, c, d, ka):
        """Previsão com as quatro paredes; a âncora A tem kappa `ka` (as outras seguem a caixa: −ka, ±sen)."""
        s = round((1 - ka * ka) ** 0.5, 2)
        return {"teto": {"r": 2.06}, "paredes": [
            {"vaga": "A", "distancia_m": a, "kappa": ka, "confianca": "alta"},
            {"vaga": "B", "distancia_m": b, "kappa": -ka, "confianca": "alta"},
            {"vaga": "C", "distancia_m": c, "kappa": s, "confianca": "media"},
            {"vaga": "D", "distancia_m": d, "kappa": -s, "confianca": "media"}]}

    def test_ancora_atras_nao_vira_frente(self):
        """S12: a vaga A é a hipótese mais forte (a âncora), não a parede da frente. Com kappa negativo ela está
        atrás: a avaliação e o efeito do último disparo usam a direção, nunca o rótulo (que troca entre disparos)."""
        gab = {"teto_acima_do_celular_m": 2.06, "paredes": {"frente": 3.2, "fundo": 2.6, "esquerda": 2.9,
                                                             "direita": 3.4}}
        atras = self._sala(2.60, 3.20, 2.90, 3.40, -0.95)   # âncora = parede de trás
        frente = self._sala(3.20, 2.60, 2.90, 3.40, 0.95)   # a mesma sala, âncora = parede da frente
        self.assertEqual(self.V._erros(self.V.resumo(atras), gab),
                         {"teto": 0.0, "frente": 0.0, "fundo": 0.0, "esquerda": 0.0, "direita": 0.0})
        r = self.V.efeito_ultimo([frente, frente], [frente, atras])
        self.assertTrue(r, r)
        for ch, v in r.items():
            self.assertEqual(v, "não acrescentou informação", (ch, v))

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



class TestSessao(Base):
    """Várias posições na mesma sessão (poses.py): a P1 já diz o que ficou ambíguo e onde pôr o celular; a 2ª
    posição, no lugar pedido, entra no mesmo referencial, e o 3D desenha as duas."""

    def _pose_seguinte(self, pasta):
        sess = self.V.ler_json(os.path.join(os.path.dirname(pasta), "sessao.json"))
        self.assertIsNotNone(sess)
        self.assertNotIn("erro", sess, sess)
        return sess, (sess["resultado"] or {}).get("proxima_posicao")

    def test_uma_posicao_diz_o_que_falta_e_onde_por_o_celular(self):
        _, pasta = self.varrer(SalaPose(self.P.E), pose={"id": "P1"})
        sess, prox = self._pose_seguinte(pasta)
        self.assertEqual([p["id"] for p in sess["poses_medidas"]], ["P1"])
        res = sess["resultado"]
        self.assertAlmostEqual(res["teto"]["acima_da_mesa_m"], H, delta=0.03)
        # numa posição só, esquerda e direita se espelham: a ambiguidade fica aberta e a próxima posição a separa
        self.assertTrue([a for a in res["ambiguidades"] if not a.get("resolvida")])
        self.assertIsNotNone(prox)
        for k in ("id", "x", "y", "giro_graus", "instrucao"):
            self.assertIn(k, prox)
        self.assertNotEqual((prox["x"], prox["y"], prox["giro_graus"]), (0.0, 0.0, 0.0))
        # a resposta da varredura e a acao=sessao levam o mesmo resumo
        rel = self.V.relatorio(self.P, pasta)
        self.assertEqual(rel["sessao"]["proxima_posicao"], prox)
        with mock.patch.object(sys, "argv", ["principal.py"]), \
                mock.patch.object(sys, "stdin", io.StringIO('{"acao": "sessao"}')), \
                mock.patch.object(sys, "stdout", new_callable=io.StringIO) as saida:
            self.P.main()
        r = json.loads(saida.getvalue())
        self.assertEqual(r.get("proxima_posicao"), prox, r)

    def test_segunda_posicao_no_lugar_pedido_resolve_e_o_3d_tem_as_duas(self):
        _, pasta1 = self.varrer(SalaPose(self.P.E), pose={"id": "P1"})
        _, prox = self._pose_seguinte(pasta1)
        pose2 = {"id": prox["id"], "x": prox["x"], "y": prox["y"], "giro_graus": prox["giro_graus"]}
        gira = {"giro_graus": 10.0 + prox["giro_graus"], "inclinacao_graus": 1.0, "deitado": True}
        with mock.patch.object(self.P, "orientacao", return_value=gira):
            _, pasta2 = self.varrer(SalaPose(self.P.E, prox["x"], prox["y"], prox["giro_graus"]), pose=pose2)
        sess, _ = self._pose_seguinte(pasta2)
        self.assertEqual([p["id"] for p in sess["poses_medidas"]], ["P1", prox["id"]])
        self.assertEqual(sess["total_disparos"], 10)
        res = sess["resultado"]
        espelhos = [a for a in res["ambiguidades"] if a.get("tipo") == "espelho"]
        self.assertTrue(espelhos)
        self.assertTrue(any(a.get("resolvida") for a in espelhos), espelhos)
        # paredes medidas, no referencial da P1: cada uma perto de uma parede de verdade e na direção certa
        verdade = {0.0: PAREDES[2], 180.0: PAREDES[3], 90.0: PAREDES[0], 270.0: PAREDES[1]}
        medidas = [w for w in res["paredes"] if w.get("categoria") == "medida"]
        self.assertGreaterEqual(len(medidas), 2, res["paredes"])
        for w in medidas:
            alfa = min(verdade, key=lambda a: abs(((w["angulo_graus"] - a + 180) % 360) - 180))
            self.assertLess(abs(((w["angulo_graus"] - alfa + 180) % 360) - 180), 15, w)
            self.assertAlmostEqual(w["distancia_m"], verdade[alfa], delta=0.06, msg=w)
            self.assertTrue(w.get("sustentacao"), w)
        html = Path(sess["modelo3d"]["caminhos"]["html"]).read_text("utf-8")
        cena = json.loads(Path(sess["modelo3d"]["caminhos"]["cena"]).read_text("utf-8"))
        self.assertEqual(len(cena["poses"]), 2)
        self.assertNotIn("__CENA__", html)


DADOS_P1 = AQUI / "dados" / "sala-p1-2026-12-11.json"
CH_ECO = ("r", "kappa", "nivel", "confiavel", "cima_db", "r_soma")


def disparos_reais(so_validos=True):
    """Os disparos da P1 medida no POCO em 11/12 (só os ecos guardados: r, kappa, nível, confiável, cima_db, r_soma e
    o nível por alto-falante), no formato do registro da varredura. A gravação foi apagada no celular."""
    regs = []
    for i, d in json.loads(DADOS_P1.read_text("utf-8")).items():
        if so_validos and not d["valido"]:
            continue
        bandas = {n: [dict(zip(CH_ECO, (e[0], e[1], e[2], bool(e[3]), e[4], e[5])), alto={"0": e[6], "1": e[7]})
                      for e in es] for n, es in d["bandas"].items()}
        regs.append({"id": i, "valido": d["valido"], "principal": d["principal"], "atraso_s": d["atraso_s"],
                     "t_disparo_ms": d["t"], "qualidade": d["q"], "bandas": bandas, "amplitude": 1.0})
    return regs


class TestCasoReal20261211(unittest.TestCase):
    """A primeira varredura no celular (P1, 11/12 à noite, dados reais): ruído de 5–9 kHz a −47 dBFS no microfone de
    cima, nenhum eco da banda audível acima dele e 18 a 26 ecos por disparo na de 16–20,5 kHz. A previsão saiu vazia
    nos cinco disparos (S18) e a porta da fusão, feita para a resolução da banda audível, partia os ecos (S19)."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.P = _carregar(cls.tmp.name)
        cls.V = cls.P.V
        cls.D = cls.V.modulo(cls.P, "disparos")
        cls.regs = disparos_reais()
        cls.pedido = {"tipo": "varredura", "sessao": "real", "pose": {"id": "P1"}, "altura_mesa": 0.75, "nulo": 0,
                      "c_m_s": 349.25, "modo": "rapido", "volume": 0.6, "t": 1797043490}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_escolher_principal(self):
        E = self.P.E
        banda, motivo = E.escolher_principal({"au": [], "us": [{}] * 20}, "au")
        self.assertEqual(banda, "us")
        self.assertIn("au achou 0", motivo)
        self.assertEqual(E.escolher_principal({"au": [{}] * 4, "us": [{}] * 20}, "au"), ("au", None))
        self.assertEqual(E.escolher_principal({"au": [], "us": []}, "au"), ("au", None))
        self.assertEqual(E.escolher_principal({"us": [{}] * 3}, "us"), ("us", None))

    def test_banda_audivel_sem_ecos_nao_zera_a_previsao(self):
        """S18: cada disparo prevê com a banda que tem ecos, e diz qual usou e por quê."""
        for reg in self.regs:
            out = self.V.individual(self.P, self.pedido, reg)
            linha = self.V.resumo(out)
            self.assertEqual(linha["banda"], "us", reg["id"])
            self.assertRegex(out["banda_motivo"], r"au achou [01] eco")  # o 6º disparo achou 1 na audível
            self.assertIsNotNone(out["teto"], reg["id"])
            self.assertNotIn("aviso", linha)

    def test_sem_eco_em_banda_nenhuma_diz_isso(self):
        reg = dict(self.regs[0], bandas={"au": [], "us": []})
        linha = self.V.resumo(self.V.individual(self.P, self.pedido, reg))
        self.assertIsNone(linha["teto_m"])
        self.assertIn("nenhum eco", linha["aviso"])

    def test_calibracao_diz_que_a_audivel_nao_da_geometria(self):
        cal = self.V.resumir_calibracao(self.P, self.pedido, None, self.regs)
        self.assertEqual(cal["banda_principal"]["banda"], "us")
        self.assertIn("nenhum eco", cal["bandas"]["au"]["ecos"])
        self.assertEqual(cal["bandas"]["au"]["ecos_por_disparo"], 0)
        self.assertNotIn("ecos", cal["bandas"]["us"])

    def test_porta_da_fusao_segue_a_resolucao_da_banda(self):
        """S19: na banda de 16–20,5 kHz (resolução c/2B ≈ 3,9 cm) o mesmo eco variou 1,5–4 cm entre disparos; com a
        porta da audível (1,5–3 cm) o eco do teto se partia em quatro trilhas e sumia da fusão."""
        V, P, D = self.V, self.P, self.D
        au, us = V.porta_da_banda(P, D, "au", 349.25), V.porta_da_banda(P, D, "us", 349.25)
        self.assertAlmostEqual(au["porta_m"], D.PORTA_M)  # a audível fica como no simulador
        self.assertAlmostEqual(au["porta_max_m"], D.PORTA_MAX_M)
        self.assertAlmostEqual(au["sigma_r"], D.SIGMA_R)
        self.assertGreater(us["porta_max_m"], 0.04)
        acu = V.acumulado(P, D, self.pedido, self.regs, self.tmp.name, com_movimento=False)
        teto = [e for e in acu["ecos_fundidos"] if abs(e["r"] - 1.83) <= 0.03]
        self.assertTrue(teto, [e["r"] for e in acu["ecos_fundidos"]])
        self.assertGreaterEqual(teto[0]["apoio"], 4)
        self.assertAlmostEqual(acu["teto"]["r"], 1.83, delta=0.03)
        self.assertGreaterEqual(len(acu["ecos_fundidos"]), 8)
        atras = [p for p in acu["paredes"] if p.get("distancia_m") and abs(p["distancia_m"] - 2.51) <= 0.03]
        self.assertTrue(atras and atras[0]["kappa"] < -0.9, acu["paredes"])  # a parede de trás, eco direto

    def test_refazer_gravar_salva_a_p1_real(self):
        """O caminho usado no celular: a P1 gravada com previsões vazias é refeita sem som novo e a sessão passa a
        ter a P1, com a próxima posição a pedir ao dono."""
        V, P = self.V, self.P
        pasta = V.pasta_pose(P, "real", "P1")
        os.makedirs(pasta, exist_ok=True)
        V.gravar_json(os.path.join(pasta, "pedido.json"), self.pedido)
        for reg in disparos_reais(so_validos=False):
            V.gravar_json(os.path.join(pasta, f"disparo-{reg['id']}.json"), reg)
        vazio = {"teto": None, "paredes": [], "medidas": {}, "objetos": [], "pessoas": {}}
        ids = [r["id"] for r in self.regs]
        V.gravar_json(os.path.join(pasta, "estados.json"),
                      {"individuais": [vazio] * 5, "acumulados": [vazio] * 5, "acumulados_media": [vazio] * 5,
                       "ids": ids})
        r = V.refazer(P, {"sessao": "real", "gravar": True})
        rel = r["regravado"]["relatorio"]
        self.assertAlmostEqual(rel["tabela"][-1]["acumulado"]["teto_m"], 1.83, delta=0.03)
        self.assertEqual(rel["tabela"][-1]["acumulado"]["banda"], "us")
        sess = V.ler_json(os.path.join(os.path.dirname(pasta), "sessao.json"))
        self.assertNotIn("erro", sess, sess)
        self.assertEqual([p["id"] for p in sess["poses_medidas"]], ["P1"])
        prox = (sess.get("resultado") or {}).get("proxima_posicao")
        self.assertTrue(prox and prox.get("instrucao"), sess.get("resultado"))
        # S21: o candidato de 1,83 m fica "teto ou parede" (o alto-falante de cima não decide) e a P2 anda de lado
        teto = sess["resultado"]["teto"]
        self.assertIsNone(teto["acima_da_mesa_m"])
        self.assertAlmostEqual(teto["pendente"]["candidato_m"], 1.83, delta=0.01)
        self.assertIn("teto ou parede", [a["tipo"] for a in sess["resultado"]["ambiguidades"]])
        self.assertEqual((prox["x"], prox["y"], prox["giro_graus"]), (0.25, 0.0, 0.0))
        self.assertIn("pode ser o teto ou uma parede", V.resumo_sessao(sess)["teto_nota"])


if __name__ == "__main__":
    unittest.main()
