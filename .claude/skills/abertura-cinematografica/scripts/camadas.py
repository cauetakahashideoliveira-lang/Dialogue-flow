#!/usr/bin/env python3
"""Parallax 2.5D: as partes em numpy do preparo das camadas de um take (vídeo ou foto).

O preparo completo roda no PC com GPU (ver referencias/receita-parallax.md):
  denoise temporal leve -> Real-ESRGAN x4 MISTURADO ao original ampliado (forca ~0,55; nunca 100%, senão vira
  plástico) -> recorte das pessoas por quadro (BiRefNet) -> alinhamento pelo fundo (afim parcial, pontos só fora das
  pessoas) -> máscara suavizada no tempo (sem tremer) -> placa de fundo limpa (mediana dos quadros alinhados fora das
  pessoas + preenchimento onde a pessoa nunca saiu) -> extensão das bordas da placa (para a câmera girar sem mostrar
  a borda) -> profundidade da placa (Depth Anything V2) -> fatias por profundidade.

Aqui ficam as funções sem modelo, testáveis em qualquer máquina:
  misturar_ampliacao, suavizar_no_tempo, placa_mediana, fatias, rampa_borda, faixa_de_baixo.

Uso:
  python3 camadas.py fatias --profundidade prof.png --faixas "0,1,1.6;0.42,1,0.6;0.68,1,0.15" --saida pasta/
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import desfoque, dilatar, gravar_imagem, ler_imagem, responder, smoothstep  # noqa: E402

FAIXAS_PADRAO = [[0.0, 1.0, 1.6], [0.42, 1.0, 0.6], [0.68, 1.0, 0.15]]   # (de, até, recuo em Z) longe -> perto


def misturar_ampliacao(original_ampliado, esrgan, forca=0.55):
    """Real-ESRGAN misturado ao original ampliado (Lanczos): ganha nitidez sem cara de IA."""
    a = np.asarray(esrgan, np.float32)
    b = np.asarray(original_ampliado, np.float32)
    return a * forca + b * (1 - forca)


def suavizar_no_tempo(mascaras, pesos=(1, 2, 3, 2, 1), sigma=0.8, corte=(0.08, 0.92)):
    """Máscaras das pessoas (0..1) suavizadas no tempo (média ponderada de ±2 quadros) e com borda macia.
    Sem isso o recorte "ferve" quadro a quadro e o cabelo pisca."""
    ms = [np.asarray(m, np.float32) for m in mascaras]
    r = len(pesos) // 2
    out = []
    for i in range(len(ms)):
        acc, s = 0.0, 0.0
        for k, p in zip(range(i - r, i + r + 1), pesos):
            if 0 <= k < len(ms):
                acc = acc + ms[k] * p
                s += p
        m = desfoque(acc / s, sigma) if sigma > 0 else acc / s
        out.append(np.clip((m - corte[0]) / (corte[1] - corte[0]), 0, 1).astype(np.float32))
    return out


def placa_mediana(quadros, mascaras, limiar=0.15, folga=12, amostras=24):
    """Fundo limpo: mediana dos quadros (já alinhados) só onde não há pessoa (máscara dilatada).
    Devolve (placa float, buraco bool): buraco = onde a pessoa nunca saiu (preencher depois, ANTES de misturar)."""
    idx = list(range(0, len(quadros), max(1, len(quadros) // amostras)))
    pilha = np.stack([np.asarray(quadros[i], np.float32) for i in idx])
    fora = np.stack([~dilatar(np.asarray(mascaras[i]) > limiar, folga) for i in idx])
    pilha = np.where(fora[..., None], pilha, np.nan)
    with np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            placa = np.nanmedian(pilha, axis=0)
    buraco = np.isnan(placa[..., 0])
    return np.nan_to_num(placa, nan=0.0).astype(np.float32), buraco


def preencher_simples(placa, buraco, sigma=6.0):
    """Preenchimento barato do buraco por difusão (média borrada normalizada). No PC, prefira inpaint do OpenCV."""
    peso = (~buraco).astype(np.float32)
    num = desfoque(placa * peso[..., None], sigma)
    den = desfoque(peso, sigma)[..., None]
    cheio = num / np.maximum(den, 1e-4)
    out = placa.copy()
    out[buraco] = cheio[buraco]
    return out


def fatias(profundidade, faixas=None, transicao=0.03):
    """Alfas por faixa de profundidade (claro = perto). A 1ª fatia (mais longe) é inteira: nada fica vazio atrás.
    Devolve lista de (alfa, recuo)."""
    d = np.asarray(profundidade, np.float32)
    faixas = faixas or FAIXAS_PADRAO
    out = []
    for i, (lo, hi, recuo) in enumerate(faixas):
        if i == 0:
            a = np.ones_like(d)
        else:
            a = smoothstep(lo - transicao, lo + transicao, d)
            if hi < 1:
                a = a * (1 - smoothstep(hi - transicao, hi + transicao, d))
        out.append((a.astype(np.float32), float(recuo)))
    return out


def rampa_borda(h, w, frac=0.035):
    """Alfa que cai nas bordas do plano: a beirada nunca aparece como linha dura quando a câmera gira."""
    e = max(2, int(min(h, w) * frac))
    ry = np.minimum(np.arange(h), np.arange(h)[::-1]) / e
    rx = np.minimum(np.arange(w), np.arange(w)[::-1]) / e
    m = np.clip(np.minimum(ry[:, None], rx[None, :]), 0, 1).astype(np.float32)
    return m * m * (3 - 2 * m)


def faixa_de_baixo(placa, quadro_ref, de=0.80, largura=0.12):
    """Na faixa de baixo, a placa guarda os corpos do quadro de referência: a pessoa da frente se funde nela e o
    corte dos corpos na borda de baixo não aparece quando a câmera se mexe."""
    h = placa.shape[0]
    yy = np.arange(h, dtype=np.float32)[:, None, None] / h
    b = np.clip((yy - de) / largura, 0, 1)
    b = b * b * (3 - 2 * b)
    return (np.asarray(quadro_ref, np.float32) * b + np.asarray(placa, np.float32) * (1 - b)).astype(np.float32)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    f = sub.add_parser("fatias")
    f.add_argument("--profundidade", required=True, help="PNG (16 ou 8 bits), claro = perto")
    f.add_argument("--faixas", default=";".join(",".join(str(v) for v in x) for x in FAIXAS_PADRAO))
    f.add_argument("--saida", required=True)
    a = ap.parse_args(argv)
    try:
        d = ler_imagem(a.profundidade)
        d = d[..., 0] if d.ndim == 3 else d
        fx = [[float(v) for v in s.split(",")] for s in a.faixas.split(";") if s.strip()]
        os.makedirs(a.saida, exist_ok=True)
        arqs = []
        for i, (alfa, recuo) in enumerate(fatias(d, fx)):
            arq = os.path.join(a.saida, f"fatia-{i + 1}.png")
            gravar_imagem(arq, alfa)
            arqs.append({"arquivo": arq, "recuo": recuo})
        responder({"fatias": arqs})
    except (ValueError, OSError) as e:
        responder({"erro": str(e)}, 1)


if __name__ == "__main__":
    main()
