#!/usr/bin/env python3
"""Ritmo pela música: grade de batidas e encaixe dos cortes nas batidas.

O filme se ajusta à música, não o contrário. Este script:
1. tira a grade de batidas de um áudio (librosa se houver; senão um rastreador próprio em numpy: fluxo espectral ->
   tempo por autocorrelação -> programação dinâmica de Ellis), com os tempos fortes (1 a cada 4 batidas);
2. encaixa as cenas na grade: cada corte cai numa batida (ou num contratempo, se permitido), cada cena fica perto da
   duração-alvo e nunca abaixo do mínimo legível (1,1 s por padrão); uma cena pode exigir começar num tempo forte
   (o título, o plano final); a última termina no fim real da música (o acorde final).

Uso (JSON entra e sai):
  python3 ritmo.py batidas --audio tema.wav [--entrada 3.73] [--librosa]
  python3 ritmo.py encaixar --batidas batidas.json --cenas cenas.json [--inicio 0] [--fim 13.03] [--sem-contratempo]

cenas.json: [{"id": "abre", "alvo": 2.3, "min": 1.6}, {"id": "set-2", "alvo": 1.2}, ..., {"id": "titulo", "forte": true}]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import responder  # noqa: E402

MIN_LEGIVEL = 1.1   # segundos: abaixo disso a cena não é entendida (rodadas com o dono)
MAX_LEGIVEL = 1.6


# ------------------------------------------------------------------------------------------------ áudio
def ler_wav(arq):
    """Lê WAV PCM (8/16/24/32 bits) em mono float. Outros formatos passam pelo ffmpeg."""
    if not arq.lower().endswith(".wav"):
        tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", arq, "-ac", "1", "-ar", "22050", tmp], check=True)
        try:
            return ler_wav(tmp)
        finally:
            os.unlink(tmp)
    with wave.open(arq, "rb") as w:
        sr, nc, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    if sw == 1:
        y = (np.frombuffer(raw, np.uint8).astype(np.float32) - 128) / 128
    elif sw == 2:
        y = np.frombuffer(raw, "<i2").astype(np.float32) / 32768
    elif sw == 3:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        y = (np.where(v >= 1 << 23, v - (1 << 24), v)).astype(np.float32) / (1 << 23)
    elif sw == 4:
        y = np.frombuffer(raw, "<i4").astype(np.float32) / 2 ** 31
    else:
        raise ValueError(f"WAV com {sw} bytes por amostra")
    if nc > 1:
        y = y.reshape(-1, nc).mean(axis=1)
    return y, sr


def envelope_onset(y, sr, hop=512, n_fft=1024):
    """Fluxo espectral positivo (log-magnitude), centrado: o quadro i corresponde ao tempo i*hop/sr."""
    y = np.pad(np.asarray(y, np.float32), (n_fft // 2, n_fft // 2))
    n = 1 + (len(y) - n_fft) // hop
    if n < 3:
        return np.zeros(max(n, 1), np.float32)
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n)[:, None]
    S = np.abs(np.fft.rfft(y[idx] * np.hanning(n_fft).astype(np.float32), axis=1))
    L = np.log1p(100.0 * S)
    fluxo = np.maximum(L[1:] - L[:-1], 0).mean(axis=1)
    env = np.concatenate([[0.0], fluxo]).astype(np.float32)
    # tira a tendência lenta (crescendo) e normaliza
    k = max(3, int(round(0.5 * sr / hop)))
    tend = np.convolve(env, np.ones(k) / k, mode="same")
    env = np.maximum(env - tend, 0)
    return env / (env.std() + 1e-9)


def estimar_tempo(env, sr, hop, bpm_min=60.0, bpm_max=200.0, bpm_preferido=120.0):
    """Tempo (bpm) pela autocorrelação do envelope, com preferência suave em torno de 120 bpm (log2)."""
    e = env - env.mean()
    ac = np.correlate(e, e, mode="full")[len(e) - 1:]
    fps = sr / hop
    lag_min = max(1, int(np.floor(fps * 60 / bpm_max)))
    lag_max = min(len(ac) - 2, int(np.ceil(fps * 60 / bpm_min)))
    if lag_max <= lag_min:
        return bpm_preferido
    lags = np.arange(lag_min, lag_max + 1)
    bpms = 60 * fps / lags
    peso = np.exp(-0.5 * (np.log2(bpms / bpm_preferido) / 1.0) ** 2)
    score = ac[lags] * peso
    i = int(np.argmax(score))
    lag = float(lags[i])
    if 0 < i < len(lags) - 1:  # interpolação parabólica do pico
        a, b, c = score[i - 1], score[i], score[i + 1]
        den = a - 2 * b + c
        if abs(den) > 1e-12:
            lag += 0.5 * (a - c) / den
    return float(60 * fps / lag)


def rastrear(env, sr, hop, bpm, rigidez=100.0):
    """Programação dinâmica (Ellis 2007): batidas que caem em picos e mantêm o período."""
    fps = sr / hop
    p = 60 * fps / bpm
    n = len(env)
    loc = np.convolve(env, np.exp(-0.5 * (np.arange(-p, p + 1) * 32 / p) ** 2), mode="same")
    cum = loc.astype(np.float64).copy()
    ant = -np.ones(n, int)
    for t in range(n):
        a, b = int(round(t - 2 * p)), int(round(t - p / 2))
        if b < 0:
            continue
        a = max(a, 0)
        cand = np.arange(a, b + 1)
        if len(cand) == 0:
            continue
        pen = -rigidez * np.log((t - cand) / p) ** 2
        s = cum[cand] + pen
        j = int(np.argmax(s))
        if s[j] > 0:
            cum[t] = loc[t] + s[j]
            ant[t] = cand[j]
    # o melhor fim entre os últimos p quadros
    janela = np.arange(max(0, n - int(round(p))), n)
    fim = int(janela[np.argmax(cum[janela])])
    bats = [fim]
    while ant[bats[-1]] >= 0:
        bats.append(int(ant[bats[-1]]))
    bats = np.array(bats[::-1])
    # descarta batidas fracas no começo/fim (silêncio)
    lim = 0.5 * np.median(loc[bats]) if len(bats) else 0
    while len(bats) > 2 and loc[bats[0]] < lim:
        bats = bats[1:]
    while len(bats) > 2 and loc[bats[-1]] < lim:
        bats = bats[:-1]
    return bats.astype(float) / fps


def tempos_fortes(batidas, env=None, sr=None, hop=None, compasso=4):
    """Escolhe a fase do compasso (1 a cada `compasso` batidas) com mais energia; sem envelope, a 1ª batida."""
    b = np.asarray(batidas, float)
    if len(b) == 0:
        return []
    fase = 0
    if env is not None and len(b) >= compasso:
        fps = sr / hop
        idx = np.clip(np.round(b * fps).astype(int), 0, len(env) - 1)
        forcas = [env[idx[f::compasso]].mean() for f in range(compasso)]
        fase = int(np.argmax(forcas))
    return [round(float(x), 3) for x in b[fase::compasso]]


def batidas_do_audio(arq, usar_librosa=False, compasso=4):
    y, sr = ler_wav(arq)
    hop = 512
    dur = len(y) / sr
    if usar_librosa:
        import librosa  # type: ignore
        tempo, fr = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop, units="frames")
        bats = librosa.frames_to_time(fr, sr=sr, hop_length=hop)
        env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
        bpm = float(np.atleast_1d(tempo)[0])
    else:
        env = envelope_onset(y, sr, hop)
        bpm = estimar_tempo(env, sr, hop)
        bats = rastrear(env, sr, hop, bpm)
    return {"duracao": round(dur, 3), "bpm": round(bpm, 2), "batidas": [round(float(x), 3) for x in bats],
            "fortes": tempos_fortes(bats, env, sr, hop, compasso), "motor": "librosa" if usar_librosa else "numpy"}


# ---------------------------------------------------------------------------------------------- encaixe
def pontos_de_corte(batidas, fortes=(), contratempo=True):
    """Lista ordenada de (tempo, tipo): 'forte', 'batida' ou 'contratempo' (meio do caminho entre batidas)."""
    fs = {round(float(f), 3) for f in fortes}
    b = [round(float(x), 3) for x in batidas]
    pts = [(x, "forte" if x in fs else "batida") for x in b]
    if contratempo:
        pts += [(round((b[i] + b[i + 1]) / 2, 3), "contratempo") for i in range(len(b) - 1)]
    return sorted(pts)


def encaixar(batidas, cenas, inicio=None, fim=None, fortes=(), contratempo=True, custo_contratempo=0.02):
    """Escolhe os cortes nas batidas para que cada cena fique perto do alvo, nunca abaixo do mínimo.

    cenas: [{"id", "alvo"?, "min"?, "max"?, "forte"?}]. alvo padrão 1,25 s; min padrão 1,1 s; max padrão 1,6 s
    (passar do max custa, mas não proíbe: a cena final segura o título). "forte": a cena começa num tempo forte.
    Devolve {"cortes": [...], "avisos": [...]}; levanta ValueError se não houver encaixe possível.
    """
    if not cenas:
        raise ValueError("nenhuma cena")
    b = sorted(float(x) for x in batidas)
    inicio = b[0] if inicio is None else float(inicio)
    fim = b[-1] if fim is None else float(fim)
    pts = [p for p in pontos_de_corte(b, fortes, contratempo) if inicio + 1e-6 < p[0] < fim - 1e-6]
    P = [(inicio, "inicio")] + pts + [(fim, "fim")]
    n, m = len(cenas), len(P)
    INF = float("inf")

    def custo(cena, d, tipo_fim):
        mn = cena.get("min", MIN_LEGIVEL)
        if d < mn - 1e-6:
            return INF
        c = (d - cena.get("alvo", 1.25)) ** 2
        mx = cena.get("max", MAX_LEGIVEL)
        if mx and d > mx:
            c += 4 * (d - mx) ** 2
        if tipo_fim == "contratempo":
            c += custo_contratempo
        return c

    C = np.full((n + 1, m), INF)
    A = -np.ones((n + 1, m), int)
    C[0, 0] = 0.0
    for i in range(1, n + 1):
        cena = cenas[i - 1]
        prox = cenas[i] if i < n else None
        for j in range(1, m):
            if (i == n) != (j == m - 1):
                continue  # a última cena termina no fim; as outras não
            if prox is not None and prox.get("forte") and P[j][1] != "forte":
                continue
            for k in range(0, j):
                if C[i - 1, k] == INF:
                    continue
                if i == 1 and k != 0:
                    continue
                if cena.get("forte") and i > 1 and P[k][1] != "forte":
                    continue
                c = C[i - 1, k] + custo(cena, P[j][0] - P[k][0], P[j][1])
                if c < C[i, j]:
                    C[i, j], A[i, j] = c, k
    if C[n, m - 1] == INF:
        raise ValueError("sem encaixe: cenas demais para a música ou mínimos altos demais "
                         f"({n} cenas em {fim - inicio:.2f} s)")
    idx = [m - 1]
    for i in range(n, 0, -1):
        idx.append(int(A[i, idx[-1]]))
    idx = idx[::-1]
    cortes, avisos = [], []
    for i, cena in enumerate(cenas):
        a, z = P[idx[i]], P[idx[i + 1]]
        d = z[0] - a[0]
        cortes.append({"id": cena.get("id", f"cena-{i + 1}"), "inicio": round(a[0], 3), "fim": round(z[0], 3),
                       "duracao": round(d, 3), "entra_em": a[1]})
        if i < n - 1 and d > cena.get("max", MAX_LEGIVEL) + 1e-6:
            avisos.append(f"{cortes[-1]['id']}: {d:.2f} s passa do máximo; a câmera precisa de movimento contínuo")
    return {"cortes": cortes, "avisos": avisos, "custo": round(float(C[n, m - 1]), 4)}


def deslocar(dados, entrada):
    """Passa os tempos da música para o tempo do filme (a música entra em `entrada` segundos do filme)."""
    out = dict(dados)
    for k in ("batidas", "fortes"):
        if k in out:
            out[k] = [round(x + entrada, 3) for x in out[k]]
    out["entrada"] = entrada
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="acao", required=True)
    a1 = sub.add_parser("batidas", help="grade de batidas de um áudio")
    a1.add_argument("--audio", required=True)
    a1.add_argument("--entrada", type=float, default=0.0, help="segundo do filme em que a música entra")
    a1.add_argument("--librosa", action="store_true", help="usa o librosa (se instalado)")
    a1.add_argument("--compasso", type=int, default=4)
    a2 = sub.add_parser("encaixar", help="cortes das cenas na grade")
    a2.add_argument("--batidas", required=True, help="JSON de `batidas` (ou lista de tempos)")
    a2.add_argument("--cenas", required=True, help="JSON com a lista de cenas")
    a2.add_argument("--inicio", type=float)
    a2.add_argument("--fim", type=float)
    a2.add_argument("--sem-contratempo", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.acao == "batidas":
            d = batidas_do_audio(a.audio, a.librosa, a.compasso)
            responder(deslocar(d, a.entrada) if a.entrada else d)
        with open(a.batidas, encoding="utf-8") as f:
            bd = json.load(f)
        with open(a.cenas, encoding="utf-8") as f:
            cenas = json.load(f)
        bats = bd if isinstance(bd, list) else bd["batidas"]
        fortes = [] if isinstance(bd, list) else bd.get("fortes", [])
        responder(encaixar(bats, cenas, a.inicio, a.fim, fortes, not a.sem_contratempo))
    except (ValueError, OSError, KeyError) as e:
        responder({"erro": str(e)}, 1)


if __name__ == "__main__":
    main()
