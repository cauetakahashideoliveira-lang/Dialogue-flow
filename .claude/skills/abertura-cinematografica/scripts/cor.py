#!/usr/bin/env python3
"""Cor de filme: a cadeia de pós da abertura, na ordem que deu certo.

  balanço por set (luz linear) -> halação (ANTES da LUT) -> LUT .cube de película (negativo -> cópia)
  -> letreiro composto DEPOIS da LUT (branco limpo levemente quente, borda escura fina, brilho discreto)
  -> vinheta -> tremulação de exposição -> grão (por último, sorteado a cada quadro)
A trepidação de janela (gate weave) é um deslocamento sub-pixel da câmera: `gate_weave(t)` dá o (dx, dy).

A LUT é assada uma vez no PC com o spektrafilm (GPLv3, não vem neste repositório): ver
referencias/receita-cor.md. Aqui só se lê e aplica o .cube (trilinear, numpy puro).

Uso:
  python3 cor.py aplicar --entrada q.png --cube filme.cube --saida q-cor.png [--balanco 1.12,1,0.8] [--exposicao 0.05]
          [--medios 0.08] [--pretos 0.03] [--halacao 0.25] [--vinheta 0.55] [--grao 0.038] [--quadro 0]
  python3 cor.py identidade --saida id.cube [--n 17]      # LUT neutra para testar a cadeia
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import desfoque, dilatar, gravar_imagem, ler_imagem, linear_para_srgb, redimensionar, responder, \
    smoothstep, srgb_para_linear  # noqa: E402

LOOK = {"halacao": 0.25, "cor_halacao": [1.0, 0.45, 0.2], "vinheta": 0.55, "grao": 0.038, "tremulacao": 0.015,
        "trepidacao": 0.55, "cor_titulo": [1.0, 0.975, 0.93], "brilho_titulo": 0.08}


# ---------------------------------------------------------------------------------------------- LUT
def ler_cube(arq):
    """Lê um .cube 3D. Devolve (tabela[b, g, r, 3], dmin, dmax); no arquivo o R varia mais rápido."""
    n, vals = None, []
    dmin, dmax = np.zeros(3, np.float32), np.ones(3, np.float32)
    with open(arq, encoding="utf-8", errors="replace") as f:
        for ln in f:
            ln = ln.strip()
            if not ln or ln.startswith("#"):
                continue
            up = ln.upper()
            if up.startswith("LUT_3D_SIZE"):
                n = int(ln.split()[1])
            elif up.startswith("DOMAIN_MIN"):
                dmin = np.array(ln.split()[1:4], np.float32)
            elif up.startswith("DOMAIN_MAX"):
                dmax = np.array(ln.split()[1:4], np.float32)
            elif up[0].isalpha():
                continue
            else:
                vals.append([float(v) for v in ln.split()[:3]])
    if n is None or len(vals) != n ** 3:
        raise ValueError(f"{arq}: .cube 3D inválido ({len(vals)} valores para tamanho {n})")
    return np.array(vals, np.float32).reshape(n, n, n, 3), dmin, dmax


def escrever_cube(arq, tabela, titulo="LUT"):
    n = tabela.shape[0]
    with open(arq, "w", encoding="utf-8") as f:
        f.write(f'TITLE "{titulo}"\nLUT_3D_SIZE {n}\n')
        for c in tabela.reshape(-1, 3):
            f.write(f"{c[0]:.6f} {c[1]:.6f} {c[2]:.6f}\n")
    return arq


def cube_identidade(n=17):
    g = np.linspace(0, 1, n, dtype=np.float32)
    b, gg, r = np.meshgrid(g, g, g, indexing="ij")
    return np.stack([r, gg, b], -1)


def aplicar_cube(img, lut):
    """Interpolação trilinear. `lut` = saída de ler_cube (ou só a tabela, domínio 0..1)."""
    tab, dmin, dmax = lut if isinstance(lut, tuple) else (lut, np.zeros(3, np.float32), np.ones(3, np.float32))
    n = tab.shape[0]
    x = (np.clip(np.asarray(img, np.float32)[..., :3], dmin, dmax) - dmin) / (dmax - dmin) * (n - 1)
    i0 = np.minimum(np.floor(x).astype(np.int32), n - 2)
    f = x - i0
    r0, g0, b0 = i0[..., 0], i0[..., 1], i0[..., 2]
    fr, fg, fb = f[..., 0:1], f[..., 1:2], f[..., 2:3]
    out = 0
    for db, wb in ((0, 1 - fb), (1, fb)):
        for dg, wg in ((0, 1 - fg), (1, fg)):
            for dr, wr in ((0, 1 - fr), (1, fr)):
                out = out + tab[b0 + db, g0 + dg, r0 + dr] * (wb * wg * wr)
    return out.astype(np.float32)


# ---------------------------------------------------------------------------------------------- etapas
def balanco_set(rgb, balanco=None, exposicao=0.0, medios=0.0, pretos=0.0):
    """Casa a cor dos sets ANTES da LUT: ganhos RGB em luz linear (parede branca -> creme quente), exposição em EV,
    médios (gama) e pretos mais densos. Sem parâmetros, devolve a imagem igual."""
    rgb = np.asarray(rgb, np.float32)
    if balanco is None and abs(exposicao) < 1e-6 and abs(medios) < 1e-6 and pretos <= 0:
        return rgb
    lin = srgb_para_linear(np.clip(rgb, 0, 1)) * (2.0 ** exposicao)
    if balanco is not None:
        lin = lin * np.asarray(balanco, np.float32)
    out = linear_para_srgb(np.clip(lin, 0, 1))
    if abs(medios) > 1e-6:
        out = np.power(np.clip(out, 0, 1), 1.0 - medios)
    if pretos > 0:
        out = np.clip((out - pretos) / (1 - pretos), 0, 1)
    return out.astype(np.float32)


def halacao(img, forca=0.25, cor=(1.0, 0.45, 0.2)):
    """Brilho vermelho-alaranjado em volta das luzes (a luz atravessa a emulsão e volta): screen, antes da LUT."""
    H, W = img.shape[:2]
    k = min(W, H) / 1080.0
    p = redimensionar(img[..., :3], max(W // 4, 1), max(H // 4, 1))
    lum = 0.3 * p[..., 0] + 0.6 * p[..., 1] + 0.1 * p[..., 2]
    m = (smoothstep(0.62, 1.05, lum) * np.clip(lum, 0, 1.6)).astype(np.float32)
    h = 0.55 * desfoque(m, 4.0 * k) + 0.45 * desfoque(m, 16.0 * k)   # em 1/4 da resolução
    h = redimensionar(h, W, H)[..., None]
    glow = np.clip(h * np.asarray(cor, np.float32) * forca, 0, 1)
    return (1 - (1 - np.clip(img[..., :3], 0, 1)) * (1 - glow)).astype(np.float32)


def vinheta(H, W, forca=0.55):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx, ny = (xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)
    r = np.sqrt((nx * 0.85) ** 2 + (ny * 0.75) ** 2) if W > H else np.sqrt((nx * 0.95) ** 2 + (ny * 0.80) ** 2)
    return (1 - forca * smoothstep(0.35, 1.25, r)).astype(np.float32)[..., None]


def ruido_suave(semente, t, freq=1.0):
    """Ruído 1D contínuo em -1..1 (soma de senos com fases sorteadas): tremulação e gate weave sem saltos."""
    rng = np.random.default_rng(semente)
    fs = rng.uniform(0.6, 1.7, 4) * freq
    ph = rng.uniform(0, 2 * np.pi, 4)
    return float(np.sum(np.sin(2 * np.pi * fs * t + ph)) / 4 * 1.6)


def gate_weave(t, amp=0.55, W=1080, H=1920):
    """Trepidação de janela em px (sub-pixel, suave, com pequenos solavancos)."""
    a = amp * min(W, H) / 1080.0
    return (a * ruido_suave(11, t, 2.3) + 0.25 * a * ruido_suave(12, t * 7.1, 3.0),
            a * 0.8 * ruido_suave(21, t, 1.9) + 0.25 * a * ruido_suave(22, t * 6.3, 3.0))


def grao(img, quadro, forca=0.038, semente=7):
    """Grão por luminância (grosso nas sombras e médios, fino nas altas, preto esmagado fica preto), novo a cada quadro."""
    H, W = img.shape[:2]
    k = min(W, H) / 1080.0
    rng = np.random.default_rng(semente * 100003 + int(quadro))
    fino = desfoque(rng.standard_normal((H, W)).astype(np.float32), 0.55 * k) * 1.9
    grosso = desfoque(rng.standard_normal((max(H // 2, 1), max(W // 2, 1))).astype(np.float32), 0.75 * k) * 1.8
    grosso = redimensionar(grosso, W, H)
    lum = 0.3 * img[..., 0] + 0.6 * img[..., 1] + 0.1 * img[..., 2]
    wg = 1 - smoothstep(0.30, 0.80, lum)
    gm = fino * (1 - wg) + grosso * wg
    amp = forca * (0.35 + 2.4 * lum * (1 - lum)) * (1 - 0.65 * smoothstep(0.85, 1.0, lum))
    amp = amp * (1 - 0.7 * (1 - smoothstep(0.0, 0.06, lum)))
    return (img + (gm * amp)[..., None]).astype(np.float32)


def borda_letreiro(alfa, px=2.0, suave=1.2):
    """Contorno escuro fino e suave em volta do letreiro (alfa 0..1): dilata, suaviza e tira o miolo."""
    a = np.asarray(alfa, np.float32)
    dil = dilatar(a > 0.5, max(1, int(round(px)))).astype(np.float32)
    anel = np.clip(desfoque(np.maximum(dil, a), suave) - a, 0, 1)
    return anel


def compor_letreiro(img, alfa, cor=(1.0, 0.975, 0.93), borda_px=2.0, opac_borda=0.65, brilho=0.08):
    """Letreiro DEPOIS da LUT: a película não tinge o branco. Borda escura fina + brilho quente discreto."""
    H, W = img.shape[:2]
    a = np.clip(np.asarray(alfa, np.float32), 0, 1)
    anel = borda_letreiro(a, borda_px * min(W, H) / 1080.0) * opac_borda
    out = img * (1 - anel[..., None]) + np.array([0.02, 0.017, 0.014], np.float32) * anel[..., None]
    out = out * (1 - a[..., None]) + np.asarray(cor, np.float32) * a[..., None]
    halo = desfoque(a, 9 * min(W, H) / 1080.0)[..., None] * np.array([1.0, 0.55, 0.25], np.float32) * brilho
    return (out + halo).astype(np.float32)


def cadeia(img, lut, quadro=0, t=0.0, look=None, set_cor=None, letreiro=None):
    """Aplica a cadeia completa num quadro float 0..1. letreiro = alfa (H, W) composto depois da LUT."""
    L = dict(LOOK)
    L.update(look or {})
    H, W = img.shape[:2]
    x = balanco_set(img, **(set_cor or {}))
    x = halacao(x, L["halacao"], L["cor_halacao"])
    if lut is not None:
        x = aplicar_cube(x, lut)
    if letreiro is not None:
        x = compor_letreiro(x, letreiro, L["cor_titulo"], brilho=L["brilho_titulo"])
    x = x * vinheta(H, W, L["vinheta"])
    x = x * (1 + L["tremulacao"] * ruido_suave(31, t * 9.7, 1.0))
    x = grao(np.clip(x, 0, 1.2), quadro, L["grao"])
    return np.clip(x, 0, 1).astype(np.float32)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    a1 = sub.add_parser("aplicar")
    a1.add_argument("--entrada", required=True)
    a1.add_argument("--cube")
    a1.add_argument("--saida", required=True)
    a1.add_argument("--balanco")
    a1.add_argument("--exposicao", type=float, default=0.0)
    a1.add_argument("--medios", type=float, default=0.0)
    a1.add_argument("--pretos", type=float, default=0.0)
    for k in ("halacao", "vinheta", "grao"):
        a1.add_argument(f"--{k}", type=float, default=LOOK[k])
    a1.add_argument("--quadro", type=int, default=0)
    a2 = sub.add_parser("identidade")
    a2.add_argument("--saida", required=True)
    a2.add_argument("--n", type=int, default=17)
    a = ap.parse_args(argv)
    try:
        if a.acao == "identidade":
            escrever_cube(a.saida, cube_identidade(a.n), "identidade")
            responder({"saida": a.saida, "n": a.n})
        img = ler_imagem(a.entrada)[..., :3]
        lut = ler_cube(a.cube) if a.cube else None
        sc = {"balanco": [float(v) for v in a.balanco.split(",")] if a.balanco else None,
              "exposicao": a.exposicao, "medios": a.medios, "pretos": a.pretos}
        out = cadeia(img, lut, a.quadro, a.quadro / 30.0,
                     {"halacao": a.halacao, "vinheta": a.vinheta, "grao": a.grao}, sc)
        gravar_imagem(a.saida, out)
        responder({"saida": a.saida, "lut": a.cube, "set": sc})
    except (ValueError, OSError) as e:
        responder({"erro": str(e)}, 1)


if __name__ == "__main__":
    main()
