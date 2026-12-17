#!/usr/bin/env python3
"""Câmera contínua: chaves (t, pos, alvo, roll, fov, foco, abertura, ease) interpoladas por Catmull-Rom, o gesto
"visita" (chega, empurra girando em volta das pessoas e atravessa por TRÁS do ombro para o set seguinte, que já está
atrás) e a conferência das regras de câmera.

Regras conferidas por `verificar`:
  - a câmera nunca para 100% (velocidade mínima em todo quadro, salvo trechos marcados como "segura");
  - travessia rápida (de um set ao outro em poucos quadros);
  - o set seguinte já existe atrás (sem quadro vazio): isso se vê na folha, não aqui.

Uso:
  python3 camera.py verificar --json cena.json [--fps 30] [--vel-min 0.01]   # cena.json com a lista "camera"
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import responder  # noqa: E402


def ease(nome, u):
    u = min(max(u, 0.0), 1.0)
    if nome == "in4":
        return u ** 4
    if nome == "out4":
        return 1 - (1 - u) ** 4
    if nome == "inout":
        return u * u * (3 - 2 * u)
    if nome == "inout4":
        return 8 * u ** 4 if u < 0.5 else 1 - 8 * (1 - u) ** 4
    return u


def catmull(p0, p1, p2, p3, u):
    u2, u3 = u * u, u * u * u
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3)


def camera_em(chaves, t):
    ks = chaves
    if t <= ks[0]["t"]:
        i, u = 0, 0.0
    elif t >= ks[-1]["t"]:
        i, u = len(ks) - 2, 1.0
    else:
        i = max(j for j in range(len(ks) - 1) if ks[j]["t"] <= t)
        u = (t - ks[i]["t"]) / (ks[i + 1]["t"] - ks[i]["t"])
    u = ease(ks[i + 1].get("ease", "linear"), u)
    a, b, c, d = ks[max(i - 1, 0)], ks[i], ks[i + 1], ks[min(i + 2, len(ks) - 1)]
    out = {}
    for k in ("pos", "alvo"):
        out[k] = catmull(*(np.array(x[k], float) for x in (a, b, c, d)), u)
    for k, padrao in (("roll", 0.0), ("fov", 50.0), ("foco", 5.0), ("abertura", 1.0)):
        v0, v1 = b.get(k, padrao), c.get(k, b.get(k, padrao))
        out[k] = v0 + (v1 - v0) * u
    return out


def visita(origem, seguinte, a, b, lado=1, dx=0.09, dy=0.0, alvo_y=0.0, d0=5.0, chegada=True, roll=1.2,
           foco=None, abertura=None, dz_fim=0.12, ombro=0.64):
    """Chaves de câmera de um set em `origem` (plano da imagem a d0 à frente), de a até b segundos.

    Chega (out4), empurra devagar girando em volta do alvo fixo nas pessoas (inout; nunca parada) e, no corte b,
    atravessa pelo lado `lado` (+1 direita, -1 esquerda) raspando o OMBRO (`ombro` unidades ao lado do centro,
    nunca pelo rosto) até rente à placa, já mirando o set `seguinte`.
    """
    O, N = np.asarray(origem, float), np.asarray(seguinte, float)
    alvo = [O[0], O[1] + alvo_y, O[2] - (d0 - 0.6)]
    mira = [N[0], N[1], N[2] - d0]
    ks = []
    if chegada:
        ks.append({"t": round(a + 0.36, 3), "pos": [O[0] - lado * dx, O[1] + dy, O[2] + 0.55], "alvo": alvo,
                   "roll": lado * roll, "fov": 50, "foco": foco or d0 - 0.05, "abertura": abertura or 0.4,
                   "ease": "out4"})
    ks.append({"t": round(b - 0.34, 3), "pos": [O[0] + lado * dx, O[1] + dy + 0.02, O[2] + dz_fim], "alvo": alvo,
               "roll": -lado * roll * 0.5, "fov": 50, "foco": (foco - 0.4) if foco else d0 - 0.6 + dz_fim,
               "abertura": abertura or 0.45, "ease": "inout"})
    ks.append({"t": round(b, 3), "pos": [O[0] + lado * ombro, O[1] + 0.12, O[2] - (d0 + 0.15)], "alvo": mira,
               "roll": lado * 5, "fov": 52, "foco": d0, "abertura": 0.6, "ease": "in4"})
    for k in ks:
        k["pos"] = [round(float(v), 3) for v in k["pos"]]
        k["alvo"] = [round(float(v), 3) for v in k["alvo"]]
    return ks


def verificar(chaves, fps=30, vel_min=0.01, segura=(), min_quadros=3):
    """Mede a velocidade da câmera quadro a quadro (posição + alvo, unidades por segundo).
    Devolve {"parada": [[t0, t1], ...], "vel_min": ..., "vel_max": ..., "quadros": n}. `segura`: trechos [t0, t1]
    em que a câmera pode quase parar (nenhum, por padrão). Um toque de 1–2 quadros em velocidade ~0 (fim de um
    ease out4 emendado num inout) não conta: só paradas de `min_quadros` ou mais."""
    t0, t1 = chaves[0]["t"], chaves[-1]["t"]
    n = int(math.floor((t1 - t0) * fps))
    ts = [t0 + i / fps for i in range(n + 1)]
    cams = [camera_em(chaves, t) for t in ts]
    vel = []
    for i in range(1, len(cams)):
        dp = np.linalg.norm(cams[i]["pos"] - cams[i - 1]["pos"]) + np.linalg.norm(cams[i]["alvo"] - cams[i - 1]["alvo"])
        dr = abs(cams[i]["roll"] - cams[i - 1]["roll"]) * 0.01 + abs(cams[i]["fov"] - cams[i - 1]["fov"]) * 0.01
        vel.append((dp + dr) * fps)
    parada, ini = [], None
    for i, v in enumerate(vel):
        t = ts[i + 1]
        livre = any(a <= t <= b for a, b in segura)
        if v < vel_min and not livre:
            ini = t if ini is None else ini
        elif ini is not None:
            parada.append([round(ini, 3), round(t, 3)])
            ini = None
    if ini is not None:
        parada.append([round(ini, 3), round(ts[-1], 3)])
    parada = [p for p in parada if (p[1] - p[0]) * fps >= min_quadros - 1e-6]
    return {"quadros": len(ts), "vel_min": round(float(min(vel)), 4) if vel else 0.0,
            "vel_max": round(float(max(vel)), 4) if vel else 0.0, "parada": parada}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    v = sub.add_parser("verificar")
    v.add_argument("--json", required=True)
    v.add_argument("--fps", type=int, default=30)
    v.add_argument("--vel-min", type=float, default=0.01)
    v.add_argument("--min-quadros", type=int, default=3)
    a = ap.parse_args(argv)
    try:
        with open(a.json, encoding="utf-8") as f:
            d = json.load(f)
        chaves = d["camera"] if isinstance(d, dict) else d
        r = verificar(chaves, a.fps, a.vel_min, d.get("segura", []) if isinstance(d, dict) else [],
                      a.min_quadros)
        r["ok"] = not r["parada"]
        responder(r, 0 if r["ok"] else 2)
    except (ValueError, OSError, KeyError) as e:
        responder({"erro": str(e)}, 1)


if __name__ == "__main__":
    main()
