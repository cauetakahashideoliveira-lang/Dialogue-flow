#!/usr/bin/env python3
"""Polaroids 3D: textura da fotinho instantânea, halação na luz forte e plano de entrada em cascata.

Regras aprovadas (generalizadas da rodada final):
  - a PRINCIPAL é nítida e clara: exposição própria, sem desfoque, à frente;
  - as SECUNDÁRIAS ficam maiores na tela (~1,25–1,30x), mais atrás em profundidade (+0,7 no eixo da câmera, parallax
    mais lento), -0,5 EV e desfoque leve (~1,6 px na textura de 600): dão volume sem roubar o brilho da principal;
  - entram caindo em cascata (0,12 s entre elas), girando suave (~0,62 s, giro ~55°) e assentam;
  - nunca tampam rosto: confira o retângulo de cada uma na tela contra as caixas dos rostos;
  - luz pontual forte (faísca, vela, luz de Natal) ganha halação própria, porque a halação da pós corta acima de 1.

Uso:
  python3 polaroid.py textura --foto foto.jpg --saida pol.png [--centro 0.5,0.45] [--zoom 1] [--realce 0.7]
                              [--escurecer 0.5] [--desfoque 1.6]
  python3 polaroid.py plano --json plano.json      # principal + slots + rostos -> polaroids com entrada e avisos
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import desfoque, ev, gravar_imagem, ler_imagem, redimensionar, responder  # noqa: E402

LADO = 600           # lado da imagem quadrada dentro da moldura (px)
LATERAL, TOPO, BASE = 34, 34, 150   # papel: a base larga é a assinatura da instantânea
PAPEL = (0.93, 0.91, 0.86)          # branco-quente, nunca branco puro

SECUNDARIA = {"escala": 1.28, "recuo": 0.7, "escurecer": 0.5, "desfoque": 1.6, "intervalo": 0.12, "dur": 0.62,
              "giro": 55.0, "inclina": 22.0}


def realce_faisca(img, forca, limiar=0.86):
    """Só o quase branco (mínimo dos canais acima do limiar) acende: pele clara e luz quente ficam de fora."""
    img = np.asarray(img, np.float32)
    if forca <= 0:
        return img
    lum = img[..., :3].min(axis=2)
    luz = np.clip((lum - limiar) / (1 - limiar), 0, 1) ** 2
    k = img.shape[1] / LADO
    glow = desfoque(luz, 6 * k) * 0.6 + desfoque(luz, 22 * k) * 0.5
    out = img.copy()
    out[..., :3] = img[..., :3] + forca * glow[..., None] * np.array([1.0, 0.78, 0.45], np.float32)
    return out


def recortar_quadrado(img, centro=(0.5, 0.45), zoom=1.0):
    h, w = img.shape[:2]
    lado = int(min(w, h) / max(zoom, 1e-3))
    x0 = int(np.clip(centro[0] * w - lado / 2, 0, w - lado))
    y0 = int(np.clip(centro[1] * h - lado / 2, 0, h - lado))
    return img[y0:y0 + lado, x0:x0 + lado]


def textura(img, centro=(0.5, 0.45), zoom=1.0, exposicao=0.0, realce=0.0, escurecer=0.0, desfoque_px=0.0,
            semente=3, lado=LADO):
    """Devolve RGBA float (não pré-multiplicado) da Polaroid: foto quadrada + papel com textura + verniz."""
    img = ev(np.asarray(img, np.float32)[..., :3], exposicao)
    q = redimensionar(np.ascontiguousarray(recortar_quadrado(img, centro, zoom)), lado, lado).astype(np.float32)
    if realce:
        q = realce_faisca(q, realce)
    yy, xx = np.mgrid[0:lado, 0:lado] / (lado - 1.0)
    q = q * (1 - 0.18 * ((xx - 0.5) ** 2 + (yy - 0.5) ** 2) * 2)[..., None]        # vinheta da lente barata
    q = q + 0.05 * np.clip(1 - np.abs((xx + yy) - 0.75) * 3.0, 0, 1)[..., None]   # brilho do verniz
    k = lado / LADO
    lat, topo, base = int(LATERAL * k), int(TOPO * k), int(BASE * k)
    W, H = lado + 2 * lat, lado + topo + base
    rng = np.random.default_rng(semente)
    ruido = desfoque(rng.standard_normal((H, W)).astype(np.float32), 1.2)
    papel = np.array(PAPEL, np.float32) * (1 + 0.025 * ruido[..., None])
    papel[topo:topo + lado, lat:lat + lado] = np.clip(q, 0, 1.2)
    papel[max(topo - 2, 0):topo, max(lat - 2, 0):lat + lado + 2] *= 0.9          # filete de sombra da janela
    papel[topo + lado:topo + lado + 2, max(lat - 2, 0):lat + lado + 2] *= 0.9
    if escurecer:
        papel = papel * (2.0 ** -escurecer)
    if desfoque_px:
        papel = desfoque(papel, desfoque_px)
    alfa = np.ones((H, W, 1), np.float32)
    return np.concatenate([papel.astype(np.float32), alfa], axis=2)


def cascata(n, t0, intervalo=SECUNDARIA["intervalo"], dur=SECUNDARIA["dur"], giro=SECUNDARIA["giro"],
            inclina=SECUNDARIA["inclina"], queda=(0.0, 0.9, 0.0)):
    """Entradas das secundárias: caem uma depois da outra, girando para lados alternados, e assentam (ease out4)."""
    out = []
    for i in range(n):
        lado = 1 if i % 2 == 0 else -1
        out.append({"t": round(t0 + i * intervalo, 3), "dur": dur, "de": list(queda), "yaw": giro * lado,
                    "pitch": inclina, "roll_final": round(4.0 * lado, 2)})
    return out


def pose_entrada(entrada, t):
    """Deslocamento, yaw e pitch que faltam no instante t (0 quando assentou) e a opacidade (0 antes de entrar)."""
    q = (t - entrada["t"]) / entrada.get("dur", 0.45)
    if q < 0:
        return [float(v) for v in entrada.get("de", [0, 0.9, 0])], entrada.get("yaw", 0.0), entrada.get("pitch", 0.0), 0.0
    e = (1 - min(q, 1.0)) ** 4
    return [float(v) * e for v in entrada.get("de", [0, 0.9, 0])], entrada.get("yaw", 0.0) * e, \
        entrada.get("pitch", 0.0) * e, 1.0


def sobreposicao(a, b):
    """Área de interseção entre dois retângulos [x0, y0, x1, y1] (frações da tela) dividida pela área de b."""
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x1 - x0) * max(0.0, y1 - y0)
    area_b = max((b[2] - b[0]) * (b[3] - b[1]), 1e-9)
    return inter / area_b


def planejar(principal, slots, rostos=(), t0=0.0, **kw):
    """Monta as Polaroids de um set: a principal como veio e as secundárias com as regras aprovadas.

    principal: {"id", "tela": [x0,y0,x1,y1], "z": profundidade, ...}
    slots: [{"id", "tela": [...], "z"?: ...}] cantos livres; rostos: [[x0,y0,x1,y1], ...] em frações da tela.
    Devolve {"polaroids": [...], "avisos": [...]}.
    """
    p = dict(SECUNDARIA)
    p.update(kw)
    pols = [dict(principal, papel="principal", escurecer=0.0, desfoque=0.0)]
    avisos = []
    ents = cascata(len(slots), t0, p["intervalo"], p["dur"], p["giro"], p["inclina"])
    for s, ent in zip(slots, ents):
        x0, y0, x1, y1 = s["tela"]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hw, hh = (x1 - x0) / 2 * p["escala"], (y1 - y0) / 2 * p["escala"]
        tela = [round(cx - hw, 4), round(cy - hh, 4), round(cx + hw, 4), round(cy + hh, 4)]
        pols.append(dict(s, papel="secundaria", tela=tela, z=round(s.get("z", principal.get("z", 0.0)) - p["recuo"], 3),
                         escurecer=p["escurecer"], desfoque=p["desfoque"], entrada=ent))
    for pol in pols:
        for i, r in enumerate(rostos):
            f = sobreposicao(pol["tela"], r)
            if f > 0.02:
                avisos.append(f"{pol.get('id', '?')} tampa {f:.0%} do rosto {i + 1}: mova para o canto ou diminua")
        if min(pol["tela"][0], pol["tela"][1]) < -0.05 or max(pol["tela"][2], pol["tela"][3]) > 1.05:
            avisos.append(f"{pol.get('id', '?')} sai demais da tela: a moldura precisa ser lida")
    return {"polaroids": pols, "avisos": avisos}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    t = sub.add_parser("textura")
    t.add_argument("--foto", required=True)
    t.add_argument("--saida", required=True)
    t.add_argument("--centro", default="0.5,0.45")
    t.add_argument("--zoom", type=float, default=1.0)
    t.add_argument("--exposicao", type=float, default=0.0)
    t.add_argument("--realce", type=float, default=0.0)
    t.add_argument("--escurecer", type=float, default=0.0)
    t.add_argument("--desfoque", type=float, default=0.0)
    p = sub.add_parser("plano")
    p.add_argument("--json", required=True)
    a = ap.parse_args(argv)
    try:
        if a.acao == "textura":
            img = ler_imagem(a.foto)
            c = [float(v) for v in a.centro.split(",")]
            tex = textura(img, c, a.zoom, a.exposicao, a.realce, a.escurecer, a.desfoque)
            gravar_imagem(a.saida, np.clip(tex, 0, 1))
            responder({"saida": a.saida, "tamanho": [tex.shape[1], tex.shape[0]]})
        with open(a.json, encoding="utf-8") as f:
            d = json.load(f)
        responder(planejar(d["principal"], d.get("slots", []), d.get("rostos", []), d.get("t0", 0.0),
                           **d.get("parametros", {})))
    except (ValueError, OSError, KeyError) as e:
        responder({"erro": str(e)}, 1)


if __name__ == "__main__":
    main()
