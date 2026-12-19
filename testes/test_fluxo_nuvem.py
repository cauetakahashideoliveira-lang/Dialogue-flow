"""Regressões de sessão em ambiente isolado, sem instalar pacotes ou usar a rede."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOKS = Path(__file__).resolve().parents[1] / ".claude" / "hooks"


class FluxoNuvem(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.home = Path(pasta.name)
        self.env = dict(HOME=pasta.name, CLAUDE_CONFIG_DIR=pasta.name,
                        CLAUDE_CODE_REMOTE="true", PATH=pasta.name,
                        CLAUDE_ENV_FILE=str(self.home / "env"))
        for nome in ("uv", "python3"):
            arquivo = self.home / nome
            arquivo.write_text('#!/bin/sh\necho "$@" >> "$HOME/log"\nexit 1\n')
            arquivo.chmod(0o700)
        (self.home / "grep").symlink_to(shutil.which("grep"))

    def iniciar(self, *args):
        return subprocess.run([shutil.which("bash"), HOOKS / "session-start.sh", *args],
                              env=self.env, capture_output=True, timeout=5)

    def test_inicio_sem_rede(self):
        for _ in range(2):
            self.assertEqual(self.iniciar().returncode, 0)
        self.assertFalse((self.home / "log").exists())
        self.assertEqual((self.home / "env").read_text().count(".local/bin"), 1)

    def test_local_intacto(self):
        self.env["CLAUDE_CODE_REMOTE"] = "false"
        self.assertEqual(self.iniciar().returncode, 0)
        self.assertFalse((self.home / "env").exists())
        self.assertFalse((self.home / "log").exists())

    def test_teste_independe_do_grafo(self):
        self.assertNotEqual(self.iniciar("--preparar", "testes").returncode, 0)
        log = (self.home / "log").read_text()
        self.assertIn("numpy", log)
        self.assertNotIn("graphify", log)
        self.assertNotIn("--break-system-packages", log)

    def test_grafo_disponivel(self):
        (self.home / "graphify").symlink_to("/bin/true")
        self.assertEqual(self.iniciar("--preparar", "grafo").returncode, 0)
        self.assertFalse((self.home / "log").exists())

    def turno(self, prompt):
        if not shutil.which("node"):
            self.skipTest("Node necessário para o hook")
        saida = subprocess.run([shutil.which("node"), HOOKS / "godmode-tracker.js"],
                               input=json.dumps({"prompt": prompt}), text=True, env=self.env,
                               capture_output=True, check=True, timeout=5).stdout
        if saida:
            self.assertIn("GODMODE ACTIVE", json.loads(saida)["hookSpecificOutput"]["additionalContext"])
        return bool(saida)

    def test_mencao(self):
        for texto in ("O que é god mode?", "Explique godmode on", "/god-mode", "godmode on é o padrão?"):
            self.assertFalse(self.turno(texto), texto)

    def test_persistencia(self):
        self.assertTrue(self.turno("/godmode"))
        self.assertTrue(self.turno("Como funciona godmode off?"))
        self.assertTrue(self.turno("continue"))
        self.assertFalse(self.turno("god mode off"))
        self.assertFalse(self.turno("continue"))

    def test_portugues(self):
        self.assertTrue(self.turno("ativar godmode"))
        self.assertFalse(self.turno("desativar godmode"))

    def test_link(self):
        alvo = self.home / "alvo"
        alvo.write_text("original")
        (self.home / ".godmode-active").symlink_to(alvo)
        self.assertFalse(self.turno("godmode on"))
        self.assertEqual(alvo.read_text(), "original")
