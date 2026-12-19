"""Decisões locais com dados fictícios. Nenhuma chamada externa."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from ferramentas.provisionar import decidir

SCRIPT = Path(__file__).resolve().parents[1] / "ferramentas" / "provisionar.py"
BASE = dict(projeto_autorizado=True, necessario=True, gratuito_confirmado=True,
            exige_cartao=False, cobranca_possivel=False, impedimento=False,
            estado="sem_conta", canal_protegido=True)


class Provisionar(unittest.TestCase):
    def acao(self, **mudancas):
        return decidir({**BASE, **mudancas})

    def test_cadastro(self):
        self.assertEqual(self.acao(), "cadastrar")
        self.assertEqual(self.acao(necessario=False), "dispensar")
        self.assertEqual(self.acao(projeto_autorizado=False), "pausar")

    def test_custo(self):
        for campo in ("gratuito_confirmado", "exige_cartao", "cobranca_possivel"):
            for estado in ("sem_conta", "aguarda_email", "sem_chave", "configurado"):
                self.assertEqual(self.acao(estado=estado, **{campo: not BASE[campo]}), "pausar")

    def test_indefinido(self):
        for campo in BASE:
            self.assertEqual(decidir({k: v for k, v in BASE.items() if k != campo}), "pausar")
        for valor in ("false", 0, 1, None, [], {}):
            self.assertEqual(self.acao(cobranca_possivel=valor), "pausar")
            self.assertEqual(self.acao(estado=valor), "pausar")
        self.assertEqual(self.acao(estado="ignorado"), "pausar")

    def test_email(self):
        etapa = dict(estado="aguarda_email")
        self.assertEqual(self.acao(**etapa), "pausar")
        self.assertEqual(self.acao(**etapa, email="pendente"), "consultar_gmail")
        self.assertEqual(self.acao(**etapa, email="cadastro_validado"), "confirmar_cadastro")
        for caso in ("login", "recuperacao", "mfa", "ambiguo", "expirado", "outra_conta"):
            self.assertEqual(self.acao(**etapa, email=caso), "pausar")

    def test_retomada(self):
        for estado, acao in [("incerto", "consultar_estado"), ("conta_ativa", "preparar_recurso"),
                             ("sem_chave", "criar_e_guardar"), ("chave_existente", "vincular"),
                             ("configurado", "testar"), ("testado", "entregar")]:
            self.assertEqual(self.acao(estado=estado), acao)
        self.assertEqual(self.acao(estado="sem_chave", email="cadastro_validado"), "pausar")

    def test_bloqueio(self):
        for estado in ("sem_conta", "sem_chave", "chave_existente", "aguarda_email"):
            self.assertEqual(self.acao(estado=estado, canal_protegido=False), "pausar")
            self.assertEqual(self.acao(estado=estado, impedimento=True), "pausar")

    def test_cli(self):
        for entrada, codigo, resposta in [(json.dumps(BASE), 0, "cadastrar"), ("{", 2, "pausar"),
                                          ('{"extra":"valor-ficticio"}', 2, "pausar"),
                                          (json.dumps(BASE)[:-1]+',"exige_cartao":false}', 2, "pausar")]:
            p = subprocess.run([sys.executable, SCRIPT], input=entrada, capture_output=True,
                               text=True, timeout=5)
            self.assertEqual((p.returncode, p.stdout.strip(), p.stderr), (codigo, resposta, ""))

    def test_integracao_com_claude(self):
        raiz = SCRIPT.parents[1]
        guia = "docs/provisionamento.md"
        for arquivo in ("CLAUDE.md", ".claude/hooks/godmode-tracker.js"):
            self.assertIn(guia, (raiz / arquivo).read_text(encoding="utf-8"))
        doc = (raiz / guia).read_text(encoding="utf-8")
        exemplo = doc.split("<<'JSON'\n", 1)[1].split("\nJSON", 1)[0]
        self.assertEqual(decidir(json.loads(exemplo)), "cadastrar")
