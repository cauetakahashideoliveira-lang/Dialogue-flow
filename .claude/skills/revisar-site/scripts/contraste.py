#!/usr/bin/env python3
"""Proporção de contraste entre duas cores (WCAG 2.1).

Uso:
  python3 .claude/skills/revisar-site/scripts/contraste.py COR [COR ...] [--fundo #FFFFFF]

Cada COR é #RRGGBB ou RRGGBB. Mostra a proporção de cada cor sobre o fundo (padrão: branco) e se passa em texto
normal (4,5:1) e em texto grande ou ícone (3:1). Fonte: https://www.w3.org/TR/WCAG21/#contrast-minimum
"""
from __future__ import annotations

import argparse
import re
import sys


def luminancia(cor: str) -> float:
    h = cor.lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError(f"cor inválida: {cor} (use #RRGGBB)")
    canais = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        canais.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = canais
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def proporcao(a: str, b: str) -> float:
    la, lb = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cores", nargs="+")
    ap.add_argument("--fundo", default="#FFFFFF")
    a = ap.parse_args(argv)
    try:
        for cor in a.cores:
            p = proporcao(cor, a.fundo)
            texto = "passa" if p >= 4.5 else "não passa"
            grande = "passa" if p >= 3 else "não passa"
            print(f"{cor.upper()} sobre {a.fundo.upper()}: {p:.1f}:1 · texto normal {texto} · texto grande {grande}"
                  .replace(".", ",", 1))
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
