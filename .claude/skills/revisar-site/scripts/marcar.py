#!/usr/bin/env python3
"""Marca uma captura com contorno vermelho, sem mexer no original.

Uso:
  python3 .claude/skills/revisar-site/scripts/marcar.py ORIGEM SAIDA --caixa X1,Y1,X2,Y2 [--caixa ...]
      [--recorte X1,Y1,X2,Y2] [--ocultar X1,Y1,X2,Y2 ...] [--largura-max PX] [--espessura 3] [--raio 6]

- O original sem marca fica em provas-originais/; SAIDA (em img/) não pode ser o mesmo arquivo.
- --recorte vem primeiro; as coordenadas de --caixa e --ocultar são as da imagem já recortada.
- Cor única do relatório: vermelho (225, 29, 46). A marca só contorna o problema: nada da captura é apagado ou
  redesenhado. --ocultar cobre de cinza só dado pessoal que não é o problema (nome de quem avaliou, conta logada no
  navegador); a legenda diz "dado pessoal ocultado".
- --largura-max reduz a imagem no fim, mantendo a proporção. A saída .png fica em PNG; as outras, em JPEG.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

VERMELHO = (225, 29, 46)
CINZA = (128, 128, 128)


def caixa(texto: str) -> tuple[int, int, int, int]:
    partes = [int(round(float(x))) for x in texto.split(",")]
    if len(partes) != 4 or partes[0] >= partes[2] or partes[1] >= partes[3]:
        raise argparse.ArgumentTypeError(f"caixa inválida: {texto} (use X1,Y1,X2,Y2 com X1<X2 e Y1<Y2)")
    return partes[0], partes[1], partes[2], partes[3]


def marcar(im: Image.Image, caixas, ocultar=(), recorte=None, espessura: int = 3, raio: int = 6,
           largura_max: int | None = None) -> Image.Image:
    im = im.convert("RGB")
    if recorte:
        im = im.crop(recorte)
    d = ImageDraw.Draw(im)
    for c in ocultar:
        d.rectangle(c, fill=CINZA)
    for c in caixas:
        d.rounded_rectangle(c, radius=raio, outline=VERMELHO, width=espessura)
    if largura_max and im.width > largura_max:
        im = im.resize((largura_max, round(im.height * largura_max / im.width)), Image.LANCZOS)
    return im


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("origem")
    ap.add_argument("saida")
    ap.add_argument("--caixa", type=caixa, action="append", default=[])
    ap.add_argument("--recorte", type=caixa)
    ap.add_argument("--ocultar", type=caixa, action="append", default=[])
    ap.add_argument("--espessura", type=int, default=3)
    ap.add_argument("--raio", type=int, default=6)
    ap.add_argument("--largura-max", type=int)
    a = ap.parse_args(argv)
    origem, saida = Path(a.origem), Path(a.saida)
    if origem.resolve() == saida.resolve():
        print("A saída não pode ser o original: o original sem marca é a prova.", file=sys.stderr)
        return 2
    if not a.caixa and not a.recorte:
        print("Nada a fazer: passe ao menos uma --caixa ou um --recorte.", file=sys.stderr)
        return 2
    im = marcar(Image.open(origem), a.caixa, a.ocultar, a.recorte, a.espessura, a.raio, a.largura_max)
    saida.parent.mkdir(parents=True, exist_ok=True)
    if saida.suffix.lower() == ".png":
        im.save(saida, optimize=True)
    else:
        im.save(saida, quality=88, optimize=True, progressive=True)
    print(f"{saida} ({im.width}x{im.height}) a partir de {origem}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
