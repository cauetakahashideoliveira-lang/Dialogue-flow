"""Sonar da sala, parte do sinal: varreduras, resposta ao impulso, ecos com distância e direção, movimento.

Só numpy (roda no celular e nos testes). O celular fica deitado na mesa: alto-falante 0 = de cima (fone de ouvido),
1 = de baixo; microfone 0 = de cima, 1 = de baixo. "kappa" é o cosseno do ângulo entre o eco e o comprimento do
celular: +1 vem da frente (topo), -1 de trás (lado do conector), 0 de lado ou de cima.
"""
import math
import wave

import numpy as np

TAXA = 48000
# varreduras alternando os alto-falantes (geometria) + trem de chirps nos dois (o que se mexe entre um e outro)
BLOCOS_COMPLETO = [
    {"nome": "us", "tipo": "var", "f1": 16000.0, "f2": 20500.0, "banda": (16000.0, 20500.0), "janela": "bh",
     "dur": 0.4, "periodo": 0.75, "reps": 5, "amp": 0.7},
    {"nome": "au", "tipo": "var", "f1": 1500.0, "f2": 21500.0, "banda": (2000.0, 20500.0), "janela": "mf",
     "dur": 0.5, "periodo": 0.9, "reps": 3, "amp": 0.35},
    {"nome": "mov", "tipo": "chirp", "f1": 16000.0, "f2": 20500.0, "banda": (16000.0, 20500.0), "janela": "bh",
     "dur": 0.008, "periodo": 0.05, "n": 160, "amp": 0.7},
]
# discreto: só a faixa de 16–20,5 kHz, que quase ninguém ouve (a direção sai menos precisa)
BLOCOS_DISCRETO = [BLOCOS_COMPLETO[0], BLOCOS_COMPLETO[2]]
LEAD, GAP = 0.3, 0.5
L_MIC = 0.14        # m entre os microfones (POCO X8 Pro Max, calibrado nos ecos de 10/12)
D_ADJ = 0.015       # m entre alto-falante e microfone da mesma ponta
U_ALTO = 0.08       # m do centro do celular a cada alto-falante (só afina a busca; a soma dos 4 pares não depende)
MAX_ATRASO_S = 2.0  # pausa do gravador (0,5 s) + latência de saída: 0,62–0,69 s no POCO (regressão S9)
MIN_ECOS_PRINCIPAL = 3  # a banda audível dá a geometria enquanto achar ao menos isto de ecos (regressão S18)


def velocidade_som(temp_c=None):
    """m/s no ar seco. 20 °C → 343,2; 30 °C → 349,1 (1 °C ≈ 0,17 % na distância)."""
    t = 20.0 if temp_c is None else float(temp_c)
    return 331.3 * math.sqrt(1.0 + t / 273.15)


def _tukey(n, frac):
    w = np.ones(n)
    k = max(1, int(n * frac / 2))
    r = 0.5 * (1 - np.cos(np.pi * np.arange(k) / k))
    w[:k] = r
    w[-k:] = r[::-1]
    return w


def modelo(b, taxa=TAXA):
    t = np.arange(int(b["dur"] * taxa)) / taxa
    d, f1, f2 = b["dur"], b["f1"], b["f2"]
    if b["tipo"] == "var":
        k = math.log(f2 / f1)
        return np.sin(2 * np.pi * f1 * d / k * (np.exp(t / d * k) - 1)) * _tukey(len(t), 0.06)
    return np.sin(2 * np.pi * (f1 * t + (f2 - f1) / (2 * d) * t ** 2)) * _tukey(len(t), 0.3)


def montar_sinal(blocos=BLOCOS_COMPLETO, taxa=TAXA):
    """Sinal estéreo e agenda [(bloco, canal, início)]: canal 0/1 = um alto-falante, 2 = os dois."""
    agenda, pos = [], int(LEAD * taxa)
    total = pos + int(LEAD * taxa)
    for b in blocos:
        n = 2 * b["reps"] if b["tipo"] == "var" else b["n"]
        total += n * int(b["periodo"] * taxa) + int(GAP * taxa)
    x = np.zeros((total, 2))
    for ib, b in enumerate(blocos):
        m = modelo(b, taxa)
        per = int(b["periodo"] * taxa)
        n = 2 * b["reps"] if b["tipo"] == "var" else b["n"]
        for i in range(n):
            s = pos + i * per
            if b["tipo"] == "var":
                x[s:s + len(m), i % 2] += b["amp"] * m
                agenda.append((ib, i % 2, s))
            else:
                x[s:s + len(m), :] += b["amp"] * m[:, None]
                agenda.append((ib, 2, s))
        pos += n * per + int(GAP * taxa)
    return x, agenda


def salvar_raw(x, caminho):
    np.clip(np.round(x * 32767), -32768, 32767).astype("<i2").tofile(caminho)


def ler_wav(caminho):
    with wave.open(caminho) as w:
        n, ch, taxa = w.getnframes(), w.getnchannels(), w.getframerate()
        d = np.frombuffer(w.readframes(n), "<i2").astype(np.float64).reshape(-1, ch) / 32768.0
    return d, taxa


def _janela(f, banda, tipo):
    f1, f2 = banda
    m = np.zeros_like(f)
    z = (f >= f1) & (f <= f2)
    x = (f[z] - f1) / (f2 - f1)
    if tipo == "bh":  # lóbulos laterais ~-90 dB: banda estreita
        a0, a1, a2, a3 = 0.35875, 0.48829, 0.14128, 0.01168
        m[z] = a0 - a1 * np.cos(2 * np.pi * x) + a2 * np.cos(4 * np.pi * x) - a3 * np.cos(6 * np.pi * x)
    else:  # banda larga: plano no meio, bordas em cosseno de 1,5 kHz
        borda = 1500.0 / (f2 - f1)
        w = np.ones(int(z.sum()))
        e, s = x < borda, x > 1 - borda
        w[e] = 0.5 * (1 - np.cos(np.pi * x[e] / borda))
        w[s] = 0.5 * (1 - np.cos(np.pi * (1 - x[s]) / borda))
        m[z] = w
    return m


def deconv_analitico(y, mod, banda, tipo, taxa=TAXA, eps=1e-3):
    """Resposta ao impulso analítica (complexa) de y para o sinal `mod`, só na banda."""
    n = 1 << int(math.ceil(math.log2(len(y) + len(mod))))
    Y, X = np.fft.rfft(y, n), np.fft.rfft(mod, n)
    f = np.fft.rfftfreq(n, 1 / taxa)
    if tipo == "mf":  # filtro casado: melhor relação sinal/ruído
        H = Y * np.conj(X) / np.max(np.abs(X) ** 2) * _janela(f, banda, "tukey")
    else:
        H = Y * np.conj(X) / (np.abs(X) ** 2 + eps * np.max(np.abs(X) ** 2)) * _janela(f, banda, tipo)
    cheio = np.zeros(n, complex)
    cheio[:len(H)] = H
    cheio[1:len(H) - 1] *= 2
    return np.fft.ifft(cheio)[:len(y)]


def parabola(v, i):
    """Posição fracionária do máximo em i (interpolação de 3 pontos)."""
    if 0 < i < len(v) - 1:
        a, b, c = v[i - 1], v[i], v[i + 1]
        d = a - 2 * b + c
        if d < 0:
            return i + 0.5 * (a - c) / d
    return float(i)


def picos(v, minimo, prom, janela):
    """Máximos locais acima de `minimo` com proeminência >= `prom` (dentro de ±janela amostras)."""
    out, n = [], len(v)
    for i in range(1, n - 1):
        if v[i] < minimo or v[i] < v[i - 1] or v[i] <= v[i + 1]:
            continue
        a, b = max(0, i - janela), min(n - 1, i + janela)
        lo, mn_l = i, v[i]
        while lo > a and v[lo - 1] <= v[i]:
            lo -= 1
            mn_l = min(mn_l, v[lo])
        hi, mn_r = i, v[i]
        while hi < b and v[hi + 1] <= v[i]:
            hi += 1
            mn_r = min(mn_r, v[hi])
        if v[i] - max(mn_l, mn_r) >= prom:
            out.append(i)
    return out


def achar_deslocamento(hs, onsets, taxa=TAXA, max_atraso_s=MAX_ATRASO_S, com_nitidez=False):
    """Onde a agenda começa na gravação: pente das varreduras contra a energia das respostas.
    Procura até `max_atraso_s`: com 0,6 s a latência real do POCO (0,62–0,69 s) ficava de fora (S9)."""
    E = sum(np.abs(h) ** 2 for h in hs)
    smax = max(onsets)
    pente = np.zeros(len(E))
    pente[list(onsets)] = 1.0
    n = 1 << int(math.ceil(math.log2(2 * len(E))))
    corr = np.fft.irfft(np.fft.rfft(E, n) * np.conj(np.fft.rfft(pente, n)), n)
    lim = min(len(E) - smax, int(max_atraso_s * taxa) + 1)
    trecho = corr[:max(1, lim)]
    o = int(np.argmax(trecho))
    if com_nitidez:  # pico do pente sobre o típico: ~1 quando o bloco é só ruído, muito mais com o som direto
        return o, float(trecho[o] / (np.median(np.abs(trecho)) + 1e-30))
    return o


def deslocamento_blocos(hs_de, agenda, blocos, taxa=TAXA, max_atraso_s=MAX_ATRASO_S):
    """O atraso da agenda pelo bloco de varredura de pente mais nítido: (amostras, nitidez, índice do bloco).

    `hs_de(ib)` dá as respostas (uma por microfone) do bloco ib. Regressão S13: o atraso saía só do 1º bloco
    (16–20,5 kHz); num aparelho que não toca acima de ~14 kHz esse bloco é só ruído e todas as bandas se perdiam."""
    melhor = None
    for ib, b in enumerate(blocos):
        onsets = [s for (j, _, s) in agenda if j == ib]
        if b.get("tipo") != "var" or not onsets:
            continue
        o, nitidez = achar_deslocamento(hs_de(ib), onsets, taxa, max_atraso_s, com_nitidez=True)
        if melhor is None or nitidez > melhor[1]:
            melhor = (o, nitidez, ib)
    return melhor


def _segmentos(hs, agenda, o, ib, canal, pre, pos):
    out = []
    for (j, c, s) in agenda:
        if j == ib and c == canal and o + s - pre >= 0 and o + s + pos <= len(hs[0]):
            out.append(np.array([h[o + s - pre:o + s + pos] for h in hs]))
    return out


def _atraso_mics(a, b, centro, meia, lmax):
    """Atraso (amostras) do microfone b em relação ao a no eco em `centro`: correlação dos envelopes."""
    i0, i1 = max(0, int(centro - meia)), min(len(a), int(centro + meia) + 1)
    if i1 - i0 < 8:
        return None, 0.0
    x = a[i0:i1] - a[i0:i1].mean()
    lags = np.arange(-lmax, lmax + 1)
    cc = np.zeros(len(lags))
    for k, L in enumerate(lags):
        j0, j1 = i0 + L, i1 + L
        if j0 < 0 or j1 > len(b):
            continue
        y = b[j0:j1] - b[j0:j1].mean()
        den = math.sqrt(float(np.dot(x, x)) * float(np.dot(y, y))) + 1e-30
        cc[k] = float(np.dot(x, y)) / den
    k = int(np.argmax(cc))
    return float(lags[0] + parabola(cc, k)), float(cc[k])


def _feixe(pot, td, rs, ks, taxa, c, l_mic, u_alto):
    """Soma atrasada dos quatro pares alto-falante→microfone para cada (distância, kappa) da grade.

    Caminho do eco do alto-falante s ao microfone m: 2r - kappa*(u_s + u_m) (u = posição ao longo do celular).
    Na distância certa, os quatro picos se alinham; somar os quatro cancela o viés de cada par."""
    S = np.zeros((len(rs), len(ks)))
    for k, mics in pot.items():
        u_s = u_alto if k == 0 else -u_alto
        for m, e in enumerate(mics):
            u_m = l_mic / 2 if m == 0 else -l_mic / 2
            P = 2 * rs[:, None] - ks[None, :] * (u_s + u_m)
            t = td[k] + (P - D_ADJ) * taxa / c
            S += np.interp(t, np.arange(len(e)), e, left=0.0, right=0.0)
    return S


def ecos_banda(seg, taxa, c, l_mic=L_MIC, delta=0.0, r_max=8.5, prom_db=3.0, u_alto=None):
    """Ecos de uma banda. seg[alto-falante] = lista de repetições [mic][amostras], já alinhadas no início.

    1) acha os ecos na soma dos microfones (suavizada na largura da linha de microfones, para não partir o eco em
    dois); 2) direção pelo atraso entre os microfones, em cada alto-falante; 3) distância refinada pela soma
    atrasada dos quatro pares (sem o viés de até ±8 cm que a soma simples tem nos ecos da frente e de trás)."""
    u_alto = U_ALTO if u_alto is None else u_alto
    pre = int(0.004 * taxa)
    media = {k: np.mean(v, axis=0) for k, v in seg.items() if v}
    nch = next(iter(media.values())).shape[0]
    lmc = l_mic / c * taxa  # amostras entre os microfones
    meia_l = int(math.ceil(lmc)) + 4
    dr = 0.0025
    grade = np.arange(0.3, r_max, dr)
    soma, ref, td, env, pot = np.zeros(len(grade)), {}, {}, {}, {}
    for k, m in media.items():
        e = np.abs(m) ** 2
        ruido = np.mean(e[:, :pre - int(0.001 * taxa)], axis=1) + 1e-30
        adj = k if nch > 1 else 0  # microfone da mesma ponta do alto-falante
        j = int(np.argmax(np.abs(m[adj, :pre + int(0.003 * taxa)])))
        td[k] = parabola(np.abs(m[adj]), j)
        norm = e / ruido[:, None]
        pot[k] = list(np.sqrt(norm))  # amplitude: com potência um par forte manda na soma e a direção se perde
        tot = np.sum(norm, axis=0)
        larg = max(1, int(round(lmc)) + 1)
        suave = np.convolve(tot, np.ones(larg) / larg, mode="same")
        env[k] = np.abs(m)
        t = td[k] + (2 * grade - D_ADJ) * taxa / c
        ok = t < len(suave) - 1
        v = np.zeros(len(grade))
        v[ok] = np.interp(t[ok], np.arange(len(suave)), suave)
        soma += v
        ref[k] = float(np.abs(m[adj, j]) ** 2 / ruido[adj])
    soma /= len(media)
    db = 10 * np.log10(np.maximum(soma, 1e-12))
    ref_db = 10 * math.log10(np.mean(list(ref.values())))
    idx = [i for i in picos(db, 10.0, prom_db, int(0.3 / dr)) if grade[i] >= 0.45 and db[i] - ref_db > -80]
    ks_grade = np.linspace(-1.0, 1.0, 41)
    ecos = []
    for i in idx:
        r0 = float(grade[0] + parabola(db, i) * dr)
        kap, ks, niveis = None, {}, {}
        for k in media:
            t = td[k] + (2 * r0 - D_ADJ) * taxa / c
            niveis[k] = round(10 * math.log10(max(float(np.max(np.abs(media[k][:, max(0, int(t) - meia_l):int(t) + meia_l + 1]) ** 2)), 1e-30)), 1)
            if nch > 1:
                mu, q = _atraso_mics(env[k][0], env[k][1], t, meia_l + 6, meia_l)
                if mu is not None and q > 0.4:
                    ks[k] = ((mu - delta) / lmc, q)
        if ks:
            kap = float(np.average([v for v, _ in ks.values()], weights=[q for _, q in ks.values()]))
        r = r0
        if nch > 1 and len(media) == 2:
            # a soma dos 4 pares fixa bem a distância; a direção dela é rasa (ruído da cauda), então o kappa vem do
            # atraso entre os microfones e a busca fica perto dele
            kk = ks_grade if kap is None else ks_grade[np.abs(ks_grade - kap) <= 0.3]
            rs = np.arange(r0 - 0.09, r0 + 0.09, 0.001)
            S = _feixe(pot, td, rs, kk, taxa, c, l_mic, u_alto)
            a, b = np.unravel_index(int(np.argmax(S)), S.shape)
            r = float(rs[0] + parabola(S[:, b], a) * 0.001)
        confiavel = len(ks) == 2 and abs(list(ks.values())[0][0] - list(ks.values())[1][0]) <= 0.35
        ecos.append({"r": round(r, 3), "r_soma": round(r0, 3), "nivel": round(float(db[i] - ref_db), 1),
                     "kappa": None if kap is None else round(max(-1.0, min(1.0, kap)), 2),
                     "confiavel": bool(confiavel), "alto": {str(k): v for k, v in niveis.items()}})
    # quanto o alto-falante de cima (virado para o teto) favorece cada eco, relativo à mediana: pista de "em cima"
    if ecos and all("0" in e["alto"] and "1" in e["alto"] for e in ecos):
        dif = [e["alto"]["0"] - e["alto"]["1"] for e in ecos]
        med = float(np.median(dif))
        for e, d in zip(ecos, dif):
            e["cima_db"] = round(d - med, 1)
    return ecos, {"ref_snr_db": round(ref_db, 1), "l_mic_amostras": round(lmc, 2)}


def coerencia(seg, taxa):
    """Quanto cada repetição se parece com a média nos primeiros 30 ms (1 = cena parada)."""
    out = {}
    j = int(0.034 * taxa)
    for k, v in seg.items():
        if not v:
            continue
        m = np.mean(v, axis=0)[:, :j]
        out[str(k)] = [round(float(abs(np.vdot(m.ravel(), s[:, :j].ravel())) /
                                   (np.linalg.norm(m) * np.linalg.norm(s[:, :j]) + 1e-30)), 3) for s in v]
    return out


def rt60(seg, taxa):
    """Tempo de reverberação (Schroeder, trecho de -5 a -25 dB)."""
    e2 = None
    for v in seg.values():
        for s in v:
            p = np.sum(np.abs(s) ** 2, axis=0)
            e2 = p if e2 is None else e2 + p
    if e2 is None:
        return None
    e2 = e2[int(0.008 * taxa):]
    nz = np.mean(e2[-int(0.03 * taxa):])
    sch = np.cumsum(np.maximum(e2 - nz, 0)[::-1])[::-1]
    sdb = 10 * np.log10(np.maximum(sch / max(sch[0], 1e-30), 1e-12))
    tt = np.arange(len(sdb)) / taxa
    msk = (sdb <= -5) & (sdb >= -25)
    if msk.sum() < 50:
        return None
    inc = np.polyfit(tt[msk], sdb[msk], 1)[0]
    return round(float(-60 / inc), 3) if inc < 0 else None


def movimento(hs, agenda, o, ib, b, taxa, c, l_mic=L_MIC, delta=0.0):
    """O que muda de um chirp para o outro: pessoas (respiração, gestos, andar). Devolve perfil e picos."""
    onc = [s for (j, cc, s) in agenda if j == ib]
    prec = int(0.004 * taxa)
    posc = int(b["periodo"] * taxa) - prec
    fr = []
    for h in hs:
        q = np.array([h[o + s - prec:o + s + posc] for s in onc if o + s - prec >= 0 and o + s + posc <= len(h)])
        if len(q) < 20:
            return None
        fr.append(q[1:])  # o 1º quadro não tem a cauda do anterior
    nch = len(fr)
    media = [f.mean(axis=0) for f in fr]
    t0 = parabola(np.abs(media[0]), int(np.argmax(np.abs(media[0][:prec + int(0.003 * taxa)]))))
    res = [f - m for f, m in zip(fr, media)]
    base = [np.mean(np.abs(r[:, :prec - int(0.0005 * taxa)]) ** 2) + 1e-30 for r in res]
    pot = np.mean([np.mean(np.abs(r) ** 2, axis=0) / bs for r, bs in zip(res, base)], axis=0)
    r_ax = (np.arange(len(pot)) - t0) * c / (2 * taxa)
    passo = 0.05
    bins = np.arange(0.2, 8.0, passo)
    db = np.array([10 * math.log10(max(float(np.mean(pot[(r_ax >= x - passo / 2) & (r_ax < x + passo / 2)])), 1e-12))
                   if np.any((r_ax >= x - passo / 2) & (r_ax < x + passo / 2)) else -120.0 for x in bins])
    piso = float(np.median(db))
    lmc = l_mic / c * taxa
    meia = int(math.ceil(lmc)) + 4
    achados = []
    for i in picos(db, piso + 3.0, 2.0, int(0.4 / passo)):
        r = float(bins[0] + parabola(db, i) * passo)
        idx = t0 + 2 * r * taxa / c
        kap = None
        if nch > 1:
            a = np.mean(np.abs(res[0]), axis=0)
            bb = np.mean(np.abs(res[1]), axis=0)
            mu, q = _atraso_mics(a, bb, idx, meia + 8, meia)
            if mu is not None and q > 0.4:
                kap = round(max(-1.0, min(1.0, (mu - delta) / lmc)), 2)
        # ritmo: potência do resíduo nesse ponto, quadro a quadro (20 por segundo)
        j = int(round(idx))
        serie = np.mean([np.abs(rr[:, max(0, j - 3):j + 4]) ** 2 for rr in res], axis=(0, 2))
        serie = serie - serie.mean()
        esp = np.abs(np.fft.rfft(serie * np.hanning(len(serie))))
        fq = np.fft.rfftfreq(len(serie), b["periodo"])
        ok = (fq >= 0.1) & (fq <= 3.0)
        ritmo = round(float(fq[ok][int(np.argmax(esp[ok]))]), 2) if ok.any() else None
        achados.append({"r": round(r, 2), "db": round(float(db[i] - piso), 1), "kappa": kap, "ritmo_hz": ritmo})
    achados.sort(key=lambda p: -p["db"])
    return {"r0": float(bins[0]), "passo": passo, "db": [round(float(v - piso), 1) for v in db], "picos": achados[:8]}


def escolher_principal(ecos_por_banda, preferida="au", minimo=MIN_ECOS_PRINCIPAL):
    """A banda que dá a geometria: a preferida (a audível) enquanto tiver ecos acima do ruído; senão a que tiver mais.
    Em 11/12, com ruído de fundo de 5 a 9 kHz a −47 dBFS, nenhum eco da banda audível passou 10 dB acima dele e a
    previsão saiu vazia, com 18 a 26 ecos repetidos na banda de 16–20,5 kHz (regressão S18).
    Devolve (banda, motivo); o motivo é None quando a preferida vale."""
    cont = {n: len(e) for n, e in (ecos_por_banda or {}).items() if e is not None}
    if not cont or preferida not in cont:
        return (max(cont, key=lambda n: cont[n]) if cont and preferida not in cont else preferida), None
    melhor = max(cont, key=lambda n: (cont[n], n == preferida))
    if cont[preferida] >= minimo or melhor == preferida or cont[melhor] <= cont[preferida]:
        return preferida, None
    return melhor, (f"a banda {preferida} achou {cont[preferida]} eco(s) acima do ruído e a {melhor}, "
                    f"{cont[melhor]}: a geometria usa a {melhor}")


def analisar(d, agenda, taxa=TAXA, blocos=BLOCOS_COMPLETO, c=343.2, l_mic=L_MIC, delta=0.0):
    """Gravação [amostras][mics] → ecos (distância, direção, nível), reverberação, movimento e qualidade."""
    nch = d.shape[1]
    feitas = {}

    def hs_de(ib):  # cada bloco é deconvoluído uma vez só (o atraso e a análise usam as mesmas respostas)
        if ib not in feitas:
            b = blocos[ib]
            feitas[ib] = [deconv_analitico(d[:, m], modelo(b, taxa), b["banda"], b["janela"], taxa)
                          for m in range(nch)]
        return feitas[ib]
    ref = deslocamento_blocos(hs_de, agenda, blocos, taxa)
    if ref is None:  # sem bloco de varredura: o pente do 1º bloco, como antes
        ref = (achar_deslocamento(hs_de(0), [s for (j, cc, s) in agenda if j == 0], taxa), None, 0)
    o = ref[0]
    out = {"deslocamento_s": round(o / taxa, 4), "deslocamento_de": blocos[ref[2]]["nome"],
           "canais": nch, "c": round(c, 1), "bandas": {}}
    pre = int(0.004 * taxa)
    principal = None
    for ib, b in enumerate(blocos):
        hs = hs_de(ib)
        feitas.pop(ib, None)  # libera a memória do bloco depois de usado
        if b["tipo"] == "var":
            pos = int(min(0.35, b["periodo"] - b["dur"] - 0.02) * taxa)
            seg = {k: _segmentos(hs, agenda, o, ib, k, pre, pos) for k in (0, 1)}
            if not seg[0] or not seg[1]:
                out["bandas"][b["nome"]] = {"erro": "varreduras não encontradas"}
                continue
            curto = {k: [s[:, :pre + int(0.06 * taxa)] for s in v] for k, v in seg.items()}
            ecos, q = ecos_banda(curto, taxa, c, l_mic, delta)
            q.update({"rt60_s": rt60(seg, taxa), "coerencia": coerencia(seg, taxa)})
            out["bandas"][b["nome"]] = {"ecos": ecos, "qualidade": q}
            if principal is None or b["nome"] == "au":
                principal = b["nome"]
        else:
            out["mov"] = movimento(hs, agenda, o, ib, b, taxa, c, l_mic, delta)
    if principal is not None:  # a audível, se tiver ecos; senão a banda que tiver mais (S18)
        principal, motivo = escolher_principal({n: b["ecos"] for n, b in out["bandas"].items() if "ecos" in b},
                                               principal)
        if motivo:
            out["principal_motivo"] = motivo
    out["principal"] = principal
    out["ecos"] = out["bandas"].get(principal, {}).get("ecos", []) if principal else []
    amb = d[max(0, o - int(0.45 * taxa)):max(1, o - int(0.05 * taxa))]
    out["ambiente_dbfs"] = round(20 * math.log10(max(float(np.sqrt(np.mean(amb ** 2))), 1e-9)), 1) if len(amb) else None
    out["pico_dbfs"] = [round(20 * math.log10(max(float(np.max(np.abs(d[:, m]))), 1e-9)), 1) for m in range(nch)]
    return out
