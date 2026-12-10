"""Sala simulada para os testes do sonar da sala (capacidade `sala`). Só numpy.

O celular fica deitado na mesa, no plano z = 0; o teto está a `h` metros acima dele e as paredes só valem da mesa
para cima (a mesa tapa o que vai para baixo). Fontes-imagem até a 3ª ordem (paredes, teto, quinas teto-parede,
quinas de três faces, teto-mesa-teto), atraso fracionário por sinc janelado, cauda de reverberação, ruído e a
latência do gravador (0,69 s no POCO: regressão S9). Uma pessoa que respira pode ser posta a uma distância.
"""
from __future__ import annotations

import math

import numpy as np

TAXA = 48000
# posições no celular (m): eixo y = comprimento (topo = +y). Alto-falante 0 = de cima (fone), 1 = de baixo.
ALTOS = np.array([[0.004, 0.085, 0.0], [-0.010, -0.085, 0.0]])
MICS = np.array([[0.006, 0.070, 0.0], [-0.012, -0.070, 0.0]])  # 0 = de cima, 1 = de baixo (l_mic = 0,14 m)


def _girar(p, yaw):
    """Gira pontos do celular (yaw em graus, anti-horário) para a sala."""
    a = math.radians(yaw)
    rot = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    return p @ rot.T


def _imagens(fonte, paredes, h, ordem_max=3):
    """Fontes-imagem [(posição, nº de reflexões, nº no teto)]: paredes x = -esq / +dir, y = -tras / +frente, teto h.
    A mesa (z = 0) espelha junto com a fonte: teto-mesa-teto aparece em 4h."""
    esq, dir_, frente, tras = paredes
    lx, ly = esq + dir_, frente + tras
    out = []
    for qx in range(-2, 3):
        for px in (0, 1):
            nx = abs(2 * qx - px)
            X = 2 * qx * lx + (1 - 2 * px) * (fonte[0] + esq) - esq
            for qy in range(-2, 3):
                for py in (0, 1):
                    ny = abs(2 * qy - py)
                    Y = 2 * qy * ly + (1 - 2 * py) * (fonte[1] + tras) - tras
                    for nz in (0, 1, 2):  # 0 = direto, 1 = teto, 2 = teto-mesa-teto
                        if nx + ny + nz > ordem_max:
                            continue
                        Z = 2 * h * nz
                        out.append((np.array([X, Y, Z]), nx + ny + nz, nz))
    return out


def _sinc_frac(n, atraso, amp, ir, meia=24):
    i0 = int(math.floor(atraso))
    k = np.arange(i0 - meia + 1, i0 + meia + 1)
    k = k[(k >= 0) & (k < n)]
    if len(k):
        x = k - atraso
        w = 0.5 * (1 + np.cos(np.pi * x / (meia + 1)))
        ir[k] += amp * np.sinc(x) * w


def resposta(alto, mic, paredes, h, c=343.2, taxa=TAXA, beta=0.8, beta_teto=0.85, dur=0.9, rt=0.8,
             objetos=(), cauda_db=-22.0, semente=0, ganho_cima=None, ganho_direto=0.1):
    """IR de um alto-falante (posição) até um microfone: fontes-imagem + objetos pontuais + cauda difusa."""
    n = int(dur * taxa)
    ir = np.zeros(n)
    for pos, nref, nteto in _imagens(alto, paredes, h):
        d = float(np.linalg.norm(pos - mic))
        a = (beta ** (nref - nteto)) * (beta_teto ** nteto) / max(d, 0.01)
        if nref == 0:
            a *= ganho_direto  # o caminho direto pelo corpo do celular é mais fraco que entre pontos no ar
        if ganho_cima is not None and nteto > 0:
            a *= ganho_cima
        _sinc_frac(n, d / c * taxa, a, ir)
    for (pos, refl) in objetos:  # espalhador pontual: alto-falante → objeto → microfone
        d = float(np.linalg.norm(pos - alto) + np.linalg.norm(pos - mic))
        _sinc_frac(n, d / c * taxa, refl / max(float(np.linalg.norm(pos - alto) * np.linalg.norm(pos - mic)), 1e-3), ir)
    rng = np.random.default_rng(semente)
    t = np.arange(n) / taxa
    ini = int(0.012 * taxa)
    cauda = rng.standard_normal(n) * np.exp(-6.9 * t / rt) * (10 ** (cauda_db / 20)) * 0.2
    cauda[:ini] = 0
    return ir + cauda


def gravar(x, irs, latencia_s=0.69, ruido_dbfs=-75.0, taxa=TAXA, semente=1, extra=None):
    """Gravação dos dois microfones: soma dos dois alto-falantes por suas IRs, com latência e ruído."""
    n = len(x) + int(latencia_s * taxa) + int(1.0 * taxa)
    y = np.zeros((n, 2))
    L = int(latencia_s * taxa)
    for m in range(2):
        acc = np.zeros(n)
        for s in range(2):
            h = irs[s][m]
            k = 1 << int(math.ceil(math.log2(len(x) + len(h))))
            v = np.fft.irfft(np.fft.rfft(x[:, s], k) * np.fft.rfft(h, k), k)[:len(x) + len(h) - 1]
            m_ = min(len(v), n - L)
            acc[L:L + m_] += v[:m_]
        y[:, m] = acc
    if extra is not None:
        e = extra(L)
        y[:len(e)] += e[:n]
    y = y / (np.max(np.abs(y)) + 1e-12) * 0.5
    rng = np.random.default_rng(semente)
    y = y + rng.standard_normal(y.shape) * 10 ** (ruido_dbfs / 20)
    return np.round(y * 32767) / 32768


def pessoa_respirando(x, agenda, blocos, pos_alto, pos_mic, alvo, taxa=TAXA, c=343.2, refl=0.08,
                      amp=0.004, hz=0.3, ib_mov=None):
    """Eco de uma pessoa que respira em `alvo` (movimento de `amp` m), só no trem de chirps do movimento."""
    def gerar(L):
        n = len(x) + L + taxa
        y = np.zeros((n, 2))
        for (ib, canal, s) in agenda:
            if blocos[ib]["tipo"] != "chirp" or (ib_mov is not None and ib != ib_mov):
                continue
            b = blocos[ib]
            seg = x[s:s + int(b["dur"] * taxa) + 2, 0]
            t = s / taxa
            desloc = amp * math.sin(2 * math.pi * hz * t)
            for m in range(2):
                for a in range(2):
                    p = alvo + np.array([0.0, 0.0, 0.0])
                    direcao = (p - pos_mic[m]) / np.linalg.norm(p - pos_mic[m])
                    pp = p + desloc * direcao
                    d = float(np.linalg.norm(pp - pos_alto[a]) + np.linalg.norm(pp - pos_mic[m]))
                    atraso = d / c * taxa
                    i0 = L + s + int(math.floor(atraso))
                    fr = atraso - math.floor(atraso)
                    g = refl / (np.linalg.norm(pp - pos_alto[a]) * np.linalg.norm(pp - pos_mic[m]))
                    v = (1 - fr) * seg + fr * np.concatenate([[0.0], seg[:-1]])
                    v = v * g * (1 + 0.3 * math.sin(2 * math.pi * hz * t + 1.0))
                    y[i0:i0 + len(v), m] += v[:max(0, min(len(v), n - i0))]
        return y
    return gerar


def simular(blocos, montar_sinal, paredes=(2.9, 3.4, 3.2, 2.6), h=2.06, yaw=0.0, latencia_s=0.69, c=343.2,
            objetos=(), pessoa=None, ruido_dbfs=-75.0, semente=1, ganho_cima=(1.0, 0.6)):
    """Grava o sinal do sonar numa sala de paredes (esq, dir, frente, trás) em relação ao celular e teto h.
    `yaw` gira o celular (graus, anti-horário). Devolve (gravação, agenda, sinal)."""
    x, agenda = montar_sinal(blocos)
    altos, mics = _girar(ALTOS, yaw), _girar(MICS, yaw)
    objs = [(np.array(p, float), r) for p, r in objetos]
    irs = [[resposta(altos[s], mics[m], paredes, h, c=c, objetos=objs, semente=10 * s + m,
                     ganho_cima=ganho_cima[s]) for m in range(2)] for s in range(2)]
    extra = None
    if pessoa is not None:
        extra = pessoa_respirando(x, agenda, blocos, altos, mics, np.array(pessoa, float), c=c)
    return gravar(x, irs, latencia_s, ruido_dbfs, semente=semente, extra=extra), agenda, x
