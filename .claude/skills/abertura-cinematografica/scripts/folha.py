#!/usr/bin/env python3
"""Folhas de conferência: o filme inteiro visto em quadros, com o tempo carimbado.

Nenhuma rodada vai ao dono sem folha aberta e olhada por você (bordas, rosto cortado, quadro vazio na travessia,
desfoque, letreiro). Três tipos:
  - contato: um quadro a cada `passo` segundos (0,25 s pega tudo o que dura mais que uma batida);
  - momentos: quadros em tempos escolhidos (cortes, título, emendas), com rótulo;
  - comparacao: imagens lado a lado com título (referência | nossa | sobre o quadro final; antes | depois).

Uso (JSON sai no stdout):
  python3 folha.py contato --video filme.mp4 --saida pasta/ [--passo 0.25] [--por-folha 24] [--colunas 6]
  python3 folha.py momentos --video filme.mp4 --tempos 0.5,2.3,10.4 --saida momentos.jpg
  python3 folha.py comparacao --imagens a.png,b.png,c.png --titulos "ref,nossa,no filme" --saida comp.jpg
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import Image, cv2, gravar_imagem, ler_imagem, redimensionar, responder  # noqa: E402


def tempos(duracao, passo=0.25, inicio=0.0):
    """Tempos de amostragem (o primeiro em inicio + passo/2, para não cair no quadro preto do começo)."""
    if passo <= 0:
        raise ValueError("passo precisa ser positivo")
    n = int(np.floor((duracao - inicio) / passo + 1e-9))
    return [round(inicio + passo * (i + 0.5), 3) for i in range(max(n, 0))]


def rotular(q, texto, escala=1.0):
    """Carimba o texto no canto (fundo escuro), com OpenCV ou Pillow; sem nenhum dos dois, devolve sem rótulo."""
    q = np.ascontiguousarray(q.copy())
    if cv2 is not None:
        s = 0.5 * escala
        (w, h), _ = cv2.getTextSize(texto, cv2.FONT_HERSHEY_SIMPLEX, s, 1)
        cv2.rectangle(q, (2, 2), (8 + w, 8 + h + 4), (0, 0, 0), -1)
        cv2.putText(q, texto, (5, 5 + h), cv2.FONT_HERSHEY_SIMPLEX, s, (255, 230, 80), 1, cv2.LINE_AA)
        return q
    if Image is not None:
        from PIL import ImageDraw  # type: ignore
        im = Image.fromarray(q)
        d = ImageDraw.Draw(im)
        x0, y0, x1, y1 = d.textbbox((5, 4), texto)
        d.rectangle((2, 2, x1 + 3, y1 + 3), fill=(0, 0, 0))
        d.text((5, 4), texto, fill=(255, 230, 80))
        return np.asarray(im)
    return q


def montar(quadros, colunas=6, rotulos=None, margem=4, fundo=16):
    """Grade de quadros uint8 (mesmo tamanho) com margem; completa a última linha com fundo."""
    if not quadros:
        raise ValueError("sem quadros")
    h, w = quadros[0].shape[:2]
    qs = []
    for i, q in enumerate(quadros):
        q = np.asarray(q)
        if q.dtype != np.uint8:
            q = (np.clip(q, 0, 1) * 255 + 0.5).astype(np.uint8)
        if q.shape[:2] != (h, w):
            q = redimensionar(q, w, h)
        q = q[..., :3]
        if rotulos and i < len(rotulos) and rotulos[i]:
            q = rotular(q, str(rotulos[i]), max(w / 216, 0.6))
        qs.append(q)
    colunas = max(1, min(colunas, len(qs)))
    linhas = (len(qs) + colunas - 1) // colunas
    H = linhas * h + (linhas + 1) * margem
    W = colunas * w + (colunas + 1) * margem
    folha = np.full((H, W, 3), fundo, np.uint8)
    for i, q in enumerate(qs):
        r, c = divmod(i, colunas)
        y, x = margem + r * (h + margem), margem + c * (w + margem)
        folha[y:y + h, x:x + w] = q
    return folha


def sondar(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", video],
                         capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    return int(s["width"]), int(s["height"]), float(d["format"]["duration"])


def extrair(video, ts, largura=216):
    """Um quadro por tempo, já reduzido (ffmpeg com busca rápida por tempo)."""
    w, h, _ = sondar(video)
    alt = int(round(largura * h / w / 2)) * 2
    qs = []
    for t in ts:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                              "-vf", f"scale={largura}:{alt}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        if len(raw) < largura * alt * 3:
            qs.append(np.zeros((alt, largura, 3), np.uint8))
        else:
            qs.append(np.frombuffer(raw[: largura * alt * 3], np.uint8).reshape(alt, largura, 3))
    return qs


def contato(video, saida, passo=0.25, por_folha=24, colunas=6, largura=216):
    _, _, dur = sondar(video)
    ts = tempos(dur, passo)
    qs = extrair(video, ts, largura)
    os.makedirs(saida, exist_ok=True)
    base = os.path.splitext(os.path.basename(video))[0]
    arqs = []
    for k in range(0, len(qs), por_folha):
        arq = os.path.join(saida, f"folha-{base}-{k // por_folha + 1:02d}.jpg")
        gravar_imagem(arq, montar(qs[k:k + por_folha], colunas, [f"{t:.2f}s" for t in ts[k:k + por_folha]]), 88)
        arqs.append(arq)
    return {"folhas": arqs, "quadros": len(qs), "passo": passo, "duracao": round(dur, 3)}


def comparacao(imagens, titulos, altura=640):
    qs = []
    for arq in imagens:
        im = ler_imagem(arq)[..., :3]
        w = int(round(im.shape[1] * altura / im.shape[0]))
        qs.append((np.clip(redimensionar(im, w, altura), 0, 1) * 255).astype(np.uint8))
    larg = max(q.shape[1] for q in qs)
    qs = [np.pad(q, ((0, 0), (0, larg - q.shape[1]), (0, 0)), constant_values=16) for q in qs]
    return montar(qs, colunas=len(qs), rotulos=titulos)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    c = sub.add_parser("contato")
    c.add_argument("--video", required=True)
    c.add_argument("--saida", required=True)
    c.add_argument("--passo", type=float, default=0.25)
    c.add_argument("--por-folha", type=int, default=24)
    c.add_argument("--colunas", type=int, default=6)
    c.add_argument("--largura", type=int, default=216)
    m = sub.add_parser("momentos")
    m.add_argument("--video", required=True)
    m.add_argument("--tempos", required=True, help="lista separada por vírgula, em segundos")
    m.add_argument("--saida", required=True)
    m.add_argument("--colunas", type=int, default=4)
    m.add_argument("--largura", type=int, default=360)
    k = sub.add_parser("comparacao")
    k.add_argument("--imagens", required=True)
    k.add_argument("--titulos", default="")
    k.add_argument("--saida", required=True)
    a = ap.parse_args(argv)
    try:
        if a.acao == "contato":
            responder(contato(a.video, a.saida, a.passo, a.por_folha, a.colunas, a.largura))
        if a.acao == "momentos":
            ts = [float(x) for x in a.tempos.split(",") if x.strip()]
            gravar_imagem(a.saida, montar(extrair(a.video, ts, a.largura), a.colunas, [f"{t:.2f}s" for t in ts]), 90)
            responder({"folha": a.saida, "tempos": ts})
        ims = [x for x in a.imagens.split(",") if x]
        tit = [x for x in a.titulos.split(",")] if a.titulos else None
        gravar_imagem(a.saida, comparacao(ims, tit), 90)
        responder({"folha": a.saida, "imagens": len(ims)})
    except (ValueError, OSError, subprocess.CalledProcessError) as e:
        responder({"erro": str(e)}, 1)


if __name__ == "__main__":
    main()
