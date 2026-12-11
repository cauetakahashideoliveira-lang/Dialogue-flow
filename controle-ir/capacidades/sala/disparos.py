"""Sonar da sala, parte dos disparos: o que volta em cada faixa de frequência, a associação dos ecos entre disparos,
a fusão robusta, o que mudou de um disparo para o outro e a resolução de cada banda. Só numpy.

Formatos:
- eco (eco.analisar): {r, r_soma, nivel, kappa, confiavel, alto, cima_db}; r em metros a partir do centro do celular.
- trilha: o mesmo retorno visto nos disparos 1…n, com no máximo um eco por disparo, e os valores de cada disparo
  (None onde não apareceu). A associação usa o atraso e a incerteza dele, nunca a amplitude parecida; o kappa só
  entra como veto. Dois picos próximos no mesmo disparo viram duas trilhas.
- resposta compacta (salvar_resposta): envelopes de cada faixa numa grade de 1 cm (4 pares alto-falante→microfone)
  e a resposta complexa da banda larga, para conferir casos ambíguos e comparar disparos.

Determinismo: fundir(d[:k]) depende só dos disparos 1…k, na ordem. Assim o estado k gravado durante a varredura é
reproduzido sem os disparos seguintes (acao=refazer).
"""
import importlib.util
import json
import math
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
TOL_ASSOC_M = 0.015      # um eco entra numa trilha se estiver a até 1,5 cm da mediana dela (picos a 3 cm se separam)
VETO_KAPPA = 0.6         # direções que diferem mais que isso (as duas confiáveis) não são o mesmo retorno
K_ATIPICO = 3.5          # escore z modificado (0,6745·|x−mediana|/MAD) acima disso = valor atípico
PISO_MAD_M = 0.002       # MAD mínimo das distâncias: abaixo de ~1 cm de desvio nada é atípico
PASSO_M = 0.01           # grade da resposta compacta
JANELA_M = 0.25          # janelas de atraso do mapa tempo × frequência
SNR_FAIXA_MIN_DB = 10.0  # som direto abaixo disso numa faixa = "faixa insuficiente" (o aparelho não toca/ouve ali)
SNR_PICO_MIN_DB = 6.0
D_ADJ = 0.015            # m entre alto-falante e microfone da mesma ponta (o mesmo do eco.py)
# subfaixas de cada bloco (a banda inteira vem primeiro: é a de melhor resolução em distância)
SUBFAIXAS = {"au": [(2000.0, 20500.0), (2000.0, 5000.0), (5000.0, 9000.0), (9000.0, 14000.0), (14000.0, 20500.0)],
             "us": [(16000.0, 20500.0)]}
# o que mudou entre disparos
Z_MOV = 4.0              # |amplitude − mediana| acima de 4× (ruído + 10 % da mediana) = mudança
JITTER_REL = 0.10        # variação relativa aceita de um disparo para o outro num eco estável
MEXEU_M = 0.008          # os ecos fortes andaram isso (mediana) = o celular se mexeu
RUIDO_SUBIU = 4.0        # ruído 6 dB acima da mediana dos disparos = interferência de banda larga
ESPALHADO = 0.30         # mudança em mais de 30 % das distâncias = banda larga, não um objeto
LIGA_M = 0.25            # mudanças em disparos seguidos a até 25 cm uma da outra = o mesmo movimento

_ECO = None


def _eco():
    """eco.py da mesma pasta (deconvolução, modelos das varreduras), carregado uma vez."""
    global _ECO
    if _ECO is None:
        spec = importlib.util.spec_from_file_location("cap_sala_eco_disparos", os.path.join(AQUI, "eco.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _ECO = m
    return _ECO


def _db(x):
    return 10.0 * math.log10(max(float(x), 1e-30))


def _mediana(v):
    s = sorted(v)
    n = len(s)
    if not n:
        return None
    return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def _r3(x):
    return None if x is None else round(float(x), 4)


# --------------------------------------------------------------------------- estatística robusta
def ida_volta_m(t_s, c=343.0):
    """Distância de um retorno de ida e volta ideal (emissor e receptor juntos): d = c·Δt/2."""
    return c * float(t_s) / 2.0


def estatisticas(valores, pesos=None, k=K_ATIPICO, piso_mad=0.0):
    """n, média, mediana, média ponderada, MAD e os atípicos (índice, valor, motivo) de uma lista de números.

    Atípico: escore z modificado 0,6745·|x − mediana|/MAD acima de k (Iglewicz e Hoaglin). `piso_mad` impede que
    um MAD quase zero marque como atípico um desvio de milímetros. Um valor perto do dobro da mediana é marcado
    também como possível 2ª ida e volta (eco duplo)."""
    v = [float(x) for x in valores]
    n = len(v)
    if not n:
        return {"n": 0}
    med = _mediana(v)
    mad = _mediana([abs(x - med) for x in v])
    media = sum(v) / n
    out = {"n": n, "media": media, "mediana": med, "mad": mad, "minimo": min(v), "maximo": max(v),
           "desvio": math.sqrt(sum((x - media) ** 2 for x in v) / n)}
    if pesos is not None and len(pesos) == n and sum(pesos) > 0:
        out["ponderada"] = sum(w * x for w, x in zip(pesos, v)) / sum(pesos)
    else:
        out["ponderada"] = media
    escala = max(mad, piso_mad)
    atip = []
    for i, x in enumerate(v):
        dev = x - med
        if escala > 0:
            z = 0.6745 * abs(dev) / escala
            fora = z > k
        else:
            z, fora = (math.inf if dev else 0.0), bool(dev)
        if not fora:
            continue
        motivo = ("tardio" if dev > 0 else "adiantado") + \
            f": {dev:+.4g} da mediana ({'∞' if z == math.inf else f'{z:.0f}'} vezes o MAD reduzido)"
        if med > 0 and abs(x / med - 2.0) <= 0.05:
            motivo += "; perto do dobro da mediana: pode ser a 2ª ida e volta (eco duplo)"
        atip.append({"indice": i, "valor": x, "motivo": motivo, "z": None if z == math.inf else round(z, 1)})
    out["atipicos"] = atip
    return out


# --------------------------------------------------------------------------- associação entre disparos e fusão
def _kappa_trilha(t, disparos):
    ks = [disparos[j][i].get("kappa") for j, i in t["membros"].items()
          if disparos[j][i].get("confiavel") and disparos[j][i].get("kappa") is not None]
    return _mediana(ks) if ks else None


def associar(disparos, tol_m=TOL_ASSOC_M, veto_kappa=VETO_KAPPA):
    """Trilhas: o mesmo retorno em vários disparos. Disparo por disparo, na ordem: cada eco vai para a trilha cuja
    mediana está mais perto (até tol_m), no máximo um eco por disparo em cada trilha; o par mais perto escolhe
    primeiro. Direções confiáveis muito diferentes vetam o par. Eco sem trilha abre uma nova."""
    trilhas = []
    for j, ecos in enumerate(disparos):
        pares = []
        for ti, t in enumerate(trilhas):
            centro = _mediana(t["rs"])
            kt = _kappa_trilha(t, disparos)
            for i, e in enumerate(ecos):
                dr = abs(float(e["r"]) - centro)
                if dr > tol_m:
                    continue
                if kt is not None and e.get("confiavel") and e.get("kappa") is not None and \
                        abs(e["kappa"] - kt) > veto_kappa:
                    continue
                pares.append((round(dr, 9), ti, i))
        pares.sort()
        usadas, usados = set(), set()
        for _, ti, i in pares:
            if ti in usadas or i in usados:
                continue
            usadas.add(ti)
            usados.add(i)
            trilhas[ti]["membros"][j] = i
            trilhas[ti]["rs"].append(float(ecos[i]["r"]))
        for i, e in enumerate(ecos):
            if i not in usados:
                trilhas.append({"membros": {j: i}, "rs": [float(e["r"])], "inicio": j})
    return trilhas


def _peso_qualidade(e):
    """Peso de um eco na média ponderada: amplitude relativa ao som direto e direção confirmada pelos dois pares."""
    return 10 ** (float(e.get("nivel", -40.0)) / 20.0) * (1.3 if e.get("confiavel") else 0.8)


def _eco_da_trilha(t, disparos, metodo, n):
    membros = [(j, disparos[j][i]) for j, i in sorted(t["membros"].items())]
    rs = [float(e["r"]) for _, e in membros]
    st = estatisticas(rs, [_peso_qualidade(e) for _, e in membros], piso_mad=PISO_MAD_M)
    r = st["ponderada"] if metodo == "ponderada" else st["mediana"]
    ks = [e["kappa"] for _, e in membros if e.get("kappa") is not None and e.get("confiavel")] or \
        [e["kappa"] for _, e in membros if e.get("kappa") is not None]
    # nível = energia média por disparo (disparo sem o eco conta zero): eco de poucos disparos pesa menos
    energia = sum(10 ** (float(e.get("nivel", -60.0)) / 10.0) for _, e in membros) / max(1, n)
    eco = {"r": round(r, 3), "r_soma": round(_mediana([float(e.get("r_soma", e["r"])) for _, e in membros]), 3),
           "nivel": round(_db(energia), 1), "kappa": None if not ks else round(_mediana(ks), 2),
           "confiavel": sum(1 for _, e in membros if e.get("confiavel")) * 2 > len(membros),
           "apoio": len(membros), "n": n, "repetivel": len(membros) == n,
           "mad_m": round(st["mad"], 4), "r_media": round(st["media"], 4), "r_mediana": round(st["mediana"], 4),
           "r_ponderada": round(st["ponderada"], 4),
           "atipicos": [{"disparo": membros[a["indice"]][0] + 1, "r": round(a["valor"], 4), "motivo": a["motivo"]}
                        for a in st["atipicos"]]}
    altos = {}
    for _, e in membros:
        for k, v in (e.get("alto") or {}).items():
            altos.setdefault(k, []).append(float(v))
    if altos:
        eco["alto"] = {k: round(_mediana(v), 1) for k, v in sorted(altos.items())}
    cima = [float(e["cima_db"]) for _, e in membros if e.get("cima_db") is not None]
    if cima:
        eco["cima_db"] = round(_mediana(cima), 1)
    return eco


def _ingenua(disparos):
    """Comparativo B (média simples, sem associação): cada eco do 1º disparo com o eco mais perto de cada um dos
    outros, sem limite nem exclusividade, e a média das distâncias."""
    validos = [d for d in disparos if d]
    n = len(disparos)
    if not validos:
        return {"ecos": [], "trilhas": []}
    ecos = []
    for e in validos[0]:
        rs = [float(e["r"])] + [float(min(d, key=lambda x: abs(float(x["r"]) - float(e["r"])))["r"])
                                for d in validos[1:]]
        novo = {k: v for k, v in e.items() if k in ("r_soma", "nivel", "kappa", "confiavel", "alto", "cima_db")}
        st = estatisticas(rs)
        novo.update({"r": round(st["media"], 3), "apoio": len(rs), "n": n, "repetivel": len(rs) == n,
                     "mad_m": round(st["mad"], 4), "r_media": round(st["media"], 4),
                     "r_mediana": round(st["mediana"], 4), "r_ponderada": round(st["media"], 4), "atipicos": [],
                     "associacao": "nenhuma (o eco mais perto em cada disparo)"})
        ecos.append(novo)
    return {"ecos": sorted(ecos, key=lambda x: x["r"]), "trilhas": [], "metodo": "media"}


def apoio_minimo(n):
    """A maioria dos disparos (1 com até 2 disparos; 2 de 3 ou de 4; 3 de 5)."""
    return 1 if n <= 2 else (n + 1) // 2


def fundir(disparos, metodo="mediana", tol_m=TOL_ASSOC_M, min_apoio=None):
    """Ecos de vários disparos da mesma posição → ecos fundidos (formato do eco.analisar + apoio, n, mad_m,
    r_media, r_mediana, r_ponderada, atipicos, repetivel) e as trilhas (todas, inclusive as que ficaram de fora).

    metodo: "mediana" (C: associação + mediana), "ponderada" (C ponderada pela qualidade) ou "media" (B: média
    simples sem associação). Entram nos ecos as trilhas vistas pela maioria dos disparos; as outras ficam nas
    trilhas com nos_ecos=False para inspeção (um retorno tardio isolado, por exemplo)."""
    disparos = [list(d or []) for d in disparos]
    n = len(disparos)
    if metodo == "media":
        return _ingenua(disparos)
    minimo = apoio_minimo(n) if min_apoio is None else int(min_apoio)
    trilhas = associar(disparos, tol_m)
    ecos, saida = [], []
    for t in sorted(trilhas, key=lambda t: (_mediana(t["rs"]), t["inicio"])):
        e = _eco_da_trilha(t, disparos, metodo, n)
        dentro = e["apoio"] >= minimo
        valores = [None] * n
        niveis = [None] * n
        for j, i in t["membros"].items():
            valores[j] = round(float(disparos[j][i]["r"]), 4)
            niveis[j] = disparos[j][i].get("nivel")
        tr = {"r": e["r"], "apoio": e["apoio"], "n": n, "valores": valores, "niveis": niveis,
              "mad_m": e["mad_m"], "kappa": e["kappa"], "nos_ecos": dentro, "atipicos": e["atipicos"]}
        if not dentro:
            tr["motivo"] = f"visto em {e['apoio']} de {n} disparos (mínimo {minimo})"
        saida.append(tr)
        if dentro:
            ecos.append(e)
    # retorno a ~2× um eco firme: pode ser a 2ª ida e volta (anotado, não removido)
    firmes = [e for e in ecos if e["apoio"] >= minimo]
    for tr in saida:
        dobro = next((e for e in firmes if abs(tr["r"] - 2 * e["r"]) <= 0.03), None)
        if dobro is not None:
            tr["possivel_eco_duplo_de"] = dobro["r"]
    return {"ecos": ecos, "trilhas": saida, "metodo": metodo, "apoio_minimo": minimo}


# --------------------------------------------------------------------------- tempo × frequência
def _nome_faixa(bloco, f1, f2, banda):
    if (f1, f2) == tuple(float(x) for x in banda):
        return bloco
    return f"{bloco}_{f1 / 1000:g}-{f2 / 1000:g}k"


def achar_deslocamento(d, agenda, taxa, blocos):
    """Onde a agenda começa na gravação, pelo bloco de banda mais larga (au): um aparelho que não toca ultrassom
    ainda sincroniza (o eco.analisar usa o 1º bloco, o de 16–20,5 kHz)."""
    E = _eco()
    var = [(ib, b) for ib, b in enumerate(blocos) if b.get("tipo") == "var"]
    ib, b = max(var, key=lambda x: x[1]["banda"][1] - x[1]["banda"][0])
    hs = [E.deconv_analitico(d[:, m], E.modelo(b, taxa), b["banda"], b["janela"], taxa) for m in range(d.shape[1])]
    return int(E.achar_deslocamento(hs, [s for (j, cc, s) in agenda if j == ib], taxa))


def _ambiente(d, o, taxa, n_sinal, faixas):
    """Ruído do ambiente em cada faixa (dBFS), na gravação crua: antes do som (o gravador abre 0,5 s antes) e no
    fim da margem (a reverberação já caiu). Água, ventilador e conversa aparecem aqui, não na deconvolução."""
    trechos = []
    a0, a1 = max(0, o - int(0.45 * taxa)), max(0, o - int(0.05 * taxa))
    if a1 - a0 > int(0.1 * taxa):
        trechos.append(d[a0:a1])
    b0 = o + n_sinal + int(0.8 * taxa)
    if len(d) - b0 > int(0.1 * taxa):
        trechos.append(d[b0:])
    if not trechos:
        return {}
    out = {}
    for nome, (f1, f2) in faixas.items():
        pots = []
        for x in trechos:
            x = x - np.mean(x, axis=0)
            F = np.fft.rfft(x, axis=0)
            f = np.fft.rfftfreq(len(x), 1.0 / taxa)
            sel = (f >= f1) & (f < f2)
            pots.append(float(np.sum(np.abs(F[sel]) ** 2)) * 2 / (len(x) ** 2) / x.shape[1])
        out[nome] = round(_db(max(pots)), 1)
    return out


def analisar_faixas(d, agenda, taxa, blocos, c, deslocamento_s=None, subfaixas=None, r_max=8.5):
    """Gravação → resposta de cada faixa (bloco au: banda inteira, 2–5, 5–9, 9–14 e 14–20,5 kHz; us: 16–20,5 kHz),
    por alto-falante e microfone, alinhada no som direto. Devolve um dicionário com as matrizes (para
    salvar_resposta) e o resumo por faixa: som direto, ruído, SNR, "faixa insuficiente" e os picos."""
    E = _eco()
    nch = d.shape[1]
    if deslocamento_s is None:
        o = achar_deslocamento(d, agenda, taxa, blocos)
    else:
        o = int(round(float(deslocamento_s) * taxa))
    pre = int(0.004 * taxa)
    pos = int((2 * r_max / c + 0.006) * taxa)
    grade = np.arange(0.0, r_max + 1e-9, PASSO_M)
    fina = np.arange(-1.5 * PASSO_M / 4, r_max + PASSO_M, PASSO_M / 4)  # 4 pontos por célula (máximo)
    fx = {"versao": 1, "taxa": int(taxa), "c": float(c), "deslocamento_s": round(o / taxa, 5), "r_max": float(r_max),
          "passo_m": PASSO_M, "r": grade, "faixas": {}, "respostas": {}, "ordem": [], "canais": int(nch)}
    for ib, b in enumerate(blocos):
        if b.get("tipo") != "var":
            continue
        mod = E.modelo(b, taxa)
        segs = {0: [], 1: []}
        for (j, k, s) in agenda:
            if j != ib or k not in (0, 1):
                continue
            a0, a1 = o + s - pre, o + s + len(mod) + pos
            if a0 >= 0 and a1 <= len(d):
                segs[k].append(d[a0:a1])
        if not segs[0] or not segs[1]:
            continue
        L = len(segs[0][0])
        nfft = 1 << int(math.ceil(math.log2(L + len(mod))))
        X = np.fft.rfft(mod, nfft)
        f = np.fft.rfftfreq(nfft, 1.0 / taxa)
        Ys = {k: [[np.fft.rfft(sg[:, m], nfft) for m in range(nch)] for sg in v] for k, v in segs.items()}
        lista = (subfaixas or SUBFAIXAS).get(b["nome"]) or [tuple(b["banda"])]
        td = {}
        for (f1, f2) in lista:
            nome = _nome_faixa(b["nome"], f1, f2, b["banda"])
            jan = E._janela(f, (f1, f2), "bh" if b["janela"] == "bh" else "tukey")
            h = np.zeros((2, max(1, nch), pre + pos), complex)
            for k in (0, 1):
                for m in range(nch):
                    Y = sum(y[m] for y in Ys[k]) / len(Ys[k])  # média das repetições (linear: antes da inversa)
                    if b["janela"] == "mf":  # filtro casado, como o eco.py
                        H = Y * np.conj(X) / np.max(np.abs(X) ** 2) * jan
                    else:
                        H = Y * np.conj(X) / (np.abs(X) ** 2 + 1e-3 * np.max(np.abs(X) ** 2)) * jan
                    cheio = np.zeros(nfft, complex)
                    cheio[:len(H)] = H
                    cheio[1:len(H) - 1] *= 2
                    h[k, m] = np.fft.ifft(cheio)[:pre + pos]
            if not td:  # a referência de tempo de cada alto-falante: o pico direto no microfone da mesma ponta
                for k in (0, 1):
                    adj = k if nch > 1 else 0
                    v = np.abs(h[k, adj])
                    j = int(np.argmax(v[:pre + int(0.003 * taxa)]))
                    td[k] = float(E.parabola(v, j))
                fx["respostas"][b["nome"]] = {"h": h.astype(np.complex64), "td": [td[0], td[1]], "pre": pre,
                                              "banda_hz": [float(x) for x in b["banda"]]}
            env = np.zeros((2, max(1, nch), len(grade)))
            direto = np.zeros((2, max(1, nch)))
            ruido = np.zeros((2, max(1, nch)))
            idx = np.arange(pre + pos)
            for k in (0, 1):
                for m in range(nch):
                    a = np.abs(h[k, m])
                    ini, fim = max(0, int(td[k]) - int(0.001 * taxa)), int(td[k]) + int(0.001 * taxa) + 1
                    direto[k, m] = float(np.max(a[ini:fim]) ** 2)
                    ruido[k, m] = float(np.mean(a[:max(8, pre - int(0.001 * taxa))] ** 2)) + 1e-30
                    t = td[k] + (2 * fina - D_ADJ) * taxa / c
                    v = np.interp(t, idx, a, left=0.0, right=0.0)
                    env[k, m] = v[:len(grade) * 4].reshape(len(grade), 4).max(axis=1)
            fx["faixas"][nome] = {"bloco": b["nome"], "banda_hz": [f1, f2], "env": env.astype(np.float32),
                                  "direto": direto, "ruido": ruido}
            fx["ordem"].append(nome)
    n_sinal = max(s + int(blocos[j].get("dur", 0) * taxa) for (j, k, s) in agenda) if agenda else 0
    fx["ambiente_dbfs"] = _ambiente(d, o, taxa, n_sinal, {n: fx["faixas"][n]["banda_hz"] for n in fx["ordem"]})
    _sistema(fx)
    return fx


def _sistema(fx):
    """Som direto e ruído de cada faixa: a resposta do conjunto alto-falante–microfone e o que é insuficiente."""
    sis, ins = {}, []
    por_bloco = {}
    for nome in fx["ordem"]:
        f = fx["faixas"][nome]
        por_bloco.setdefault(f["bloco"], []).append(float(np.sum(f["direto"])))
    for nome in fx["ordem"]:
        f = fx["faixas"][nome]
        d, r = float(np.sum(f["direto"])), float(np.sum(f["ruido"]))
        snr = _db(d / r)
        rel = _db(d / max(por_bloco[f["bloco"]]))
        faixa = "útil" if snr >= 20 else ("fraca" if snr >= SNR_FAIXA_MIN_DB else "insuficiente")
        sis[nome] = {"banda_hz": f["banda_hz"], "direto_rel_db": round(rel, 1), "snr_direto_db": round(snr, 1),
                     "faixa": faixa}
        if (fx.get("ambiente_dbfs") or {}).get(nome) is not None:
            sis[nome]["ambiente_dbfs"] = fx["ambiente_dbfs"][nome]
        if faixa == "insuficiente":
            ins.append(nome)
    fx["sistema"] = sis
    fx["insuficientes"] = ins
    return sis


def _potencia(f):
    """Potência somada dos 4 pares (relativa ao som direto) e o ruído no mesmo referencial."""
    env = np.asarray(f["env"], float)
    P = np.sum(env.reshape(-1, env.shape[-1]) ** 2, axis=0)
    d = float(np.sum(f["direto"])) or 1e-30
    return P / d, float(np.sum(f["ruido"])) / d


def picos_faixa(fx, nome, n=6, r_min=0.3, prom_db=3.0):
    """Os retornos mais fortes de uma faixa: distância, atraso em relação ao som direto, energia relativa, SNR,
    qualidade e em quantos dos 4 pares alto-falante→microfone aparecem."""
    f = fx["faixas"][nome]
    P, ruido = _potencia(f)
    r = np.asarray(fx["r"])
    db = 10 * np.log10(np.maximum(P, 1e-30))
    rdb = _db(ruido)
    env = np.asarray(f["env"], float).reshape(-1, len(r))
    rp = np.asarray(f["ruido"], float).reshape(-1)
    viz = int(round(0.10 / PASSO_M))
    out = []
    for i in range(1, len(r) - 1):
        if r[i] < r_min or db[i] < db[i - 1] or db[i] <= db[i + 1] or db[i] - rdb < SNR_PICO_MIN_DB:
            continue
        a, b = max(0, i - viz), min(len(r), i + viz + 1)
        if db[i] - max(np.min(db[a:i + 1]), np.min(db[i:b])) < prom_db:
            continue
        snr = db[i] - rdb
        out.append({"r": round(float(r[i]), 3), "t_ms": round(2 * float(r[i]) / fx["c"] * 1000, 3),
                    "energia_db": round(float(db[i]), 1), "snr_db": round(float(snr), 1),
                    "qualidade": "boa" if snr >= 15 else "fraca",
                    "pares": int(np.sum(env[:, i] ** 2 / rp >= 4.0))})
    out.sort(key=lambda p: -p["energia_db"])
    return out[:n]


def janelas(fx, nome, passo_m=JANELA_M, r_min=0.3, todas=False):
    """Mapa tempo × frequência de uma faixa: para cada janela de atraso, a chegada mais forte (m e ms), a energia
    relativa ao som direto, o ruído, a SNR e a qualidade. Sem `todas`, só as janelas acima do ruído."""
    f = fx["faixas"][nome]
    P, ruido = _potencia(f)
    r = np.asarray(fx["r"])
    rdb = _db(ruido)
    out = []
    a = r_min
    while a < fx["r_max"] - 1e-9:
        sel = np.where((r >= a) & (r < a + passo_m))[0]
        a += passo_m
        if not len(sel):
            continue
        i = sel[int(np.argmax(P[sel]))]
        e = _db(P[i])
        snr = e - rdb
        q = "boa" if snr >= 15 else ("fraca" if snr >= SNR_PICO_MIN_DB else "ruído")
        if q == "ruído" and not todas:
            continue
        out.append([round(a - passo_m, 2), round(min(a, fx["r_max"]), 2), round(float(r[i]), 3),
                    round(2 * float(r[i]) / fx["c"] * 1000, 2), round(e, 1), round(rdb, 1), round(snr, 1), q])
    return out


def resumo_faixas(fx):
    """O que vai para o JSON do disparo (sem as matrizes): sistema, faixas insuficientes, picos e janelas."""
    out = {"sistema": fx.get("sistema") or _sistema(fx), "insuficientes": list(fx.get("insuficientes") or []),
           "colunas_janelas": ["r_ini", "r_fim", "chegada_m", "atraso_ms", "energia_db", "ruido_db", "snr_db",
                               "qualidade"], "faixas": {}}
    for nome in fx["ordem"]:
        item = {"picos": picos_faixa(fx, nome)}
        if nome not in out["insuficientes"]:
            item["janelas"] = janelas(fx, nome)
        out["faixas"][nome] = item
    return out


def retorno_por_faixa(fx, r, tol_m=0.03):
    """Um retorno (distância r) em cada faixa: visto, não visto ou "faixa insuficiente" (o aparelho não toca ou
    não ouve naquela faixa, então a ausência não diz nada)."""
    out = {}
    for nome in fx["ordem"]:
        if nome in (fx.get("insuficientes") or []):
            out[nome] = {"estado": "faixa insuficiente"}
            continue
        p = [x for x in picos_faixa(fx, nome, n=50) if abs(x["r"] - r) <= tol_m]
        out[nome] = ({"estado": "visto", **max(p, key=lambda x: x["energia_db"])} if p else {"estado": "não visto"})
    return out


# --------------------------------------------------------------------------- resposta compacta (arquivo .npz)
def salvar_resposta(fx, caminho):
    """Resposta compacta de um disparo (~90 kB): envelopes de 1 cm de cada faixa (relativos ao som direto, float16)
    e a resposta complexa da banda larga principal (au; normalizada, float16), mais os metadados. Lê com
    ler_resposta, que devolve as escalas originais."""
    arr = {"r": np.asarray(fx["r"], np.float32)}
    meta = {k: fx[k] for k in ("versao", "taxa", "c", "deslocamento_s", "r_max", "passo_m", "ordem", "canais",
                               "insuficientes", "ambiente_dbfs") if k in fx}
    meta["faixas"] = {}
    for nome in fx["ordem"]:
        f = fx["faixas"][nome]
        escala = math.sqrt(float(np.sum(f["direto"]))) or 1.0
        arr[f"env__{nome}"] = (np.asarray(f["env"], float) / escala).astype(np.float16)
        arr[f"direto__{nome}"] = np.asarray(f["direto"], np.float64)
        arr[f"ruido__{nome}"] = np.asarray(f["ruido"], np.float64)
        meta["faixas"][nome] = {"bloco": f["bloco"], "banda_hz": f["banda_hz"], "escala": escala}
    meta["respostas"] = {}
    for bloco, rsp in fx.get("respostas", {}).items():
        if bloco != "au" and "au" in fx.get("respostas", {}):
            continue
        h = np.asarray(rsp["h"])
        escala = float(np.max(np.abs(h))) or 1.0
        arr[f"h__{bloco}"] = np.stack([h.real / escala, h.imag / escala]).astype(np.float16)
        meta["respostas"][bloco] = {"td": rsp["td"], "pre": rsp["pre"], "banda_hz": rsp["banda_hz"], "escala": escala}
    meta["sistema"] = fx.get("sistema")
    arr["meta"] = np.array(json.dumps(meta, ensure_ascii=False))
    pasta = os.path.dirname(caminho)
    if pasta:
        os.makedirs(pasta, exist_ok=True)
    tmp = caminho + ".tmp.npz"
    np.savez_compressed(tmp, **arr)
    os.replace(tmp, caminho)
    return caminho


def ler_resposta(caminho):
    """O inverso de salvar_resposta: o mesmo dicionário que analisar_faixas devolve (com precisão de float16)."""
    with np.load(caminho, allow_pickle=False) as z:
        meta = json.loads(str(z["meta"]))
        fx = dict(meta)
        fx["r"] = np.asarray(z["r"], float)
        fx["faixas"] = {}
        for nome, info in meta["faixas"].items():
            fx["faixas"][nome] = {**info, "env": np.asarray(z[f"env__{nome}"], float) * info.get("escala", 1.0),
                                  "direto": np.asarray(z[f"direto__{nome}"]), "ruido": np.asarray(z[f"ruido__{nome}"])}
        fx["respostas"] = {}
        for bloco, info in (meta.get("respostas") or {}).items():
            ri = np.asarray(z[f"h__{bloco}"], float) * info.get("escala", 1.0)
            fx["respostas"][bloco] = {**info, "h": ri[0] + 1j * ri[1]}
    if not fx.get("sistema"):
        _sistema(fx)
    return fx


# --------------------------------------------------------------------------- o que mudou entre disparos
def _faixa_mov(resp, faixa=None):
    if faixa and faixa in resp["faixas"]:
        return faixa
    for nome in ("au", "us"):
        if nome in resp["faixas"] and nome not in (resp.get("insuficientes") or []):
            return nome
    return resp["ordem"][0] if resp.get("ordem") else None


def _pico_local(a, r, centro, meia_m=0.04):
    sel = np.where(np.abs(r - centro) <= meia_m)[0]
    if len(sel) < 3:
        return None
    i = sel[int(np.argmax(a[sel]))]
    if 0 < i < len(a) - 1:
        y0, y1, y2 = a[i - 1], a[i], a[i + 1]
        den = y0 - 2 * y1 + y2
        off = 0.5 * (y0 - y2) / den if den < 0 else 0.0
        return float(r[i] + off * (r[1] - r[0]))
    return float(r[i])


def _regioes(z, r, limiar, r_min):
    """Trechos contíguos (folga de 2 células) acima do limiar: [{r_ini, r_fim, r, z}]."""
    out, atual = [], None
    for i in np.where((z > limiar) & (r >= r_min))[0]:
        if atual and i - atual["fim"] <= 2:
            atual["fim"] = i
            if z[i] > atual["z"]:
                atual["z"], atual["pico"] = float(z[i]), i
        else:
            atual = {"ini": i, "fim": i, "z": float(z[i]), "pico": i}
            out.append(atual)
    return [{"r_ini": round(float(r[x["ini"]]), 2), "r_fim": round(float(r[x["fim"]]), 2),
             "r": round(float(r[x["pico"]]), 2), "excesso_db": round(20 * math.log10(x["z"] / limiar), 1)}
            for x in out]


def _txt(v, casas=1):
    return f"{v:.{casas}f}".replace(".", ",")


def mudancas(respostas, tempos=None, faixa=None, r_min=0.3):
    """Parte estável (mediana dos disparos) e o que muda em relação a ela, disparo a disparo, na ordem original.

    Níveis de conclusão, do mais forte ao mais fraco: "o celular se mexeu" (os ecos fortes andaram juntos),
    "interferência de banda larga" (o ruído subiu ou a mudança se espalhou por toda a distância), "movimento"
    (mudança no mesmo lugar em disparos seguidos), "algo mudou" (uma vez só) e "nada detectável". Nunca conclui
    "sala vazia": quem fica parado faz parte da parte estável."""
    rs = [x for x in respostas if x]
    n = len(rs)
    tempos = list(tempos) if tempos is not None else list(range(n))
    base = {"disparos": n, "limite": "sem movimento detectável não quer dizer sala vazia: quem fica parado não muda o "
                                     "eco entre os disparos"}
    if n < 2:
        return {**base, "nivel": "nada detectável", "conclusao": "poucos disparos para comparar"}
    nome = _faixa_mov(rs[0], faixa)
    if nome is None or any(nome not in x["faixas"] for x in rs):
        return {**base, "nivel": "nada detectável", "conclusao": "as respostas guardadas não têm a mesma faixa"}
    r = np.asarray(rs[0]["r"], float)
    A, N = [], []
    for x in rs:
        P, nz = _potencia(x["faixas"][nome])
        A.append(np.sqrt(P))
        N.append(nz)
    A = np.array(A)
    N = np.array(N)
    est = np.median(A, axis=0)
    ruido_amp = 2.0 * math.sqrt(float(np.median(N)))
    # o celular se mexeu: os retornos mais fortes e estáveis mudam de lugar juntos
    ordem = [i for i in np.argsort(-est) if r[i] >= 0.45]
    fortes = []
    for i in ordem:
        if all(abs(r[i] - r[j]) >= 0.10 for j in fortes):
            fortes.append(i)
        if len(fortes) == 5:
            break
    mexeu, desloc = [], []
    for j in range(n):
        ds = []
        for i in fortes:
            p0, pj = _pico_local(est, r, r[i]), _pico_local(A[j], r, r[i])
            if p0 is not None and pj is not None:
                ds.append(abs(pj - p0))
        dm = float(np.median(ds)) if ds else 0.0
        desloc.append(round(dm, 4))
        if len(ds) >= 2 and dm >= MEXEU_M:
            mexeu.append(j)
    amb = [(x.get("ambiente_dbfs") or {}).get(nome) for x in rs]
    if all(v is not None for v in amb):
        ref = float(np.median(amb))
        subiu_db = [v - ref for v in amb]
    else:
        subiu_db = [_db(N[j] / float(np.median(N))) for j in range(n)]
    interf = [j for j in range(n) if subiu_db[j] >= _db(RUIDO_SUBIU) or N[j] > RUIDO_SUBIU * float(np.median(N))]
    z = np.abs(A - est[None, :]) / (ruido_amp + JITTER_REL * est[None, :])
    ok = r >= r_min
    regs = {}
    for j in range(n):
        if j in mexeu:
            continue
        frac = float(np.mean(z[j, ok] > Z_MOV))
        if frac > ESPALHADO and j not in interf:
            interf.append(j)
        if j in interf:
            continue
        rg = _regioes(z[j], r, Z_MOV, r_min)
        if rg:
            regs[j] = rg
    interf.sort()
    # coerência no tempo: mudanças em disparos seguidos, a até LIGA_M uma da outra
    cadeias, usado = [], set()
    for j in sorted(regs):
        for a in regs[j]:
            if (j, a["r"]) in usado:
                continue
            cad = [(j, a)]
            jj, atual = j, a
            while jj + 1 in regs:
                prox = min(regs[jj + 1], key=lambda b: abs(b["r"] - atual["r"]))
                if abs(prox["r"] - atual["r"]) > LIGA_M:
                    break
                jj, atual = jj + 1, prox
                cad.append((jj, atual))
            for x in cad:
                usado.add((x[0], x[1]["r"]))
            cadeias.append(cad)
    movimentos = [c for c in cadeias if len(c) >= 2]
    isoladas = [c[0] for c in cadeias if len(c) == 1]
    out = {**base, "faixa": nome, "deslocamento_ecos_fortes_m": desloc,
           "ruido_db": [round(_db(v), 1) for v in N], "ambiente_dbfs": amb}
    t0 = tempos[0]
    if mexeu:
        out.update(nivel="o celular se mexeu", disparos_afetados=[j + 1 for j in mexeu],
                   conclusao=f"o celular se mexeu (disparo {', '.join(str(j + 1) for j in mexeu)}): os ecos fortes "
                             f"andaram {_txt(max(desloc[j] for j in mexeu) * 100, 0)} cm juntos; o movimento na sala "
                             "não pode ser avaliado nesses disparos",
                   tempo_ate_detectar_s=round(tempos[mexeu[0]] - t0, 2))
    elif interf:
        subiu = max(subiu_db[j] for j in interf)
        out.update(nivel="interferência de banda larga", disparos_afetados=[j + 1 for j in interf],
                   conclusao=f"interferência de banda larga no disparo {', '.join(str(j + 1) for j in interf)} "
                             f"(ruído {_txt(subiu, 0)} dB acima dos outros ou mudança em toda a distância): água, "
                             "ventilador, batida ou conversa encobrem o que mudou na sala",
                   tempo_ate_detectar_s=round(tempos[interf[0]] - t0, 2))
    elif movimentos:
        melhor = max(movimentos, key=lambda c: (len(c), max(x[1]["excesso_db"] for x in c)))
        rr = float(np.median([x[1]["r"] for x in melhor]))
        r0, r1 = min(x[1]["r"] for x in melhor), max(x[1]["r"] for x in melhor)
        js = [x[0] + 1 for x in melhor]
        onde = f"entre {_txt(r0)} e {_txt(r1)} m" if r1 - r0 > 0.15 else f"perto de {_txt(rr)} m"
        out.update(nivel="movimento", r_m=round(rr, 2), faixa_m=[r0, r1],
                   conclusao=f"movimento {onde} (mudanças seguidas nos disparos {js[0]} a {js[-1]})",
                   tempo_ate_detectar_s=round(tempos[melhor[0][0]] - t0, 2))
    elif isoladas:
        j, a = max(isoladas, key=lambda x: x[1]["excesso_db"])
        out.update(nivel="algo mudou", r_m=a["r"],
                   conclusao=f"algo mudou perto de {_txt(a['r'])} m no disparo {j + 1} (uma vez só: não dá para "
                             "dizer o que foi)", tempo_ate_detectar_s=round(tempos[j] - t0, 2))
    else:
        out.update(nivel="nada detectável", conclusao="nada detectável entre os disparos (não quer dizer sala vazia)")
    out["mudancas"] = [{"disparo": j + 1, "regioes": regs[j][:6]} for j in sorted(regs)]
    out["movimentos"] = [{"disparos": [x[0] + 1 for x in c], "r_m": [x[1]["r"] for x in c],
                          "excesso_db": max(x[1]["excesso_db"] for x in c)} for c in movimentos]
    return out


# --------------------------------------------------------------------------- resolução de cada banda
BANDAS_RESOLUCAO = {"au (2–20,5 kHz)": ((2000.0, 20500.0), "tukey"), "au 14–20,5 kHz": ((14000.0, 20500.0), "tukey"),
                    "au 9–14 kHz": ((9000.0, 14000.0), "tukey"), "au 5–9 kHz": ((5000.0, 9000.0), "tukey"),
                    "au 2–5 kHz": ((2000.0, 5000.0), "tukey"), "us (16–20,5 kHz)": ((16000.0, 20500.0), "bh")}


def _envelope_dois(banda, tipo, sep_m, ganho_b, fase_b, c, taxa, nfft=1 << 14):
    """Envelope da resposta (na banda, com a janela da deconvolução) a dois refletores separados de sep_m; o 2º com
    ganho e fase próprios (a fase muda com milímetros de posição: o teste usa várias)."""
    E = _eco()
    f = np.fft.rfftfreq(nfft, 1.0 / taxa)
    jan = E._janela(f, banda, tipo)
    t1 = 2000.0
    t2 = t1 + 2 * sep_m / c * taxa
    H = jan * (np.exp(-2j * np.pi * f * t1 / taxa) +
               ganho_b * np.exp(1j * fase_b) * np.exp(-2j * np.pi * f * t2 / taxa))
    cheio = np.zeros(nfft, complex)
    cheio[:len(H)] = H
    cheio[1:len(H) - 1] *= 2
    a = np.abs(np.fft.ifft(cheio))
    ini = int(t1) - 400
    return a[ini:int(t2) + 400], ini, t1, t2


def _separa(a, ini, t1, t2, queda_db=3.0):
    """Dois máximos locais, cada um perto de um refletor (até ¼ da separação ou 1 amostra), com um vale entre eles
    pelo menos queda_db abaixo do menor."""
    x1, x2 = t1 - ini, t2 - ini
    folga = max(1.0, 0.25 * (x2 - x1))
    maxs = [i for i in range(1, len(a) - 1) if a[i] >= a[i - 1] and a[i] > a[i + 1]]
    m1 = [i for i in maxs if abs(i - x1) <= folga]
    m2 = [i for i in maxs if abs(i - x2) <= folga]
    if not m1 or not m2:
        return False
    i1, i2 = max(m1, key=lambda i: a[i]), max(m2, key=lambda i: a[i])
    if i2 - i1 < 2:
        return False
    vale = float(np.min(a[i1:i2 + 1]))
    return vale > 0 and 20 * math.log10(min(a[i1], a[i2]) / vale) >= queda_db


def resolucao(c=343.0, taxa=48000, bandas=None, ganho_b=(1.0, 0.5), passo_m=0.001, max_m=0.30, fases=8):
    """Menor separação em distância que cada banda separa em dois picos (vale de 3 dB, cada pico no seu lugar) para
    QUALQUER fase do 2º refletor, num ensaio de bancada simulado com a mesma janela da deconvolução: refletor B
    igual a A e 6 dB mais fraco. Mais o limite teórico c/(2·B). Reproduzível: sem sorteio."""
    out = {}
    for nome, (banda, tipo) in (bandas or BANDAS_RESOLUCAO).items():
        largura = banda[1] - banda[0]
        item = {"banda_hz": list(banda), "teorica_cm": round(c / (2 * largura) * 100, 1)}
        for g in ganho_b:
            achou = None
            s = passo_m
            while s <= max_m + 1e-12:
                if all(_separa(*_envelope_dois(banda, tipo, s, g, 2 * math.pi * q / fases, c, taxa))
                       for q in range(fases)):
                    achou = s
                    break
                s += passo_m
            chave = "simulada_cm" if g == 1.0 else f"simulada_{_txt(-20 * math.log10(g), 0)}db_cm"
            item[chave] = None if achou is None else round(achou * 100, 1)
        out[nome] = item
    return out


def planejar_pia(res=None, cenario=None):
    """Compara a resolução de cada banda com as separações radiais entre bancada, cuba e torneira vistas de algumas
    posições do celular, e escolhe a banda e a posição com mais folga para a torneira. Geometria típica (cm),
    trocável em `cenario`; o resultado é um plano de teste, não uma medição."""
    res = res or resolucao(ganho_b=(1.0, 0.5))
    cen = {"bancada_borda": (0.0, 0.0, 0.0), "cuba_borda": (0.0, 0.18, 0.0), "cuba_fundo": (0.0, 0.30, -0.15),
           "torneira_base": (0.0, 0.48, 0.0), "torneira_bica": (0.0, 0.40, 0.22)}
    cen.update(cenario or {})
    posicoes = {"na bancada, 30 cm à esquerda da cuba": (-0.30, 0.25, 0.0),
                "na bancada, 50 cm à esquerda da cuba": (-0.50, 0.25, 0.0),
                "na beirada da bancada, 40 cm à esquerda": (-0.40, 0.02, 0.0),
                "de frente para a pia, 40 cm, à altura da bancada": (0.0, -0.40, 0.0)}
    alvo = "torneira_bica"
    melhores = []
    for pnome, p in posicoes.items():
        dist = {k: math.dist(p, v) for k, v in cen.items()}
        seps = {k: round(abs(dist[alvo] - dist[k]) * 100, 1) for k in cen if k != alvo}
        minimo = min(seps.values())
        bandas = {b: (minimo >= (v.get("simulada_6db_cm") or v.get("simulada_cm") or 99)) for b, v in res.items()}
        melhores.append({"posicao": pnome, "separacoes_da_bica_cm": seps, "menor_cm": minimo,
                         "bandas_que_separam": [b for b, ok in bandas.items() if ok]})
    melhores.sort(key=lambda x: (-len(x["bandas_que_separam"]), -x["menor_cm"]))
    escolha = melhores[0]
    banda = next((b for b in ("au 14–20,5 kHz", "au (2–20,5 kHz)", "us (16–20,5 kHz)")
                  if b in escolha["bandas_que_separam"]), None)
    return {"posicoes": melhores, "recomendacao": {
        "posicao": escolha["posicao"], "banda": banda,
        "por_que": (f"dessa posição a bica fica a {_txt(escolha['menor_cm'], 1)} cm (em distância) da superfície mais "
                    f"próxima, e só {', '.join(escolha['bandas_que_separam']) or 'nenhuma banda'} separa isso. A bica é "
                    "fina (~2 cm): ela devolve mais eco onde o comprimento de onda é parecido com ela (14–20,5 kHz, "
                    "1,7–2,5 cm); compare o retorno nessa faixa com a de 2–5 kHz para separar torneira de cuba.")},
        "nota": "geometria típica de pia de banheiro; troque `cenario` pelas medidas reais (trena) antes do teste"}
