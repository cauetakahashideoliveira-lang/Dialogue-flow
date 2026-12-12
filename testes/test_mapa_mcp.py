"""Contrato entre a conversa, o catálogo versionado e o Graphify instalado no telefone."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "controle-ir"), str(RAIZ / "pc"), str(RAIZ / "ferramentas")]

from controle_ir import ambiente_missao, mcp
from controle_ir.emissor import EmissorSimulado
from controle_ir.servico import Servico
from agente_pc.ferramentas import DEFINICOES


class TestMapaMCP(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.s = Servico(pasta.name, EmissorSimulado())
        self.m = mcp.ServidorMCP(self.s)
        self.s.exec.politica.armar()

    def test_instrucoes_curtas_incluem_ativas_e_ponte(self):
        texto = self.m.instrucoes()[:4096]
        for c in self.s.reg.ativas():
            self.assertIn(c["nome"], texto)
        for trecho in ("pc_consultar", "executar_capacidade", "capacidades", "Central", "autorizar só com o código"):
            self.assertIn(trecho, texto)
        extras = [{"nome": f"nova_{n}", "descricao": "..." } for n in range(150)]
        with mock.patch.object(self.s.reg, "ativas", return_value=extras):
            texto = self.m.instrucoes()[:4096]
            self.assertIn("150", texto)
            self.assertIn("autorizar só com o código", texto)

    def test_lista_filtrada_sem_abrir_codigo(self):
        todas = self.s.capacidades()["capacidades"]
        self.assertGreater(len(todas), 0)
        with mock.patch.object(self.s.reg, "ver", side_effect=AssertionError("leitura de código")):
            for c in todas:
                r = self.m.chamar("capacidades", {"nome": c["nome"]})
                self.assertEqual(r["structuredContent"]["capacidades"], [c])
            self.assertTrue(self.m.chamar("capacidades", {"nome": "inexistente"})["isError"])

    def test_mapa_respeita_a_politica_e_so_oferece_ativas(self):
        caps = self.s.reg.listar() + [{"nome":"pendente", "estado":"aguardando_aprovacao"}]
        with mock.patch.object(self.s.reg, "listar", return_value=caps):
            r = self.m.chamar("capacidades", {"acao": "mapa"})
            self.assertFalse(r["isError"])
            itens = r["structuredContent"]["capacidades"]
            nomes = {f["name"] for f in self.m.ferramentas() if f["name"].startswith("cap_")}
            self.assertEqual({i["ferramenta"] for i in itens}, nomes)
            self.assertFalse(any("notas" in i or "entrada" in i for i in itens))
        self.s.exec.politica.desarmar()
        self.assertTrue(self.m.chamar("capacidades", {"acao":"mapa"})["isError"])

    def test_mapa_do_graphify_e_da_missao(self):
        import mapa_mcp
        mapa_mcp.verificar()
        grafo = json.loads((RAIZ / "controle-ir/conhecimento/graph.json").read_text())
        nomes = {x["name"] for x in self.m.ferramentas() + DEFINICOES}
        self.assertEqual({n["label"] for n in grafo["nodes"] if n.get("tipo") == "ferramenta_mcp"}, nomes)
        for ferramenta in ["cap_sala", "cap_modos", "cap_ps4", "cap_bluetooth", "cap_tela", "controlar"]:
            ctx = ambiente_missao.contexto(self.m, "como usar " + ferramenta)
            self.assertTrue(any(ferramenta in rel for rel in ctx["relacoes_do_grafo"]), ferramenta)
