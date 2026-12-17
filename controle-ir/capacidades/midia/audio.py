"""Escuta em numpy puro (roda no Termux): tom (F0 por YIN), volume, pausas, ritmo e eventos sonoros.

O Claude não ouve áudio; este módulo transforma o som em números e rótulos em português que ele consegue ler:
para cada trecho de fala, quanto a voz está mais alta/aguda/rápida que o normal DAQUELE falante (escore z sobre a
mediana e o MAD do arquivo inteiro), se o final sobe (pergunta/continuação) ou desce (afirmação), pausas e
hesitação. Base: YIN (de Cheveigné & Kawahara 2002); excitação ↔ F0, faixa de F0, intensidade e ritmo
(Juslin & Laukka 2003). Valência quase não aparece na prosódia: o rótulo fala de energia, não de "feliz/triste".
"""
from __future__ import annotations

import re
import subprocess

TAXA = 16000
QUADRO = 640   # 40 ms: cabe 2 períodos de 50 Hz
SALTO = 160    # 10 ms
FMIN, FMAX = 60.0, 420.0


def carregar(caminho, taxa=TAXA, inicio=None, duracao=None):
    """Decodifica qualquer áudio/vídeo para mono float32 em `taxa` Hz pelo ffmpeg."""
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if inicio is not None:
        cmd += ["-ss", f"{float(inicio):.3f}"]
    if duracao is not None:
        cmd += ["-t", f"{float(duracao):.3f}"]
    cmd += ["-i", str(caminho), "-vn", "-ac", "1", "-ar", str(taxa), "-af", "highpass=f=60", "-f", "s16le", "-"]
    r = subprocess.run(cmd, capture_output=True, timeout=900)
    if r.returncode != 0 and not r.stdout:
        raise RuntimeError("ffmpeg não decodificou o áudio: " + r.stderr.decode(errors="ignore")[-300:])
    return np.frombuffer(r.stdout, dtype="<i2").astype(np.float32) / 32768.0


def _quadros(x, n=QUADRO, salto=SALTO):
    import numpy as np
    if x.size < n:
        x = np.pad(x, (0, n - x.size))
    k = 1 + (x.size - n) // salto
    idx = np.arange(n)[None, :] + salto * np.arange(k)[:, None]
    return x[idx]


def energia_db(x, n=QUADRO, salto=SALTO):
    """Nível RMS (dBFS) por quadro."""
    import numpy as np
    q = _quadros(x, n, salto)
    return 20 * np.log10(np.sqrt(np.mean(q * q, axis=1)) + 1e-7)


def f0_yin(x, taxa=TAXA, fmin=FMIN, fmax=FMAX, limiar=0.15, salto=SALTO):
    """F0 (Hz) por quadro de 10 ms; 0 = sem voz. YIN com função diferença pela FFT (rápido em numpy), primeiro
    vale abaixo do limiar, interpolação parabólica e mediana de 5 quadros contra erros de oitava.
    Calcula a 8 kHz (a voz, até 420 Hz, cabe com folga): FFTs com metade do tamanho, ~2x mais rápido, que era o
    maior custo do "tom e sons" em vídeo longo."""
    import numpy as np
    if taxa >= 16000 and taxa % 2 == 0 and salto % 2 == 0 and x.size >= 4:
        n = x.size // 2 * 2
        meio = (x[:n:2] + x[1:n:2]) * 0.5  # média de pares: passa-baixa simples antes de dizimar
        f = _f0_yin(meio.astype(np.float32), taxa // 2, fmin, fmax, limiar, salto // 2, QUADRO // 2)
        nq = 1 + max(0, (x.size - QUADRO)) // salto  # mesmo número de quadros da energia em 16 kHz
        return f[:nq] if f.size >= nq else np.concatenate([f, np.zeros(nq - f.size, np.float32)])
    return _f0_yin(x, taxa, fmin, fmax, limiar, salto, QUADRO)


def _f0_yin(x, taxa, fmin, fmax, limiar, salto, w):
    import numpy as np
    tmax = int(taxa / fmin)
    tmin = int(taxa / fmax)
    q = _quadros(x, w + tmax, salto)
    nfft = 1 << int(np.ceil(np.log2(2 * (w + tmax))))
    # d(τ) = Σ_{j<w} (x_j − x_{j+τ})² = e0 + eτ − 2·r(τ)
    F = np.fft.rfft(q, nfft, axis=1)
    jan = np.zeros(q.shape[1], dtype=np.float32)
    jan[:w] = 1
    G = np.fft.rfft(q * jan, nfft, axis=1)
    r = np.fft.irfft(np.conj(G) * F, nfft, axis=1)[:, :tmax + 1]
    cs = np.concatenate([np.zeros((q.shape[0], 1), np.float32), np.cumsum(q * q, axis=1)], axis=1)
    e0 = cs[:, w][:, None]
    tau = np.arange(tmax + 1)
    et = cs[:, tau + w] - cs[:, tau]
    d = np.maximum(e0 + et - 2 * r, 0)
    d[:, 0] = 0
    acum = np.cumsum(d[:, 1:], axis=1)
    cmnd = np.ones_like(d)
    cmnd[:, 1:] = d[:, 1:] * np.arange(1, tmax + 1)[None, :] / np.maximum(acum, 1e-12)
    f0 = np.zeros(q.shape[0], dtype=np.float32)
    sub = cmnd[:, tmin:]
    abaixo = sub < limiar
    tem = abaixo.any(axis=1)
    primeiro = np.argmax(abaixo, axis=1)
    # vetorizado (era um laço Python por quadro: o maior custo do "tom e sons" em vídeo longo): a partir do
    # primeiro ponto abaixo do limiar, desce até o vale (primeiro τ em que a curva para de cair)
    linhas = np.nonzero(tem)[0]
    for ini in range(0, linhas.size, 20000):  # em blocos, para não estourar a memória em áudio de horas
        ls = linhas[ini:ini + 20000]
        c = cmnd[ls]
        inicio = tmin + primeiro[ls]
        sobe = np.diff(c, axis=1) >= 0  # sobe[:, j]: c[j+1] >= c[j]
        cols = np.arange(sobe.shape[1])[None, :]
        alvo = sobe & (cols >= inicio[:, None])
        t = np.where(alvo.any(axis=1), np.argmax(alvo, axis=1), tmax).astype(np.float64)
        ti = t.astype(int)
        ok = (ti >= 1) & (ti < tmax)
        r_ = np.arange(ls.size)
        a = np.where(ok, c[r_, np.clip(ti - 1, 0, tmax)], 0)
        b = np.where(ok, c[r_, np.clip(ti, 0, tmax)], 0)
        g = np.where(ok, c[r_, np.clip(ti + 1, 0, tmax)], 0)
        den = a - 2 * b + g
        ajuste = np.where(ok & (np.abs(den) > 1e-9), 0.5 * (a - g) / np.where(np.abs(den) > 1e-9, den, 1), 0)
        t = t + ajuste
        f0[ls] = np.where(t > 0, taxa / np.maximum(t, 1e-9), 0)
    # silêncio não tem voz
    rms = energia_db(x, w, salto)[: f0.size]
    if rms.size:
        piso, topo = np.percentile(rms, [10, 95])
        f0[: rms.size][rms < max(min(piso + 10, topo - 20), -55)] = 0
    # mediana de 5 contra erros de oitava (só entre quadros com voz)
    out = f0.copy()
    for i in range(2, f0.size - 2):
        viz = f0[i - 2:i + 3]
        viz = viz[viz > 0]
        if f0[i] > 0 and viz.size >= 3:
            m = np.median(viz)
            if f0[i] > 1.8 * m or f0[i] < m / 1.8:
                out[i] = m
    return out


def _st(hz, ref):
    import numpy as np
    return 12 * np.log2(np.maximum(hz, 1e-6) / ref)


def caracteristicas(x, ini, fim, f0, db, taxa=TAXA, palavras=None):
    """Números de um trecho [ini, fim) em segundos, a partir de f0/db já calculados (10 ms por quadro)."""
    import numpy as np
    a, b = int(ini * 100), max(int(fim * 100), int(ini * 100) + 1)
    f = f0[a:b]
    e = db[a:b]
    voz = f[f > 0]
    c = {"ini": round(ini, 2), "fim": round(fim, 2), "voz_frac": round(float(voz.size) / max(f.size, 1), 2),
         "volume_db": round(float(np.percentile(e, 90)), 1) if e.size else None}
    if voz.size >= 10:
        c["tom_hz"] = round(float(np.median(voz)), 1)
        p5, p95 = np.percentile(voz, [5, 95])
        c["faixa_st"] = round(float(_st(p95, p5)), 1)
        st = _st(voz, np.median(voz))
        c["variacao_st"] = round(float(np.std(st)), 2)
        # inclinação do final: últimos 400 ms com voz
        idx = np.nonzero(f > 0)[0]
        fim_idx = idx[idx >= idx[-1] - 40]
        if fim_idx.size >= 8:
            y = _st(f[fim_idx], np.median(voz))
            k = np.polyfit(fim_idx / 100.0, y, 1)[0]
            c["final_st_s"] = round(float(k), 1)
    # pausas internas > 200 ms
    if e.size:
        piso = np.percentile(db, 10)
        silencio = e < max(piso + 8, -50)
        corridas, n = [], 0
        for s in silencio:
            n = n + 1 if s else (corridas.append(n) or 0)
        corridas.append(n)
        if corridas and silencio.size and silencio[0]:
            corridas = corridas[1:]   # silêncio no começo/fim do trecho não é pausa
        if corridas and silencio.size and silencio[-1]:
            corridas = corridas[:-1]
        p = [r / 100 for r in corridas if r >= 20]
        c["pausas"] = len(p)
        c["maior_pausa_s"] = round(max(p), 2) if p else 0
    dur = max(fim - ini, 0.01)
    if palavras:
        textos = [w["p"] if isinstance(w, dict) else w for w in palavras]
        com_tempo = [w for w in palavras if isinstance(w, dict) and w.get("fim") is not None]
        if com_tempo:  # ritmo de articulação: só o tempo em que as palavras soam (pausas não diluem)
            dur = max(sum(max(w["fim"] - w["ini"], 0.05) for w in com_tempo), 0.05)
        elif c.get("pausas"):
            dur = max(dur - c["pausas"] * 0.3, 0.05)
        sil = sum(max(1, _silabas(w)) for w in textos)
        c["silabas_s"] = round(sil / dur, 1)
    else:
        c["silabas_s"] = round(_picos_silabicos(e) / dur, 1) if e.size else None
    return c


def _silabas(palavra):
    """Sílabas aproximadas em português: grupos de vogais."""
    import re
    return len(re.findall(r"[aeiouáéíóúâêôãõàü]+", palavra.lower()))


def _picos_silabicos(e):
    """Núcleos silábicos ≈ picos do envelope de energia (suavizado ~5 Hz) acima da média, ≥ 100 ms entre si."""
    import numpy as np
    if e.size < 5:
        return 0
    k = np.ones(7) / 7
    s = np.convolve(e, k, mode="same")
    m = np.mean(s)
    picos, ultimo = 0, -100
    for i in range(1, s.size - 1):
        if s[i] > s[i - 1] and s[i] >= s[i + 1] and s[i] > m and i - ultimo >= 10:
            picos += 1
            ultimo = i
    return picos


def _robusto(vals):
    import numpy as np
    v = np.asarray([x for x in vals if x is not None], dtype=float)
    if v.size == 0:
        return None, None
    med = float(np.median(v))
    mad = float(np.median(np.abs(v - med))) * 1.4826
    return med, max(mad, 1e-6)


def rotular(trechos):
    """Acrescenta a cada trecho `z` (comparado com o próprio arquivo) e `leitura` (frase curta em português).
    Os rótulos descrevem ENERGIA e FORMA da fala; o sentido (ironia, emoção) fica para o Claude, que lê
    texto e prosódia lado a lado."""
    base = {}
    for k in ("volume_db", "tom_hz", "faixa_st", "silabas_s"):
        base[k] = _robusto([t.get(k) for t in trechos])
    pisos = {"volume_db": 2.0, "tom_hz": 8.0, "faixa_st": 1.0, "silabas_s": 0.5}  # MAD mínimo com sentido
    for t in trechos:
        z = {}
        for k, (med, mad) in base.items():
            if med is not None and t.get(k) is not None:
                z[k] = round((t[k] - med) / max(mad, pisos[k]), 1)
        t["z"] = z
        lei = []
        zv, zt, zr, zf = z.get("volume_db", 0), z.get("tom_hz", 0), z.get("silabas_s", 0), z.get("faixa_st", 0)
        energia = (zv + zt + zr + 0.5 * zf) / 3.5  # excitação: volume, tom, ritmo e variação juntos
        t["energia"] = round(energia, 1)
        if energia >= 1.2:
            lei.append("energia ALTA (ênfase forte, empolgação ou irritação)")
        elif energia >= 0.6:
            lei.append("energia acima do normal (ênfase/animação)")
        elif energia <= -1.0:
            lei.append("energia BAIXA (calmo, cansado, desanimado ou confidencial)")
        elif energia <= -0.5:
            lei.append("energia abaixo do normal (mais contido)")

        def grau(v, mais, menos):
            if v >= 2:
                return "bem " + mais
            if v >= 1:
                return "um pouco " + mais
            if v <= -2:
                return "bem " + menos
            if v <= -1:
                return "um pouco " + menos
            return None
        for v, mais, menos in ((zv, "mais alto", "mais baixo"), (zt, "mais agudo", "mais grave"),
                               (zr, "mais rápido", "mais lento")):
            g = grau(v, mais, menos)
            if g:
                lei.append(g)
        if zf >= 1.5:
            lei.append("entonação muito variada (expressivo)")
        elif zf <= -1.5 and t.get("tom_hz"):
            lei.append("entonação monótona")
        fs = t.get("final_st_s")
        if fs is not None:
            if fs >= 6:
                lei.append("final subindo (pergunta ou frase em aberto)")
            elif fs <= -6:
                lei.append("final descendo (afirmação, fechamento)")
        if t.get("maior_pausa_s", 0) >= 0.7 or t.get("pausas", 0) >= 3 or \
                re.search(r"\b(é+|hum+|ahn+|ãh+|tipo assim|sei lá)\b[.…,]", t.get("texto") or "", re.I):
            lei.append("pausas/hesitação")
        if t.get("volume_db") is not None and t["volume_db"] > -6 and zv >= 2:
            lei.append("possível grito")
        t["leitura"] = "; ".join(lei) or "neutro para este falante"
    return trechos, {k: (round(v[0], 1) if v[0] is not None else None) for k, v in base.items()}


def eventos(x, taxa=TAXA, janela=1.0, f0=None, db=None):
    """Classe sonora grosseira por janela de 1 s: silencio | fala | musica | fundo (trilha/ambiente sem voz) |
    ruido (aplauso, vento, multidão — espectro plano).
    Heurísticas: fala tem modulação silábica (3–7 Hz) no envelope e voz intermitente; música tem voz/harmonia
    sustentada e envelope estável; ruído é espectralmente plano."""
    import numpy as np
    n = int(janela * taxa)
    db = energia_db(x) if db is None else db  # o analisar já calculou: não refazer o YIN (metade do tempo)
    f0 = f0_yin(x) if f0 is None else f0
    piso, topo = (float(v) for v in np.percentile(db, [5, 95])) if db.size else (-90.0, -90.0)
    corte = max(min(piso + 6, topo - 20), -50)  # relativo ao pico também: volume constante não é silêncio
    out = []
    for i in range(0, max(x.size - n + 1, 1), n):
        seg = x[i:i + n]
        if seg.size < n // 2:
            break
        a, b = i // SALTO, (i + n) // SALTO
        e, f = db[a:b], f0[a:b]
        nivel = float(np.percentile(e, 90)) if e.size else -90
        if nivel < corte:
            out.append("silencio")
            continue
        esp = np.abs(np.fft.rfft(seg * np.hanning(seg.size))) + 1e-9
        plano = float(np.exp(np.mean(np.log(esp))) / np.mean(esp))
        voz = float(np.mean(f > 0)) if f.size else 0
        env = e - np.mean(e)
        modf = np.abs(np.fft.rfft(env))
        fr = np.fft.rfftfreq(env.size, 0.01)
        sil = float(modf[(fr >= 3) & (fr <= 7)].sum() / (modf[(fr > 0.5) & (fr <= 20)].sum() + 1e-9))
        # ruído de verdade (aplauso, chiado, vento): espectro MUITO plano, sem voz e sem ritmo de sílaba.
        # Com 0,35 a fala comprimida com trilha por baixo (YouTube, anúncio) virava "ruido" (M7, PC 17/12)
        if plano > 0.6 and voz < 0.15 and sil < 0.45:
            out.append("ruido")
        elif voz > 0.75 and sil < 0.35:
            out.append("musica")
        elif voz > 0.1:
            out.append("fala")
        else:
            out.append("fundo")  # som sem voz nem planura de ruído: trilha/ambiente entre as falas
    return out


def com_fala(rotulos, segmentos, janela=1.0, minimo=0.3):
    """Marca como "fala" as janelas em que a transcrição tem palavras (≥ `minimo` s). A transcrição sabe onde
    há fala mesmo com trilha por baixo, que engana as heurísticas de espectro (M7)."""
    coberto = [0.0] * len(rotulos)
    for s in segmentos or []:
        partes = [(w["ini"], w["fim"]) for w in s.get("palavras") or [] if isinstance(w, dict)] or \
                 ([(s["ini"], s["fim"])] if s.get("texto") else [])
        for a, b in partes:
            i = int(a // janela)
            while i < len(rotulos) and i * janela < b:
                coberto[i] += max(0.0, min(b, (i + 1) * janela) - max(a, i * janela))
                i += 1
    return ["fala" if c >= minimo and r != "silencio" else r for r, c in zip(rotulos, coberto)]


def resumir_eventos(rotulos, janela=1.0):
    """[(classe, ini, fim)] juntando janelas iguais vizinhas."""
    out = []
    for i, r in enumerate(rotulos):
        if out and out[-1][0] == r:
            out[-1][2] = (i + 1) * janela
        else:
            out.append([r, i * janela, (i + 1) * janela])
    return [(r, round(a, 1), round(b, 1)) for r, a, b in out]
