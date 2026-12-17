#!/usr/bin/env python3
"""Letreiro com hierarquia: linhas de tamanhos diferentes, encaixadas com entrelinha negativa.

O conceito (não o arquivo) de um logo de série em 3 linhas: linha 1 média, linha 2 menor e recuada, linha 3 GRANDE;
cada linha desce até quase encostar na de cima (folga mínima medida nas máscaras), de modo que as ascendentes entram
no vão da linha anterior. Depois da LUT, o letreiro leva borda escura fina e brilho leve (cor.compor_letreiro) e
ocupa ~70–80% da largura do quadro.

Uso:
  python3 letreiro.py diagramar --fonte minha.ttf --linhas "linha um|linha dois|linha tres" \
      [--escalas 1,0.78,1.72] [--recuos 0,auto,0] [--folga 0.10] [--saida letreiro.png] [--largura-quadro 1080]
A fonte é sua (licença livre ou desenhada no projeto); nunca o arquivo da fonte do logo de referência.
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import Image, dilatar, gravar_imagem, responder  # noqa: E402

PX = 200   # corpo de referência para medir


def colide(fixa, movel, ox, oy):
    """Há interseção entre `fixa` (origem 0,0) e `movel` deslocada por (ox, oy) px (y para baixo)?"""
    X0, Y0 = min(0, ox), min(0, oy)
    H = max(fixa.shape[0], oy + movel.shape[0]) - Y0
    W = max(fixa.shape[1], ox + movel.shape[1]) - X0
    A = np.zeros((H, W), bool)
    A[-Y0:-Y0 + fixa.shape[0], -X0:-X0 + fixa.shape[1]] = fixa
    return bool((A[oy - Y0:oy - Y0 + movel.shape[0], ox - X0:ox - X0 + movel.shape[1]] & movel).any())


def encaixar(mascaras, folga_px=10, recuos=None, passo=2, recuo_max=None):
    """mascaras: lista de (mascara bool, base_px) — base = linha de base em px a partir do topo da máscara.

    Devolve [(x_px, base_px)] de cada linha (y para baixo), a 1ª em (0, 0). recuos[i] None = procura o recuo
    (0 .. recuo_max px) que deixa o encaixe mais apertado.
    """
    recuos = recuos or [0] * len(mascaras)
    pos = [(0, 0)]
    for i in range(1, len(mascaras)):
        m_ant, base_ant = mascaras[i - 1]
        x_ant, b_ant = pos[i - 1]
        m, base = mascaras[i]
        dil = dilatar(m_ant, max(1, int(folga_px)))
        lim = recuo_max if recuo_max is not None else m_ant.shape[1] // 2
        cands = [int(recuos[i])] if recuos[i] is not None else list(range(0, int(lim) + 1, max(passo * 4, 1)))
        melhor = None
        for x in cands:
            b = b_ant + 1
            while True:
                oy = (b - base) - (b_ant - base_ant)
                if not colide(dil, m, x - x_ant, oy):
                    break
                b += passo
            if melhor is None or b < melhor[1]:
                melhor = (x, b)
        pos.append(melhor)
    return pos


def mascara_texto(texto, fonte, corpo):
    from PIL import ImageDraw, ImageFont  # type: ignore
    f = ImageFont.truetype(fonte, int(corpo))
    asc, desc = f.getmetrics()
    w = int(f.getlength(texto)) + 4
    im = Image.new("L", (w, asc + desc), 0)
    ImageDraw.Draw(im).text((0, 0), texto, font=f, fill=255)
    return np.asarray(im) > 100, asc


def diagramar(linhas, fonte, escalas=(1.0, 0.78, 1.72), recuos=(0, None, 0), folga=0.10):
    if Image is None:
        raise RuntimeError("precisa do Pillow para desenhar o texto")
    ms = [mascara_texto(t, fonte, PX * e) for t, e in zip(linhas, escalas)]
    pos = encaixar(ms, folga * PX / 2, list(recuos))
    W = max(x + m.shape[1] for (x, _), (m, _) in zip(pos, ms)) + 8
    topo = -min(b - base for (_, b), (_, base) in zip(pos, ms))
    H = max(b - base + m.shape[0] for (_, b), (m, base) in zip(pos, ms)) + topo + 8
    out = np.zeros((H, W), bool)
    for (x, b), (m, base) in zip(pos, ms):
        y = b - base + topo
        out[y:y + m.shape[0], x:x + m.shape[1]] |= m
    ys, xs = np.nonzero(out)
    out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return out, [{"texto": t, "x": int(x), "base": int(b), "escala": e} for t, (x, b), e in zip(linhas, pos, escalas)]


def largura_no_quadro(mascara, largura_quadro, fracao=0.75):
    """Fator de escala para o letreiro ocupar `fracao` da largura do quadro (aprovado: 0,70–0,80)."""
    return fracao * largura_quadro / max(mascara.shape[1], 1)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    d = sub.add_parser("diagramar")
    d.add_argument("--fonte", required=True)
    d.add_argument("--linhas", required=True, help="linhas separadas por |")
    d.add_argument("--escalas", default="1,0.78,1.72")
    d.add_argument("--recuos", default="0,auto,0")
    d.add_argument("--folga", type=float, default=0.10)
    d.add_argument("--saida")
    d.add_argument("--largura-quadro", type=int, default=1080)
    a = ap.parse_args(argv)
    try:
        linhas = a.linhas.split("|")
        esc = [float(v) for v in a.escalas.split(",")][: len(linhas)]
        rec = [None if v.strip() == "auto" else int(float(v)) for v in a.recuos.split(",")][: len(linhas)]
        m, info = diagramar(linhas, a.fonte, esc, rec, a.folga)
        if a.saida:
            gravar_imagem(a.saida, m.astype(np.float32))
        responder({"linhas": info, "tamanho": [m.shape[1], m.shape[0]],
                   "escala_para_75pct": round(largura_no_quadro(m, a.largura_quadro), 4), "saida": a.saida})
    except (ValueError, OSError, RuntimeError) as e:
        responder({"erro": str(e)}, 1)


if __name__ == "__main__":
    main()
