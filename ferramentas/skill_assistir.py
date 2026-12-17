#!/usr/bin/env python3
"""Gera dist/skill-assistir.zip: a skill /assistir portátil, com os scripts da capacidade midia dentro.

Sobe nas configurações de Skills do claude.ai e passa a valer em toda conversa e sessão da conta, não só neste
repositório. Com --verificar, confere se o zip existente bate com o código atual.
"""
from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILL = RAIZ / "ferramentas" / "skill-assistir" / "SKILL.md"
MIDIA = RAIZ / "controle-ir" / "capacidades" / "midia"
DESTINO = RAIZ / "dist" / "skill-assistir.zip"
DATA = (2026, 1, 1, 0, 0, 0)


def arquivos() -> list[tuple[str, bytes]]:
    itens = [("assistir/SKILL.md", SKILL.read_bytes())]
    for f in sorted(MIDIA.iterdir()):
        if f.is_file() and f.suffix in (".py", ".ps1", ".sh", ".json"):
            itens.append((f"assistir/scripts/{f.name}", f.read_bytes()))
    return itens


def montar() -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, dados in arquivos():
            info = zipfile.ZipInfo(nome, DATA)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, dados)
    return buf.getvalue()


def main(argv: list[str]) -> int:
    dados = montar()
    if "--verificar" in argv:
        if not DESTINO.exists() or DESTINO.read_bytes() != dados:
            print("dist/skill-assistir.zip desatualizado: rode python3 ferramentas/skill_assistir.py")
            return 1
        print("skill-assistir.zip OK")
        return 0
    DESTINO.parent.mkdir(exist_ok=True)
    DESTINO.write_bytes(dados)
    print(f"{DESTINO.relative_to(RAIZ)} ({len(dados) // 1024} KB, {len(arquivos())} arquivos)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
