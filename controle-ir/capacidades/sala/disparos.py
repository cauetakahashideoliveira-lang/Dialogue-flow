"""Sonar da sala, parte dos disparos: o que se repete (e o que muda) entre os disparos de uma mesma posição.

- fundir: associa os ecos entre disparos pelo atraso e pela incerteza da medição (o kappa só veta; a amplitude nunca
  entra), um eco por disparo em cada trilha, e funde cada trilha pela mediana, pela média ou pela média ponderada
  pela qualidade. Cada eco fundido diz em quantos disparos apareceu (apoio), a dispersão (MAD) e os atípicos;
- estatisticas: n, média, mediana, média ponderada, MAD e os valores atípicos com o motivo (tardio/adiantado);
- analisar_faixas: a resposta de cada disparo por faixa de frequência, canal e janela de atraso (chegada, energia
  relativa, ruído, SNR e qualidade), com "faixa insuficiente" onde o aparelho quase não toca ou não ouve;
- salvar_resposta / ler_resposta: a resposta compacta (envelope de 1 em 1 cm, até 8,5 m) e a integral (complexa,
  os primeiros 60 ms das bandas inteiras) num .npz, para conferir casos ambíguos e ver o que mudou;
- mudancas: o que mudou entre os disparos (parte estável + resíduos coerentes no tempo), em níveis: "nada
  detectável" (nunca "sala vazia"), "algo mudou", "movimento perto de X m", "o celular se mexeu" e
  "interferência de banda larga";
- resolucao: a menor separação entre dois refletores que cada banda distingue, pela teoria e por um ensaio de
  bancada simulado, comparada com a distância entre cuba, bancada e torneira.

Só numpy: roda no celular e nos testes. O sinal e a deconvolução vêm do eco.py (mesma pasta).
"""
import importlib.util
import json
import math
import os

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------- fusão entre disparos
SIGMA_R = 0.003      # m: incerteza típica da distância de um eco num disparo (sala simulada: 1–3 mm)
PORTA_M = 0.015      # m: um retorno entra numa trilha a até 3σ do centro dela, e nunca a menos que isto
PORTA_MAX_M = 0.03   # m: nem a mais que isto (dois refletores a 3 cm são duas trilhas)
TOL_K = 0.35         # kappa: veto quando o eco e a trilha têm direção confiável (o mesmo TOL_K da geometria)
ATIPICO = 3.5        # atípico: |x − mediana| > 3,5 × 1,4826 × MAD (escore z modificado de Iglewicz e Hoaglin)
METODOS = ("mediana", "media", "ponderada")

# --------------------------------------------------------------------------- resposta por faixa
SUBFAIXAS = {"au": ((2000.0, 5000.0), (5000.0, 9000.0), (9000.0, 14000.0), (14000.0, 20500.0)),
             "us": ((16000.0, 20500.0),)}
JANELAS_M = ((0.45, 1.0), (1.0, 2.0), (2.0, 3.0), (3.0, 4.5), (4.5, 6.0), (6.0, 8.5))
PASSO_M = 0.01       # m: passo da resposta compacta
R_MAX = 8.5          # m: até onde a resposta compacta vai (o mesmo alcance do eco.py)
PRE_S = 0.004        # s: trecho antes do som direto em cada segmento (dá o ruído de fundo)
INTEGRAL_S = 0.06    # s: a resposta integral guardada (complexa): ~10 m de ida e volta
FAIXA_SNR = (10.0, 20.0)  # som direto acima do ruído: < 10 dB insuficiente, < 20 dB fraca, senão útil (calibração)

# --------------------------------------------------------------------------- mudanças entre disparos
Z_LIM = 6.0          # resíduo (em desvios do modelo de ruído) para um ponto contar como mudança
EPS_REL = 0.08       # variação relativa normal do envelope entre disparos de uma cena parada (≈ 0,7 dB)
FORTE_DB = 20.0      # eco "forte" para o teste do celular que se mexeu: 20 dB acima do ruído
GLOBAL_FRAC = 0.25   # fração dos ecos fortes que mudaram para dizer "o celular se mexeu"
RUIDO_SUBIU_DB = 6.0  # o ruído de fundo de um disparo subiu isto: interferência de banda larga
JUNTA_MUD_M = 0.3    # m: mudanças a menos que isto em disparos diferentes são o mesmo achado
SUAVE_MUD = 3        # caixas (1 cm cada) somadas no resíduo: tira o ruído sem apagar um eco estreito (1–2 cm)
MESMO_LUGAR_M = 0.06  # m: um degrau (porta, móvel) muda sempre no mesmo lugar; quem anda muda de lugar
LUGARES_MEXEU = 4    # lugares diferentes que mudam juntos num disparo (espalhados por MEXEU_SPAN_M): o celular mexeu
MEXEU_SPAN_M = 1.0

_E = None


def _eco():
    """eco.py da mesma pasta (sinal, deconvolução, picos), carregado uma vez."""
    global _E
    if _E is None:
        spec = importlib.util.spec_from_file_location("cap_sala_eco_disparos", os.path.join(AQUI, "eco.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _E = m
    return _E


def _r(v, casas=4):
    return None if v is None else round(float(v), casas)


def _br(v, casas):
    """Número com vírgula decimal, para os textos que o dono lê."""
    return f"{float(v):.{casas}f}".replace(".", ",")


# =========================================================================== estatística robusta
def estatisticas(valores, pesos=None, piso=0.0, limiar=ATIPICO):
    """n, média, mediana, média ponderada (pesos > 0; sem pesos = a média), MAD e os atípicos.

    Atípico: |x − mediana| > max(limiar × 1,4826 × MAD, piso). `piso` evita chamar de atípico o que está dentro da
    incerteza da medição quando os outros valores são quase iguais (MAD ≈ 0). Cada atípico traz o índice, o valor, o
    desvio (também em MADs) e o motivo: "tardio" (acima da mediana) ou "adiantado"; quando o valor é ≈ k vezes a
    mediana (k ≥ 2), o motivo diz que pode ser o eco de ordem k (ida e volta k vezes)."""
    x = np.asarray([float(v) for v in valores], dtype=float)
    n = int(x.size)
    if n == 0:
        return {"n": 0, "media": None, "mediana": None, "ponderada": None, "mad": None, "corte": None,
                "atipicos": []}
    med = float(np.median(x))
    mad = float(np.median(np.abs(x - med)))
    media = float(np.mean(x))
    pond = media
    if pesos is not None:
        w = np.asarray([max(0.0, float(p)) for p in pesos], dtype=float)
        if w.size == n and float(np.sum(w)) > 0:
            pond = float(np.sum(w * x) / np.sum(w))
    escala = 1.4826 * mad
    corte = max(limiar * escala, float(piso))
    atip = []
    for i, v in enumerate(x):
        dv = float(v - med)
        if abs(dv) <= corte or dv == 0.0:
            continue
        motivo = "tardio" if dv > 0 else "adiantado"
        q = float(v / med) if med else None
        k = int(round(q)) if q is not None else 0
        if q is not None and k >= 2 and abs(q - k) <= 0.02 * k:
            motivo += f": ≈ {k}× a mediana (pode ser o eco de ordem {k}: ida e volta {k} vezes)"
        atip.append({"i": i, "valor": float(v), "desvio": dv, "desvio_mad": (dv / escala) if escala else None,
                     "razao_mediana": q, "motivo": motivo})
    bons = [float(v) for i, v in enumerate(x) if i not in {a["i"] for a in atip}]
    return {"n": n, "media": media, "mediana": med, "ponderada": pond, "mad": mad, "corte": corte,
            "atipicos": atip, "sem_atipicos": {"n": len(bons), "media": float(np.mean(bons)) if bons else None}}


# =========================================================================== associação e fusão
def _qualidade(e):
    """Peso de um eco na média ponderada: inverso da variância esperada (∝ potência do eco), menor sem direção
    confiável. Só pesa membros da mesma trilha: nunca decide a associação."""
    nivel = float(e.get("nivel", -40.0))
    return 10 ** (max(-80.0, min(20.0, nivel)) / 10.0) * (1.0 if e.get("confiavel") else 0.7)


def _veto_kappa(t, e):
    """O kappa só veta: eco e trilha com direção confiável e mais de TOL_K de diferença."""
    k = e.get("kappa")
    return (e.get("confiavel") and k is not None and t.get("kappa") is not None
            and abs(float(k) - t["kappa"]) > TOL_K)


def parametros_fusao(banda_hz, c=343.0):
    """Incerteza e porta da fusão pela resolução da banda (c/2B). A audível (2–20,5 kHz, 0,9 cm) fica com os valores
    do simulador (σ 3 mm, porta 1,5–3 cm). A de 16–20,5 kHz (3,8 cm) precisa de σ ≈ 1 cm e porta 2,9–4,4 cm: em 11/12
    o mesmo eco variou 1,5–4 cm entre disparos e a porta de 3 cm partiu o eco do teto em quatro trilhas (S19)."""
    f1, f2 = (float(x) for x in banda_hz)
    res = float(c) / (2.0 * max(1.0, f2 - f1))
    sigma = max(SIGMA_R, res / 4.0)
    return {"sigma_r": sigma, "porta_m": max(PORTA_M, 3.0 * sigma), "porta_max_m": max(PORTA_MAX_M, 1.15 * res)}


def _atualizar(t, sigma_r=SIGMA_R):
    rs = [float(e["r"]) for e in t["membros"].values()]
    t["centro"] = float(np.median(rs))
    t["sigma"] = 1.4826 * float(np.median(np.abs(np.asarray(rs) - t["centro"]))) if len(rs) >= 3 else sigma_r
    ks = [float(e["kappa"]) for e in t["membros"].values() if e.get("confiavel") and e.get("kappa") is not None]
    t["kappa"] = float(np.median(ks)) if ks else None


def associar(disparos, porta_m=PORTA_M, porta_max_m=PORTA_MAX_M, sigma_r=SIGMA_R):
    """Trilhas de ecos entre disparos, na ordem dos disparos (determinístico).

    O 1º disparo abre uma trilha por eco. Em cada disparo seguinte, cada retorno entra na trilha cujo centro (a mediana
    dos membros) está mais perto, dentro da porta (3σ da trilha e do eco, entre porta_m e porta_max_m), sem veto de
    kappa e com no máximo um retorno por disparo em cada trilha (dois picos próximos no mesmo disparo ficam em trilhas
    diferentes). Os pares são aceitos do mais perto para o mais longe; quem sobra abre trilha nova."""
    trilhas = []
    for s, lista in enumerate(disparos):
        ecos_s = sorted((e for e in (lista or []) if isinstance(e, dict) and e.get("r") is not None),
                        key=lambda e: float(e["r"]))  # a ordem dentro do disparo não muda as trilhas
        pares = []
        for ti, t in enumerate(trilhas):
            porta = min(max(porta_m, 3.0 * math.hypot(t["sigma"], sigma_r)), porta_max_m)
            for i, e in enumerate(ecos_s):
                dr = abs(float(e["r"]) - t["centro"])
                if dr <= porta + 1e-12 and not _veto_kappa(t, e):
                    pares.append((round(dr, 9), ti, i))
        pares.sort()
        mudaram, e_usados = set(), set()
        for _, ti, i in pares:
            if ti in mudaram or i in e_usados:
                continue
            trilhas[ti]["membros"][s] = ecos_s[i]
            mudaram.add(ti)
            e_usados.add(i)
        for i, e in enumerate(ecos_s):
            if i not in e_usados:
                trilhas.append({"id": f"T{len(trilhas) + 1}", "membros": {s: e}})
                mudaram.add(len(trilhas) - 1)
        for ti in sorted(mudaram):
            _atualizar(trilhas[ti], sigma_r)
    return trilhas


def _mediana_ou(v, padrao=None):
    v = [float(x) for x in v if x is not None]
    return float(np.median(v)) if v else padrao


def _fundir_trilha(t, n, metodo, sigma_r=SIGMA_R):
    """Eco fundido de uma trilha (formato do eco.analisar + apoio, n, MAD, as três estimativas e os atípicos)."""
    ss = sorted(t["membros"])
    membros = [t["membros"][s] for s in ss]
    rs = [float(e["r"]) for e in membros]
    st = estatisticas(rs, [_qualidade(e) for e in membros], piso=2 * sigma_r)
    atip = {a["i"] for a in st["atipicos"]}
    r = {"mediana": st["mediana"], "media": st["media"], "ponderada": st["ponderada"]}[metodo]
    conf = [e for e in membros if e.get("confiavel") and e.get("kappa") is not None]
    ks = [float(e["kappa"]) for e in conf]
    confiavel = 2 * len(conf) >= len(membros) and (not ks or max(ks) - min(ks) <= 2 * TOL_K)
    kappa = _mediana_ou(ks) if ks else _mediana_ou([e.get("kappa") for e in membros])
    eco = {"r": _r(r), "nivel": round(_mediana_ou([e.get("nivel") for e in membros], -60.0), 1),
           "kappa": None if kappa is None else round(max(-1.0, min(1.0, kappa)), 2), "confiavel": bool(confiavel)}
    if any("r_soma" in e for e in membros):
        eco["r_soma"] = _r(_mediana_ou([e.get("r_soma") for e in membros]), 4)
    if any(e.get("alto") for e in membros):
        chaves = sorted({k for e in membros for k in (e.get("alto") or {})})
        meds = {k: _mediana_ou([(e.get("alto") or {}).get(k) for e in membros]) for k in chaves}
        eco["alto"] = {k: round(v, 1) for k, v in meds.items() if v is not None}
    if any(e.get("cima_db") is not None for e in membros):
        eco["cima_db"] = round(_mediana_ou([e.get("cima_db") for e in membros]), 1)
    if any("duas_bandas" in e for e in membros):
        eco["duas_bandas"] = 2 * sum(1 for e in membros if e.get("duas_bandas")) >= len(membros)
    apoio = len(membros) - len(atip)
    eco.update({"apoio": apoio, "n": n, "mad_m": _r(st["mad"]), "r_media": _r(st["media"]),
                "r_mediana": _r(st["mediana"]), "r_ponderada": _r(st["ponderada"]),
                "atipicos": [{"disparo": ss[a["i"]] + 1, "r": _r(a["valor"]), "motivo": a["motivo"]}
                             for a in st["atipicos"]],
                "repetivel": apoio == n, "disparos": [s + 1 for s in ss], "trilha": t["id"]})
    return eco, st, ss


def fundir(disparos, metodo="mediana", porta_m=PORTA_M, min_apoio=None, porta_max_m=PORTA_MAX_M, sigma_r=SIGMA_R):
    """Ecos de vários disparos da mesma posição → {"ecos": [...], "trilhas": [...]}.

    `disparos` = lista (um por disparo, na ordem) de listas de ecos no formato do eco.analisar (r, r_soma, nivel,
    kappa, confiavel, alto, cima_db). `metodo`: "mediana" (padrão, robusta), "media" ou "ponderada" (pela qualidade do
    eco). Determinística: fundir(d[:4]) dá sempre o estado 4, com ou sem o 5º disparo depois.

    Entram em "ecos" as trilhas vistas na maioria dos disparos (apoio ≥ ⌈n/2⌉, ou min_apoio); as outras ficam em
    "trilhas" com nos_ecos=False, para inspeção. Cada eco fundido traz apoio (disparos que o sustentam, sem os
    atípicos), n, mad_m, r_media, r_mediana, r_ponderada, atipicos e repetivel (apoio == n). Quando uma trilha falta
    num disparo e esse disparo tem um retorno solto em ≈ k vezes a distância dela (k ≥ 2), o retorno é marcado como
    tardio (pode ser o eco duplo dela) e a trilha mostra como ficaria a estatística se ele fosse o mesmo retorno."""
    if metodo not in METODOS:
        raise ValueError(f"metodo deve ser {', '.join(METODOS)}")
    n = len(disparos)
    minimo = int(min_apoio) if min_apoio is not None else max(1, int(math.ceil(n / 2.0)))
    trilhas = associar(disparos, porta_m, porta_max_m, sigma_r)
    ecos, saida = [], []
    for t in trilhas:
        eco, st, ss = _fundir_trilha(t, n, metodo, sigma_r)
        nos = eco["apoio"] >= minimo
        item = {"id": t["id"], "r": eco["r_mediana"], "kappa": eco["kappa"], "apoio": eco["apoio"],
                "n": n, "disparos": eco["disparos"], "nos_ecos": nos, "mad_m": eco["mad_m"],
                "membros": [{"disparo": s + 1, "r": _r(t["membros"][s]["r"]),
                             "kappa": t["membros"][s].get("kappa"), "nivel": t["membros"][s].get("nivel"),
                             "confiavel": bool(t["membros"][s].get("confiavel"))} for s in ss],
                "atipicos": eco["atipicos"], "faltou_em": [s + 1 for s in range(n) if s not in t["membros"]]}
        if not nos:
            item["motivo_fora"] = f"visto em {eco['apoio']} de {n} disparos (mínimo {minimo})"
        if nos:
            ecos.append(eco)
        saida.append(item)
    _tardios(saida, n, sigma_r)
    ecos.sort(key=lambda e: (e["r"], e["trilha"]))
    return {"ecos": ecos, "trilhas": saida, "n": n, "metodo": metodo, "minimo_apoio": minimo,
            "porta": {"sigma_r": round(sigma_r, 4), "porta_m": round(porta_m, 4), "porta_max_m": round(porta_max_m, 4)}}


def _tardios(trilhas, n, sigma_r=SIGMA_R):
    """Retorno solto num disparo em que uma trilha faltou, em ≈ k× a distância dela: marcado e inspecionável."""
    por_id = {t["id"]: t for t in trilhas}
    soltos = [t for t in trilhas if not t["nos_ecos"]]
    for t in trilhas:
        if not t["nos_ecos"] or not t["faltou_em"] or not t["r"]:
            continue
        no_lugar = []
        for s in t["faltou_em"]:
            for u in soltos:
                m = next((x for x in u["membros"] if x["disparo"] == s), None)
                if m is None:
                    continue
                q = m["r"] / t["r"]
                k = int(round(q))
                if k >= 2 and abs(q - k) <= 0.02 * k:
                    no_lugar.append({"disparo": s, "r": m["r"], "trilha": u["id"], "razao": round(q, 3)})
                    por_id[u["id"]]["leitura"] = (
                        f"tardio: {_br(q, 2)}× a trilha {t['id']} ({_br(t['r'], 3)} m), que faltou no disparo {s} — "
                        f"pode ser o eco de ordem {k} dela, não um refletor novo")
        if no_lugar:
            t["no_lugar"] = no_lugar
            valores = {x["disparo"]: x["r"] for x in t["membros"]}
            valores.update({x["disparo"]: x["r"] for x in no_lugar})
            st = estatisticas([valores[s] for s in sorted(valores)], piso=2 * sigma_r)
            t["se_fosse_o_mesmo"] = {
                "r_mediana": _r(st["mediana"]), "r_media": _r(st["media"]), "mad_m": _r(st["mad"]),
                "atipicos": [{"disparo": sorted(valores)[a["i"]], "r": _r(a["valor"]), "motivo": a["motivo"]}
                             for a in st["atipicos"]],
                "leitura": "a mediana quase não muda e o retorno tardio sai como atípico; a média simples é puxada"}


# =========================================================================== resposta por faixa
def _nome(bloco, lo, hi):
    return f"{bloco}:{lo / 1000:g}-{hi / 1000:g}"


def _faixa(snr):
    if snr is None:
        return None
    return "útil" if snr >= FAIXA_SNR[1] else "fraca" if snr >= FAIXA_SNR[0] else "insuficiente"


def _db(p):
    return 10.0 * np.log10(np.maximum(p, 1e-30))


def _env_grade(P, td, taxa, c, passo, nbins, D_ADJ):
    """Potência por amostra → máximo em cada caixa de `passo` m de distância (r da ida e volta, já sem D_ADJ)."""
    i = np.arange(P.shape[-1], dtype=float)
    r = ((i - td) * c / taxa + D_ADJ) / 2.0
    b = np.floor(r / passo + 0.5).astype(int)
    ok = (b >= 0) & (b < nbins)
    out = np.zeros(P.shape[:-1] + (nbins,))
    for idx in np.ndindex(P.shape[:-1]):
        np.maximum.at(out[idx], b[ok], P[idx][ok])
        vazio = out[idx] <= 0
        if vazio.any() and (~vazio).any():
            out[idx][vazio] = np.interp(np.flatnonzero(vazio), np.flatnonzero(~vazio), out[idx][~vazio])
    return out


def _janelas(env_db_canal, ruido_db, passo, insuficiente):
    """Para cada janela de atraso: o pico (chegada), energia relativa ao som direto, SNR e qualidade."""
    out = []
    E = _eco()
    for a, b in JANELAS_M:
        i0, i1 = int(round(a / passo)), min(len(env_db_canal) - 1, int(round(b / passo)))
        if i1 - i0 < 3:
            continue
        v = env_db_canal[i0:i1 + 1]
        j = int(np.argmax(v))
        # refina só um máximo local de verdade: na borda da janela o pico é do vizinho e a parábola extrapolaria
        r = (float(E.parabola(env_db_canal, i0 + j)) if 0 < j < len(v) - 1 else float(i0 + j)) * passo
        pico = float(v[j])
        snr = pico - float(ruido_db)
        prom = pico - float(np.median(v))
        if insuficiente:
            q = "faixa insuficiente"
        elif snr >= 15 and prom >= 6:
            q = "boa"
        elif snr >= 6 and prom >= 3:
            q = "fraca"
        else:
            q = "nada"
        out.append({"de_m": a, "ate_m": b, "r_m": round(r, 3), "rel_db": round(pico, 1), "snr_db": round(snr, 1),
                    "destaque_db": round(prom, 1), "q": q})
    return out


def analisar_faixas(d, agenda, taxa, blocos, c, deslocamento_s=None, subfaixas=None, r_max=R_MAX):
    """Resposta de um disparo por faixa de frequência, alto-falante, microfone e distância.

    d: gravação [amostras][microfones]; agenda e blocos: os do eco.montar_sinal. Em cada bloco de varredura, cada
    subfaixa (padrão: no bloco au, 2–5, 5–9, 9–14 e 14–20,5 kHz, mais a banda inteira; no us, 16–20,5 kHz) passa pela
    mesma deconvolução do eco.py, as repetições são somadas (são do mesmo disparo, sincronizadas pela agenda) e o som
    direto de cada alto-falante vira a referência (0 dB e distância 0). Devolve:
    - faixas[nome]: env_db (potência relativa ao som direto, [alto-falante][microfone][caixa de 1 cm]), ruído e SNR
      do som direto por canal, a "faixa" (útil, fraca, insuficiente) e as janelas de atraso por canal;
    - sistema: por faixa, o ganho do som direto (dB, relativo à melhor faixa), o ruído e o SNR;
    - insuficientes: as faixas em que o som direto fica a menos de 10 dB do ruído (o aparelho não toca ou não ouve
      ali: um eco ausente nelas não quer dizer nada);
    - integral: a resposta complexa das bandas inteiras nos primeiros 60 ms (para conferir casos ambíguos)."""
    E = _eco()
    d = np.asarray(d, dtype=float)
    if d.ndim == 1:
        d = d[:, None]
    nmic = d.shape[1]
    subfaixas = subfaixas or SUBFAIXAS
    nbins = int(round(r_max / PASSO_M)) + 1
    pre = int(PRE_S * taxa)
    pos_int = int(INTEGRAL_S * taxa)
    o = None
    if deslocamento_s is not None:
        o = int(round(float(deslocamento_s) * taxa))
    else:  # o atraso pelo bloco de pente mais nítido (S13), nunca pelo 1º bloco às cegas
        def hs_de(ib):
            b = blocos[ib]
            return [E.deconv_analitico(d[:, m], E.modelo(b, taxa), b["banda"], b["janela"], taxa) for m in range(nmic)]
        ref = E.deslocamento_blocos(hs_de, agenda, blocos, taxa) if hasattr(E, "deslocamento_blocos") else None
        if ref is not None:
            o = ref[0]
    out = {"taxa": int(taxa), "c": float(c), "passo_m": PASSO_M, "r_max": float(r_max), "faixas": {},
           "integral": {}, "sistema": {}, "insuficientes": [], "canais": nmic}
    for ib, b in enumerate(blocos):
        if b.get("tipo") != "var":
            continue
        mod = E.modelo(b, taxa)
        nfft = 1 << int(math.ceil(math.log2(len(d) + len(mod))))
        X = np.fft.rfft(mod, nfft)
        f = np.fft.rfftfreq(nfft, 1.0 / taxa)
        Y = [np.fft.rfft(d[:, m], nfft) for m in range(nmic)]
        X2 = np.abs(X) ** 2
        if b["janela"] == "mf":
            base = [y * np.conj(X) / np.max(X2) for y in Y]
        else:
            base = [y * np.conj(X) / (X2 + 1e-3 * np.max(X2)) for y in Y]
        lista = [tuple(x) for x in subfaixas.get(b["nome"], ())]
        banda = tuple(b["banda"])
        if banda not in lista:
            lista.append(banda)
        onsets = [s for (j, k, s) in agenda if j == ib]
        pos = int(min(0.35, b["periodo"] - b["dur"] - 0.02) * taxa)
        pos = min(pos, int((2 * r_max / c + 0.006) * taxa))
        for lo, hi in lista:
            lo, hi = max(lo, banda[0]), min(hi, banda[1])
            if hi - lo < 500:
                continue
            tipo = b["janela"] if b["janela"] == "bh" else "tukey"
            w = E._janela(f, (lo, hi), tipo)
            hs = []
            for m in range(nmic):
                cheio = np.zeros(nfft, complex)
                H = base[m] * w
                cheio[:len(H)] = H
                cheio[1:len(H) - 1] *= 2
                hs.append(np.fft.ifft(cheio)[:len(d)])
            if o is None:
                o = E.achar_deslocamento(hs, onsets, taxa)
            nome = _nome(b["nome"], lo, hi)
            fx = _faixa_de(hs, agenda, ib, o, pre, pos, pos_int, taxa, c, nbins, E)
            if fx is None:
                continue
            fx.update({"bloco": b["nome"], "banda": [lo, hi]})
            out["faixas"][nome] = fx
            if (lo, hi) == banda:
                out["integral"][b["nome"]] = fx.pop("_integral")
            else:
                fx.pop("_integral", None)
    out["deslocamento_s"] = None if o is None else round(o / taxa, 6)
    if out["faixas"]:
        melhor = max(f["direto_db"] for f in out["faixas"].values())
        for nome, fx in out["faixas"].items():
            ins = fx["faixa"] == "insuficiente"
            if ins:
                out["insuficientes"].append(nome)
            fx["janelas"] = {canal: _janelas(fx["env_db"][k][m], fx["ruido_db"][k][m], PASSO_M, ins)
                             for k in range(fx["env_db"].shape[0]) for m in range(fx["env_db"].shape[1])
                             for canal in [f"a{k}m{m}"]}
            out["sistema"][nome] = {"ganho_direto_db": round(fx["direto_db"] - melhor, 1),
                                    "snr_direto_db": fx["snr_direto_db"],
                                    "ruido_db": round(float(np.median(fx["ruido_db"])), 1), "faixa": fx["faixa"]}
    return out


def _faixa_de(hs, agenda, ib, o, pre, pos, pos_int, taxa, c, nbins, E):
    """Uma faixa: envelope por alto-falante e microfone, som direto, ruído e a resposta integral."""
    nmic = len(hs)
    env, td_l, ruido, direto, integ = [], [], [], [], []
    for k in (0, 1):
        segs = [np.array([h[o + s - pre:o + s + pos] for h in hs]) for (j, kk, s) in agenda
                if j == ib and kk == k and o + s - pre >= 0 and o + s + pos <= len(hs[0])]
        if not segs:
            return None
        m = np.mean(segs, axis=0)
        adj = k if nmic > 1 else 0
        j = int(np.argmax(np.abs(m[adj, :pre + int(0.003 * taxa)])))
        td = E.parabola(np.abs(m[adj]), j)
        P = np.abs(m) ** 2
        p_dir = float(np.max(P[adj, max(0, j - 2):j + 3]))
        nz = np.mean(P[:, :max(8, pre - int(0.001 * taxa))], axis=1) + 1e-30
        env.append(_env_grade(P / p_dir, td, taxa, c, PASSO_M, nbins, E.D_ADJ))
        td_l.append(round(float(td), 3))
        ruido.append([float(_db(x / p_dir)) for x in nz])
        direto.append(float(_db(p_dir)))
        integ.append(m[:, :pre + pos_int].astype(np.complex64))
    env = np.array(env)
    ruido_db = np.array(ruido)
    snr_canais = [-ruido_db[k][k if nmic > 1 else 0] for k in (0, 1)]
    snr = round(float(np.median(snr_canais)), 1)
    return {"env_db": _db(env).astype(np.float32), "td": td_l, "ruido_db": np.round(ruido_db, 1),
            "direto_db": float(np.median(direto)), "snr_direto_db": snr, "faixa": _faixa(snr),
            "_integral": np.array(integ)}


def resumo_faixas(fx):
    """O que vai para o JSON do disparo: sistema, faixas insuficientes e as janelas por canal (sem os envelopes)."""
    if not fx:
        return None
    return {"sistema": fx.get("sistema"), "insuficientes": list(fx.get("insuficientes") or []),
            "deslocamento_s": fx.get("deslocamento_s"), "passo_m": fx.get("passo_m"),
            "janelas": {n: f.get("janelas") for n, f in (fx.get("faixas") or {}).items()}}


def salvar_resposta(fx, caminho):
    """Resposta compacta (envelopes de 1 cm em float16) e integral (complexa) num .npz comprimido."""
    arrays, meta = {}, {"taxa": fx.get("taxa"), "c": fx.get("c"), "passo_m": fx.get("passo_m"),
                        "r_max": fx.get("r_max"), "deslocamento_s": fx.get("deslocamento_s"),
                        "insuficientes": fx.get("insuficientes"), "sistema": fx.get("sistema"), "faixas": {}}
    for i, (nome, f) in enumerate(sorted((fx.get("faixas") or {}).items())):
        arrays[f"env{i}"] = np.asarray(f["env_db"], dtype=np.float16)
        meta["faixas"][nome] = {"arq": f"env{i}", "bloco": f.get("bloco"), "banda": f.get("banda"),
                                "td": f.get("td"), "ruido_db": np.asarray(f["ruido_db"]).tolist(),
                                "snr_direto_db": f.get("snr_direto_db"), "faixa": f.get("faixa")}
    meta["integral"] = {}
    for i, (nome, h) in enumerate(sorted((fx.get("integral") or {}).items())):
        arrays[f"int{i}"] = np.asarray(h, dtype=np.complex64)
        meta["integral"][nome] = f"int{i}"
    pasta = os.path.dirname(caminho)
    if pasta:
        os.makedirs(pasta, exist_ok=True)
    tmp = caminho + ".tmp.npz"
    np.savez_compressed(tmp, meta=np.array(json.dumps(meta, ensure_ascii=False)), **arrays)
    os.replace(tmp, caminho)
    return caminho


def ler_resposta(caminho):
    """O que salvar_resposta gravou: {"meta", "env": {faixa: [alto][mic][caixa] em dB}, "integral": {...}}."""
    with np.load(caminho, allow_pickle=False) as z:
        meta = json.loads(str(z["meta"]))
        env = {nome: z[f["arq"]].astype(np.float32) for nome, f in meta["faixas"].items()}
        integ = {nome: z[a] for nome, a in (meta.get("integral") or {}).items()}
    return {"meta": meta, "env": env, "integral": integ}


# =========================================================================== mudanças entre disparos
def _envs(resp):
    """Aceita a saída de ler_resposta ou de analisar_faixas: {faixa: (env_db, ruido_db, faixa)}."""
    if "env" in resp:
        return {n: (resp["env"][n], np.asarray(resp["meta"]["faixas"][n]["ruido_db"], float),
                    resp["meta"]["faixas"][n].get("faixa")) for n in resp["env"]}
    return {n: (np.asarray(f["env_db"], float), np.asarray(f["ruido_db"], float), f.get("faixa"))
            for n, f in (resp.get("faixas") or {}).items()}


def _grupos(idx, passo, junta_m=0.1):
    """Índices de caixas → trechos contínuos (juntando buracos menores que junta_m)."""
    out = []
    for i in idx:
        if out and (i - out[-1][-1]) * passo <= junta_m:
            out[-1].append(i)
        else:
            out.append([i])
    return out


def mudancas(respostas, tempos, faixas=None):
    """O que mudou entre os disparos de uma posição, na ordem em que foram feitos.

    A parte estável é a mediana dos disparos, caixa a caixa (1 cm), em cada faixa útil; o resíduo de cada disparo é
    medido contra um modelo de ruído (o fundo daquele disparo + uma variação relativa normal de EPS_REL) e somado nos
    quatro canais (2 alto-falantes × 2 microfones). Depois:
    - interferência de banda larga: o fundo de um disparo subiu RUIDO_SUBIU_DB ou mais na maioria das faixas;
    - o celular se mexeu: mudou uma fração grande (GLOBAL_FRAC) dos ecos fortes, em vários lugares ao mesmo tempo;
    - movimento perto de X m: mudança no mesmo lugar (±JUNTA_MUD_M) em 2 ou mais disparos, variando de um para o outro;
    - algo mudou (perto de X m): mudança num disparo só, ou que mudou e ficou (degrau: porta, móvel);
    - nada detectável: nenhuma mudança acima do limiar. Isso NÃO quer dizer sala vazia: quem fica parado entra na parte
      estável e a respiração (milímetros) não aparece entre disparos (use o modo completo, que tem o trem de chirps).
    Devolve nivel, conclusao, por_disparo, achados, sensibilidade e a nota."""
    n = len(respostas)
    base = {"nivel": "nada detectável", "disparos": n,
            "nota": ("sem mudança detectável não quer dizer sala vazia: quem fica parado entra na parte estável, e a "
                     "respiração (milímetros) não aparece entre disparos")}
    if n < 2:
        return dict(base, conclusao="só um disparo: nada a comparar")
    envs = [_envs(r) for r in respostas]
    comuns = sorted(set.intersection(*[set(e) for e in envs]))
    if faixas:
        comuns = [f for f in comuns if f in faixas]
    uteis = [f for f in comuns if sum(1 for e in envs if e[f][2] != "insuficiente") * 2 > n]
    if not uteis:
        return dict(base, nivel="sem dados", conclusao="nenhuma faixa útil em comum entre os disparos")
    passo = float((respostas[0].get("meta") or respostas[0]).get("passo_m") or PASSO_M)
    tempos = [float(t) for t in tempos] if tempos is not None and len(tempos) == n else [float(i) for i in range(n)]
    por = [{"k": s + 1, "t_s": round(tempos[s] - tempos[0], 2), "ruido_subiu_db": [], "global_pct": [],
            "trechos": []} for s in range(n)]
    sens = []
    for nome in uteis:
        A = np.array([10 ** (e[nome][0].astype(float) / 20.0) for e in envs])  # [disparo][alto][mic][caixa]
        nz = np.array([10 ** (np.asarray(e[nome][1], float) / 20.0) for e in envs])  # [disparo][alto][mic]
        nbins = A.shape[-1]
        lim = int(round(0.45 / passo))
        med = np.median(A, axis=0)
        nz_med = np.median(nz, axis=0)
        sens.append(float(np.median(20 * np.log10(nz_med + 1e-30))))
        sigma = np.sqrt((2.0 * np.maximum(nz, nz_med[None]))[..., None] ** 2 + (EPS_REL * med[None]) ** 2)
        z2 = (np.abs(A - med[None]) / sigma) ** 2
        zc = np.sqrt(np.mean(z2, axis=(1, 2)))  # [disparo][caixa]: RMS nos canais
        ks = np.ones(SUAVE_MUD) / float(SUAVE_MUD)
        zc = np.sqrt(np.array([np.convolve(z ** 2, ks, mode="same") for z in zc]))
        zc[:, :lim] = 0.0
        forte = np.mean(med, axis=(0, 1)) > (10 ** (FORTE_DB / 20.0)) * float(np.mean(nz_med))
        forte[:lim] = False
        subiu = 20 * np.log10(np.median(nz, axis=(1, 2)) / (np.median(nz_med) + 1e-30))
        for s in range(n):
            por[s]["ruido_subiu_db"].append(round(float(subiu[s]), 1))
            frac = float(np.mean(zc[s][forte] > Z_LIM)) if forte.any() else 0.0
            por[s]["global_pct"].append(round(100 * frac, 1))
            idx = np.flatnonzero(zc[s] > Z_LIM)
            for g in _grupos(list(idx), passo):
                w = zc[s][g] ** 2
                r = float(np.sum(np.asarray(g) * w) / np.sum(w)) * passo
                por[s]["trechos"].append({"faixa": nome, "r_m": round(r, 2), "z": round(float(np.max(zc[s][g])), 1),
                                          "largura_m": round((g[-1] - g[0] + 1) * passo, 2),
                                          "sinal": round(float(np.mean(np.sign((A[s] - med)[..., g]))), 2)})
    return _concluir(base, por, uteis, n, tempos, sens, passo)


def _lugares(trechos, minimo):
    """Trechos de um disparo → lugares (r) que mudaram em pelo menos `minimo` faixas, juntando os vizinhos."""
    out = []
    for t in sorted(trechos, key=lambda t: t["r_m"]):
        fx = {x["faixa"] for x in trechos if abs(x["r_m"] - t["r_m"]) <= JUNTA_MUD_M}
        if len(fx) < minimo:
            continue
        if out and t["r_m"] - out[-1]["r_ultimo"] <= JUNTA_MUD_M:
            g = out[-1]
            g["r_ultimo"] = max(g["r_ultimo"], t["r_m"] + t.get("largura_m", 0.0) / 2)
            if t["z"] > g["z"]:
                g.update(r_m=t["r_m"], z=t["z"])
            g["sinais"].append(t["sinal"])
        else:
            meia = t.get("largura_m", 0.0) / 2
            out.append({"r_m": t["r_m"], "r_primeiro": t["r_m"] - meia, "r_ultimo": t["r_m"] + meia, "z": t["z"],
                        "sinais": [t["sinal"]]})
    return out


def _espalhado(lg):
    """Mudou em muitos lugares ao mesmo tempo (o celular se mexeu): 4 lugares ou mais, ou meio metro de ecos
    mudados ao todo, espalhados por mais de 1 m. Uma pessoa ou uma porta mudam um lugar (e uns ecos dela)."""
    if not lg:
        return False
    extensao = sum(g["r_ultimo"] - g["r_primeiro"] for g in lg)
    span = max(g["r_ultimo"] for g in lg) - min(g["r_primeiro"] for g in lg)
    return (len(lg) >= LUGARES_MEXEU or extensao >= 0.5) and span >= MEXEU_SPAN_M


def _br1(x):
    return f"{x:.1f}".replace(".", ",")


def _concluir(base, por, uteis, n, tempos, sens, passo):
    """Junta as faixas: interferência, celular que se mexeu, achados coerentes no tempo, e o nível da conclusão."""
    meia = len(uteis) / 2.0
    minimo = max(1, int(math.ceil(len(uteis) / 2.0)))
    interf = [p["k"] for p in por if sum(1 for x in p["ruido_subiu_db"] if x >= RUIDO_SUBIU_DB) > meia]
    lugares = {p["k"]: _lugares(p["trechos"], minimo) for p in por}
    mexeu = []
    for p in por:
        if p["k"] in interf:
            continue
        if _espalhado(lugares[p["k"]]) or sum(1 for x in p["global_pct"] if x >= 100 * GLOBAL_FRAC) > meia:
            mexeu.append(p["k"])
    # achados: o mesmo lugar (±JUNTA_MUD_M) em disparos diferentes
    achados = []
    for p in por:
        if p["k"] in interf or p["k"] in mexeu:
            continue
        for g in lugares[p["k"]]:
            a = next((a for a in achados if abs(a["r_m"] - g["r_m"]) <= JUNTA_MUD_M), None)
            if a is None:
                achados.append({"r_m": g["r_m"], "disparos": set(), "z_max": g["z"], "sinais": {}, "rs": {}})
                a = achados[-1]
            a["disparos"].add(p["k"])
            a["z_max"] = max(a["z_max"], g["z"])
            a["sinais"].setdefault(p["k"], []).extend(g["sinais"])
            a["rs"][p["k"]] = g["r_m"]
    for a in achados:
        ks = sorted(a["disparos"])
        sinais = [float(np.mean(a["sinais"][k])) for k in ks]
        rs = [a["rs"][k] for k in ks]
        contiguos = ks == list(range(ks[0], ks[-1] + 1))
        # degrau: os disparos com resíduo são seguidos, no começo ou no fim, mudam no mesmo sentido e no MESMO lugar
        degrau = (len(ks) >= 2 and contiguos and (ks[0] == 1 or ks[-1] == n) and len(ks) < n
                  and max(rs) - min(rs) <= MESMO_LUGAR_M
                  and (all(x > 0.3 for x in sinais) or all(x < -0.3 for x in sinais)))
        a["tipo"] = "degrau" if degrau else ("variação" if len(ks) >= 2 else "um disparo")
        if degrau:  # a parte estável já tem o estado novo quando ele domina: diga ENTRE quais disparos mudou
            a["mudou_entre"] = [ks[-1], ks[-1] + 1] if ks[0] == 1 else [ks[0] - 1, ks[0]]
        a["disparos"] = ks
        a["r_por_disparo"] = {str(k): r for k, r in zip(ks, rs)}
        a["detectado_em_s"] = round(tempos[ks[0] - 1] - tempos[0], 2)
        a["z_max"] = round(a["z_max"], 1)
        del a["sinais"], a["rs"]
    achados.sort(key=lambda a: (-len(a["disparos"]), -a["z_max"]))
    for p in por:
        p["trechos"] = p["trechos"][:8]
    out = dict(base, por_disparo=por, achados=achados, faixas=uteis,
               sensibilidade={"ruido_db_rel_direto": round(float(np.median(sens)), 1) if sens else None,
                              "leitura": "mudanças menores que o ruído + ~0,7 dB não aparecem"})
    variam = [a for a in achados if a["tipo"] == "variação"]
    # quem anda muda de lugar: mudanças em disparos diferentes, em lugares diferentes (fora os degraus)
    soltos = [a for a in achados if a["tipo"] != "degrau"]
    andou = len({k for a in soltos for k in a["disparos"]}) >= 2 and len(soltos) >= 2
    if mexeu:
        lg = [g for k in mexeu for g in lugares[k]]
        onde = f" (de {_br1(min(g['r_m'] for g in lg))} a {_br1(max(g['r_m'] for g in lg))} m)" if lg else ""
        out.update(nivel="o celular se mexeu", celular_mexeu_em=mexeu,
                   conclusao=f"o celular se mexeu no disparo {', '.join(map(str, mexeu))}: os ecos mudaram em muitos "
                             f"lugares ao mesmo tempo{onde}; as posições ficam menos confiáveis")
    elif (variam and n >= 3) or andou:
        principal = max(variam or soltos, key=lambda a: a["z_max"])
        rs = [r for a in (variam + soltos) for r in a["r_por_disparo"].values()]
        faixa = f", de {_br1(min(rs))} a {_br1(max(rs))} m" if max(rs) - min(rs) >= 0.2 else ""
        ks = sorted({k for a in (variam + soltos) for k in a["disparos"]})
        out.update(nivel=f"movimento perto de {_br1(principal['r_m'])} m",
                   conclusao=f"movimento perto de {_br1(principal['r_m'])} m (mudou em {len(ks)} disparos{faixa}; "
                             "pessoa, ventilador ou cortina: o sonar não diz o quê)")
    elif achados:
        a = achados[0]
        if a["tipo"] == "degrau":
            antes, depois = a["mudou_entre"]
            texto = (f"algo mudou perto de {_br1(a['r_m'])} m entre o disparo {antes} e o {depois} e ficou assim "
                     "(porta, móvel ou alguém que parou)")
        else:
            texto = f"algo mudou perto de {_br1(a['r_m'])} m (disparo {', '.join(map(str, a['disparos']))})"
        out.update(nivel="algo mudou", conclusao=texto)
    elif interf:
        out.update(nivel="interferência de banda larga",
                   conclusao=f"barulho de banda larga no disparo {', '.join(map(str, interf))} (porta, água, "
                             "conversa): ele fica fora da comparação; nos outros, nada detectável")
    else:
        out["conclusao"] = "nada detectável entre os disparos (isso não quer dizer sala vazia)"
    if interf and out["nivel"] != "interferência de banda larga":
        out["interferencia_em"] = interf
        out["conclusao"] += f"; barulho de banda larga no disparo {', '.join(map(str, interf))}"
    if sens and float(np.median(sens)) > -45.0:
        out["conclusao"] += "; ruído de fundo alto em todos os disparos: só mudanças fortes aparecem"
    return out


# =========================================================================== resolução
SEPARACOES_CM = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0, 20.0)
PIA_CM = {"torneira × parede de trás (backsplash)": (5.0, 12.0), "borda da cuba × torneira": (15.0, 30.0),
          "fundo da cuba × borda (profundidade)": (12.0, 20.0), "bancada × torneira (altura do bico)": (15.0, 25.0)}


def _pulso(b, banda, taxa):
    """Resposta da deconvolução a um impulso (o pulso da banda), complexa, centrada."""
    E = _eco()
    mod = E.modelo(b, taxa)
    y = np.concatenate([np.zeros(2000), mod, np.zeros(4000)])
    h = E.deconv_analitico(y, mod, banda, b["janela"] if b["janela"] == "bh" else "mf", taxa)
    return h, 2000


def _dois(h, i0, atraso, fase):
    """Soma de dois ecos iguais: o pulso em i0 e outro `atraso` amostras depois, com fase relativa `fase`."""
    n = len(h)
    k = np.fft.fftfreq(n)
    H = np.fft.fft(h)
    h2 = np.fft.ifft(H * np.exp(-2j * np.pi * k * atraso)) * np.exp(1j * fase)
    return h + h2


def _separa(env_db, i0, atraso, tol, prom_db=3.0, suave=1):
    """Saem DOIS picos distintos, um perto de cada eco (a menos de tol e de meia separação do lugar certo)? Um pico
    só no meio dos dois não conta: ele fica perto dos dois lugares quando a separação é pequena."""
    E = _eco()
    v = env_db
    if suave > 1:
        lin = 10 ** (v / 10.0)
        v = 10 * np.log10(np.convolve(lin, np.ones(suave) / suave, mode="same") + 1e-30)
    janela = slice(max(1, i0 - int(atraso) - 40), min(len(v) - 1, i0 + int(2 * atraso) + 40))
    pk = [i for i in E.picos(v[janela], float(np.max(v[janela])) - 25.0, prom_db, 60)]
    pk = [float(E.parabola(v, janela.start + i)) for i in pk]  # índice absoluto
    t = min(tol, atraso / 2.0)
    a = [p for p in pk if abs(p - i0) <= t]
    b = [p for p in pk if abs(p - (i0 + atraso)) <= t]
    return any(x != y for x in a for y in b)


def resolucao(blocos=None, c=343.2, taxa=48000, separacoes_cm=SEPARACOES_CM, snr_db=40.0, fases=8, semente=0,
              l_mic=None):
    """Menor separação (em distância, ida e volta / 2) entre dois refletores iguais que cada banda distingue.

    - teórica: largura do pulso da banda a −6 dB e o critério de Sparrow (a soma de dois pulsos tem vale ≥ 3 dB entre
      eles em pelo menos metade das fases relativas: dois ecos chegam com fase qualquer);
    - ensaio: dois ecos iguais na gravação simulada, com ruído (snr_db) e fases sorteadas, a mesma deconvolução e o
      detector de picos (proeminência 3 dB). Separa quando os dois picos saem a ±1 cm da verdade em ≥ 80 % das
      tentativas. Também com a suavização que o eco.ecos_banda usa antes de procurar ecos (largura da linha de
      microfones), que é o limite do detector atual da varredura.
    Devolve, por banda, os números e a leitura para a pia (cuba, bancada e torneira). Reproduzível (semente)."""
    E = _eco()
    blocos = blocos or E.BLOCOS_COMPLETO
    l_mic = E.L_MIC if l_mic is None else l_mic
    rng = np.random.default_rng(semente)
    bandas = {}
    for b in blocos:
        if b.get("tipo") != "var":
            continue
        lista = [tuple(b["banda"])] + [tuple(x) for x in SUBFAIXAS.get(b["nome"], ()) if tuple(x) != tuple(b["banda"])]
        for banda in lista:
            bandas[_nome(b["nome"], *banda)] = (b, banda)
    suave = max(1, int(round(l_mic / c * taxa)) + 1)
    out = {"c_m_s": c, "taxa": taxa, "snr_db": snr_db, "bandas": {}, "suavizacao_detector_amostras": suave}
    cm_por_amostra = c / taxa / 2 * 100
    for nome, (b, banda) in bandas.items():
        h, i0 = _pulso(b, banda, taxa)
        env = np.abs(h) ** 2
        pk = float(env[i0])
        acima = np.flatnonzero(env >= pk / 4)
        larg_cm = (acima[-1] - acima[0] + 1) * cm_por_amostra if acima.size else None
        sparrow = None
        for dcm in np.arange(0.25, 30.0, 0.25):
            atraso = 2 * dcm / 100 / c * taxa
            vales = 0
            for ph in np.linspace(0, 2 * np.pi, fases, endpoint=False):
                v = np.abs(_dois(h, i0, atraso, ph)) ** 2
                a, z = int(i0), int(round(i0 + atraso))
                if z - a < 2:
                    continue
                vale = float(np.min(v[a:z + 1]))
                topo = min(float(np.max(v[max(0, a - 3):a + 4])), float(np.max(v[z - 3:z + 4])))
                vales += vale <= topo / 2
            if vales * 2 >= fases:
                sparrow = round(float(dcm), 2)
                break
        ensaio = {"detector_fino": None, "detector_da_varredura": None}
        for chave, sv in (("detector_fino", 1), ("detector_da_varredura", suave)):
            for dcm in separacoes_cm:
                atraso = 2 * dcm / 100 / c * taxa
                ok = 0
                for t in range(fases):
                    ph = float(rng.uniform(0, 2 * np.pi))
                    v = _dois(h, i0, atraso, ph)
                    ruido = (rng.standard_normal(len(v)) + 1j * rng.standard_normal(len(v))) / math.sqrt(2)
                    v = v + ruido * math.sqrt(pk) * 10 ** (-snr_db / 20)
                    ok += _separa(10 * np.log10(np.abs(v) ** 2 + 1e-30), i0, atraso, 1.0 / cm_por_amostra * 1.0, 3.0,
                                  sv)
                if ok >= 0.8 * fases:
                    ensaio[chave] = dcm
                    break
        out["bandas"][nome] = {"banda_hz": [banda[0], banda[1]], "largura_6db_cm": round(larg_cm, 2) if larg_cm else None,
                               "teorica_cm": sparrow, "ensaio_cm": ensaio["detector_fino"],
                               "ensaio_detector_varredura_cm": ensaio["detector_da_varredura"],
                               "limite_c_2b_cm": round(c / (2 * (banda[1] - banda[0])) * 100, 2)}
    out["pia"] = _leitura_pia(out["bandas"])
    return out


def _leitura_pia(bandas):
    """Compara a resolução das bandas com a distância entre as peças de uma pia, pelo detector fino (um canal, a
    resposta guardada no .npz) e pelo detector da varredura (os 4 canais somados e suavizados)."""
    def melhor(chave):
        return min(((v[chave], n) for n, v in bandas.items() if v.get(chave) is not None), default=(None, None))
    linhas = []
    for par, (a, b) in PIA_CM.items():
        linhas.append({"par": par, "separacao_tipica_cm": [a, b],
                       "bandas_que_separam": sorted(n for n, v in bandas.items()
                                                    if v["ensaio_cm"] is not None and v["ensaio_cm"] <= a),
                       "pelo_detector_da_varredura": sorted(
                           n for n, v in bandas.items() if v["ensaio_detector_varredura_cm"] is not None and
                           v["ensaio_detector_varredura_cm"] <= a)})
    fino, varr = melhor("ensaio_cm"), melhor("ensaio_detector_varredura_cm")
    return {"separacoes": linhas, "melhor_banda": fino[1], "melhor_cm": fino[0],
            "melhor_banda_varredura": varr[1], "melhor_cm_varredura": varr[0],
            "leitura": ("a separação é em DISTÂNCIA ao celular: duas peças à mesma distância não se separam em banda "
                        "nenhuma. Ponha o celular de modo que cuba, bancada e torneira fiquem a distâncias diferentes "
                        "(de frente para a torneira, a 40–60 cm dela) e leia a resposta por canal (disparo-*.npz, "
                        "detector fino): o detector da varredura soma os 4 canais e suaviza pelos 14 cm entre os "
                        "microfones, e por isso separa bem menos")}
