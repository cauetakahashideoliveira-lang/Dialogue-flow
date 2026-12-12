"""Medidor de tokens das sessões do Claude Code (ferramentas/medir_tokens.py)."""
from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("medir_tokens", RAIZ / "ferramentas" / "medir_tokens.py")
medir_tokens = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(medir_tokens)


def _assistente(rid, leitura, escrita=0, saida=10, ferramenta=None, lateral=False):
    conteudo = [{"type": "text", "text": "ok"}]
    if ferramenta:
        conteudo.append({"type": "tool_use", "id": ferramenta[0], "name": ferramenta[1], "input": {}})
    return {"type": "assistant", "requestId": rid, "isSidechain": lateral, "message": {
        "id": "msg_" + rid, "model": "claude-opus-5-5", "content": conteudo,
        "usage": {"input_tokens": 2, "cache_read_input_tokens": leitura,
                  "cache_creation_input_tokens": escrita,
                  "cache_creation": {"ephemeral_1h_input_tokens": escrita}, "output_tokens": saida}}}


def _resultado(id_uso, texto):
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": id_uso, "content": texto}]}}


class TestMedirTokens(unittest.TestCase):
    def _sessao(self, eventos):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        caminho = Path(pasta.name) / "s.jsonl"
        caminho.write_text("\n".join(json.dumps(e) for e in eventos) + "\nlinha quebrada\n", encoding="utf-8")
        return caminho

    def test_conta_cada_chamada_uma_vez_e_o_peso_de_reler_resultados(self):
        caminho = self._sessao([
            _assistente("r1", 1000, escrita=500, ferramenta=("t1", "Bash")),
            # O Claude Code grava um bloco por linha: a mesma chamada aparece de novo.
            _assistente("r1", 1000, escrita=500),
            _resultado("t1", "x" * 3500),  # ~1000 tokens
            _assistente("r2", 2500),
            _assistente("r3", 2600),
            {"type": "system", "subtype": "compact_boundary"},
            _assistente("r4", 800),  # depois da compactação o resultado já não é relido
            _assistente("r5", 900, lateral=True),  # subagente: conta à parte
        ])
        r = medir_tokens.analisar(caminho)
        self.assertEqual(r["chamadas"], 5)
        self.assertEqual(r["chamadas_principais"], 4)
        self.assertEqual(r["chamadas_subagentes"], 1)
        self.assertEqual(r["compactacoes"], 1)
        self.assertEqual(r["tokens"]["leitura_cache"], 1000 + 2500 + 2600 + 800 + 900)
        self.assertEqual(r["tokens"]["escrita_1h"], 500)
        self.assertEqual(r["contexto"]["primeira_chamada"], 1502)
        self.assertIsNone(r["custo_usd_registrado"])
        self.assertFalse(r["totais_registrados"])
        self.assertAlmostEqual(sum(r["parcela_do_custo"].values()), 1.0, places=2)
        bash = r["por_ferramenta"]["Bash"]
        self.assertEqual(bash["vezes"], 1)
        self.assertEqual(r["maiores_resultados"][0]["relido"], 2)  # r2 e r3, não r4 nem r5
        self.assertEqual(bash["peso_tokens"], 2000)

    def test_totais_registrados_pelo_claude_code_valem_mais_que_a_transcricao(self):
        # A compactação e os classificadores também releem o contexto, mas não ficam na transcrição.
        caminho = self._sessao([
            _assistente("r1", 1000),
            {"type": "cost-state", "totalCostUSD": 2.0, "modelUsage": {
                "claude-opus-5-5": {"inputTokens": 5, "cacheReadInputTokens": 9000,
                                    "cacheCreationEphemeral1hInputTokens": 100, "outputTokens": 300,
                                    "thinkingTokens": 200},
                "claude-haiku-5-5": {"inputTokens": 50, "outputTokens": 10}}},
        ])
        r = medir_tokens.analisar(caminho)
        self.assertTrue(r["totais_registrados"])
        self.assertEqual(r["custo_usd_registrado"], 2.0)
        self.assertEqual(r["tokens"]["leitura_cache"], 9000)
        self.assertEqual(r["tokens"]["entrada"], 55)
        self.assertEqual(r["tokens"]["saida"], 310)
        self.assertEqual(r["tokens"]["pensamento"], 200)
        self.assertEqual(r["chamadas"], 1)  # as chamadas continuam vindo da transcrição

    def test_transcricao_de_subagente_tem_contexto_e_peso(self):
        # No arquivo do subagente todas as chamadas são laterais; antes o contexto saía 0.
        caminho = self._sessao([
            _assistente("r1", 0, escrita=4000, ferramenta=("t1", "WebFetch"), lateral=True),
            _resultado("t1", "y" * 7000),
            _assistente("r2", 4000, escrita=2000, lateral=True),
        ])
        r = medir_tokens.analisar(caminho)
        self.assertTrue(r["transcricao_de_subagente"])
        self.assertEqual(r["chamadas_subagentes"], 2)
        self.assertEqual(r["contexto"]["primeira_chamada"], 4002)
        self.assertEqual(r["por_ferramenta"]["WebFetch"]["peso_tokens"], 2000)

    def test_parcelas_usam_o_preco_real_do_modelo(self):
        # A leitura de cache do Opus 5.5 custa US$ 0,20 por milhão (5% da entrada), não 10%:
        # com a proporção fixa a releitura saía 65% do custo desta sessão; com o preço, 48%.
        caminho = self._sessao([
            _assistente("r1", 1000),
            {"type": "cost-state", "totalCostUSD": 12.0268, "modelUsage": {"claude-opus-5-5": {
                "inputTokens": 9381, "cacheReadInputTokens": 29144383,
                "cacheCreationEphemeral1hInputTokens": 306028, "outputTokens": 185610}}},
        ])
        r = medir_tokens.analisar(caminho)
        self.assertAlmostEqual(r["custo_usd_calculado"], 12.0268, places=2)
        self.assertAlmostEqual(r["parcela_do_custo"]["leitura_cache"], 0.485, places=2)
        self.assertAlmostEqual(r["parcela_do_custo"]["saida"], 0.309, places=2)

    def test_modelo_sem_preco_conhecido_usa_proporcoes(self):
        caminho = self._sessao([
            {"type": "cost-state", "totalCostUSD": 1.0, "modelUsage": {"modelo-futuro": {
                "inputTokens": 1000, "cacheReadInputTokens": 10000, "outputTokens": 100}}},
            _assistente("r1", 10),
        ])
        r = medir_tokens.analisar(caminho)
        self.assertIsNone(r["custo_usd_calculado"])
        self.assertAlmostEqual(r["parcela_do_custo"]["leitura_cache"], 1000 / 2500, places=3)

    def test_linha_de_comando_resume_e_aceita_pasta(self):
        caminho = self._sessao([_assistente("r1", 100, ferramenta=("t1", "Read")),
                                _resultado("t1", "abc"), _assistente("r2", 200)])
        saida = io.StringIO()
        with redirect_stdout(saida):
            medir_tokens.main([str(caminho.parent)])
        self.assertIn("chamadas: 2", saida.getvalue())
        self.assertIn("Read: 1x", saida.getvalue())
        saida = io.StringIO()
        with redirect_stdout(saida):
            medir_tokens.main([str(caminho), "--json"])
        self.assertEqual(json.loads(saida.getvalue())[0]["chamadas"], 2)


if __name__ == "__main__":
    unittest.main()
