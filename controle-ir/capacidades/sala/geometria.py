"""Sonar da sala, parte da geometria: teto, paredes, medidas com faixa de confiança, pessoas e a fusão de duas
medições (celular girado no mesmo lugar). Só Python puro: roda igual no celular e nos testes.

Um eco é {r (m), kappa, confiavel, nivel (dB)}. kappa = cosseno do ângulo entre o eco e o comprimento do celular
(+1 frente/topo, -1 trás/conector, 0 de lado ou em cima). Uma medição só não separa esquerda de direita.
"""
import math
import random

TOL_R = 0.03          # m: o mesmo eco previsto e medido (as quinas ganham 20 % a mais)
TOL_K = 0.35          # kappa: direção compatível
R_MIN_PAREDE = 0.9    # mais perto que isso costuma ser móvel ou gente
ORDEM = ("A", "B", "C", "D")


def _piso(ecos):
    niveis = sorted(e["nivel"] for e in ecos) or [0.0]
    return niveis[max(0, int(len(niveis) * 0.2) - 1)]


def _peso(e, piso):
    """0,2–1 pelo nível do eco acima dos mais fracos."""
    return max(0.2, min(1.0, (e["nivel"] - piso + 2.0) / 12.0))


def _perto(ecos, r, tol, kappa=None, tol_k=TOL_K, usados=()):
    """O eco mais perto de r (dentro de tol) com direção compatível, ou None."""
    melhor = None
    for i, e in enumerate(ecos):
        if i in usados or abs(e["r"] - r) > tol:
            continue
        if kappa is not None and e.get("kappa") is not None and e.get("confiavel") and abs(e["kappa"] - kappa) > tol_k:
            continue
        if melhor is None or abs(e["r"] - r) < abs(ecos[melhor]["r"] - r):
            melhor = i
    return melhor


# --------------------------------------------------------------------------- teto
# Pesos do escore do teto (dB somados ao nível do eco). Medidos em 150 salas-caixa simuladas com áudio
# (testes/sala_cenas.py, `salas_audio`): o eco duplo teto-mesa-teto só aparece em parte delas (some no meio de
# outros ecos perto de 2h) e, com ~4 ecos por metro entre 4 e 8 m, um eco qualquer acha um "duplo" por acaso em 2r.
# Com +6 dB para o duplo, o teto certo perdia para uma parede lateral em 44 de 150 (regressão S15).
TETO_DUPLO_DB = 3.0      # o eco duplo em 2r
TETO_SEM_DUPLO_DB = 1.5  # eco forte cujo duplo deveria aparecer e não aparece
TETO_PRECISO_DB = 2.0    # direção confiável e |kappa| ≤ 0,05: alto-falantes e microfones estão no plano da mesa, o
                         # teto fica à mesma distância de todos; uma parede lateral pega ±0,1–0,2 do afastamento
                         # lateral deles
TETO_KAPPA_PRECISO = 0.05


def _num(v, casas=2):
    """Número para texto em português: 4.125 → "4,13" (as pistas vão para a resposta e para o memorial, S18)."""
    return f"{v:.{casas}f}".replace(".", ",")


def _escore_teto(ecos, i, forte, r_lim):
    """(escore, índice do duplo ou None, pistas) do eco i como teto."""
    e = ecos[i]
    s, pistas = e["nivel"], []
    # o duplo: o eco mais perto de 2r com direção compatível, não só o mais perto (S14)
    j = _perto(ecos, 2 * e["r"], 0.05, 0.0, tol_k=0.5, usados={i})
    if j is not None:
        s += TETO_DUPLO_DB
        pistas.append(f"eco duplo teto-mesa-teto em {_num(ecos[j]['r'])} m (2 × {_num(e['r'])})")
    elif 2 * e["r"] <= r_lim and e["nivel"] >= forte:
        s -= TETO_SEM_DUPLO_DB  # eco forte cujo duplo deveria aparecer e não aparece: parede, não teto
    cima = e.get("cima_db")
    if cima is not None:
        s += 0.4 * max(-5.0, min(10.0, cima))
        if cima >= 2.0:
            pistas.append(f"{cima:.0f} dB mais forte no alto-falante de cima (virado para o teto)")
    if e.get("confiavel"):
        s += 1.0
        if abs(e["kappa"]) <= TETO_KAPPA_PRECISO:
            s += TETO_PRECISO_DB
            pistas.append(f"direção exatamente para cima (kappa {_num(e['kappa'])})")
    return s, j, pistas


def achar_teto(ecos, r_min=1.2, r_max=4.5, r_lim=8.4):
    """O teto: eco sem kappa (em cima, à mesma distância dos dois alto-falantes), com o eco duplo teto-mesa-teto em
    2r e mais forte no alto-falante de cima (o fone, virado para o teto). Devolve {r, confianca, pistas, i, i_duplo,
    margem_db} ou None."""
    if not ecos:
        return None
    niveis = sorted(e["nivel"] for e in ecos)
    forte = niveis[len(niveis) // 2] + 3.0
    cands = []
    for i, e in enumerate(ecos):
        k = e.get("kappa")
        # a direção só barra quando é confiável (regressão S14: o eco do teto com kappa ruidoso ficava de fora)
        if k is None or (abs(k) > 0.35 and e.get("confiavel")) or not (r_min <= e["r"] <= r_max):
            continue
        s, j, pistas = _escore_teto(ecos, i, forte, r_lim)
        cands.append((s, i, j, pistas, e.get("cima_db")))
    if not cands:
        return None
    cands.sort(key=lambda c: -c[0])
    s, i, j, pistas, cima = cands[0]
    margem = s - cands[1][0] if len(cands) > 1 else 10.0
    preciso = bool(ecos[i].get("confiavel")) and abs(ecos[i]["kappa"]) <= TETO_KAPPA_PRECISO
    sinais = (j is not None) + (cima is not None and cima >= 2.0) + (margem >= 3.0) + preciso
    # alta pede uma pista forte (direção exata para cima, ou o fone bem mais alto: 14 dB na sala real de 10/12) e mais
    # uma. Nas 100 salas de teste com áudio simulado (testes/sala_cenas.py, sementes 8000–8099), o teto saiu certo em
    # 50 de 53 "alta", 22 de 25 "média" e 10 de 22 "baixa" (S15)
    if (preciso or (cima is not None and cima >= 6.0)) and sinais >= 2:
        confianca = "alta"
    elif sinais >= 2 or preciso:
        confianca = "media"
    else:
        confianca = "baixa"
    return {"r": ecos[i]["r"], "confianca": confianca, "pistas": pistas, "i": i, "i_duplo": j,
            "margem_db": round(margem, 1)}


# --------------------------------------------------------------------------- paredes
def hipoteses(ecos, h, excluir=()):
    """Paredes possíveis a partir do eco direto (r, kappa) e da quina teto-parede (R² = d² + h²: passa acima das
    cabeças e dos móveis, então costuma valer mais que o eco direto numa sala cheia)."""
    hs = []
    for i, e in enumerate(ecos):
        if i in excluir or e.get("kappa") is None:
            continue
        conf = bool(e.get("confiavel"))
        if e["r"] >= R_MIN_PAREDE:
            hs.append({"d": e["r"], "kappa": e["kappa"], "direto": i, "confiavel": conf})
        if h and e["r"] > h + 0.25:
            d = math.sqrt(e["r"] ** 2 - h ** 2)
            kw = e["kappa"] * e["r"] / d
            # kappa sem confiança não barra a quina (regressão S14): a vaga dá a direção da parede
            if d >= R_MIN_PAREDE and (abs(kw) <= 1.15 or not conf):
                hs.append({"d": round(d, 3), "kappa": max(-1.0, min(1.0, kw)), "quina": i, "confiavel": conf})
    # a mesma parede vista pelos dois caminhos vira uma hipótese só
    juntas = []
    for hp in sorted(hs, key=lambda x: x["d"]):
        par = next((j for j in juntas if abs(j["d"] - hp["d"]) <= TOL_R and abs(j["kappa"] - hp["kappa"]) <= TOL_K
                    and ("direto" in hp) != ("direto" in j) and ("quina" in hp) != ("quina" in j)), None)
        if par:
            par.update({k: v for k, v in hp.items() if k in ("direto", "quina")})
            par["confiavel"] = bool(par.get("confiavel") or hp.get("confiavel"))
            if "direto" in hp:
                par["d"], par["kappa"] = hp["d"], hp["kappa"]
        else:
            juntas.append(dict(hp))
    return juntas


def _forca(hp, ecos, piso):
    s = 0.0
    for chave in ("direto", "quina"):
        if chave in hp:
            e = ecos[hp[chave]]
            s += _peso(e, piso) * (1.3 if e.get("confiavel") else 0.7)
    return s + (0.5 if "direto" in hp and "quina" in hp else 0.0)


def prever(sala):
    """Ecos que uma sala-caixa produz, com peso: paredes, teto, quinas (2 e 3 faces), eco duplo e vai-e-volta."""
    h, P = sala["h"], sala["paredes"]
    prev = [("teto", h, 0.0, 1.0), ("duplo", 2 * h, 0.0, 0.5)]
    for n, p in P.items():
        if p:
            d, k = p
            R = math.hypot(d, h)
            prev += [("parede " + n, d, k, 1.0), ("quina teto " + n, R, k * d / R, 0.8)]
    for a, b in (("A", "C"), ("A", "D"), ("B", "C"), ("B", "D")):
        if P.get(a) and P.get(b):
            (da, ka), (db, kb) = P[a], P[b]
            R2, R3 = math.hypot(da, db), math.sqrt(da * da + db * db + h * h)
            prev += [("quina " + a + b, R2, (da * ka + db * kb) / R2, 0.6),
                     ("quina teto " + a + b, R3, (da * ka + db * kb) / R3, 0.5)]
    for a, b in (("A", "B"), ("C", "D")):
        if P.get(a) and P.get(b):
            prev.append(("vai-e-volta " + a + b, P[a][0] + P[b][0], None, 0.4))
    return prev


def casar(sala, ecos, piso=None, ancoras=()):
    """Casa cada eco previsto com no máximo um eco medido (e cada medido com um previsto).
    Devolve (pontos, pares [(nome, índice, direção confere)], apoio). `apoio` soma só o que não foi usado para
    prender as paredes (`ancoras`): é o que separa uma sala de verdade de ecos ao acaso (teste nulo)."""
    piso = _piso(ecos) if piso is None else piso
    usados, pares, pontos, apoio = set(), [], 0.0, 0.0
    for nome, r, k, w in sorted(prever(sala), key=lambda p: -p[3]):
        tol = TOL_R if nome in ("teto", "duplo") or nome.startswith("parede") else 1.2 * TOL_R
        i = _perto(ecos, r, tol, k, usados=usados)
        if i is None:
            continue
        e = ecos[i]
        bom_k = bool(k is not None and e.get("kappa") is not None and e.get("confiavel") and abs(e["kappa"] - k) <= TOL_K)
        if bom_k:
            fator = 1.3
        elif not e.get("confiavel"):
            # só a distância bate, e vale o mesmo como parede ou como quina (regressão S16: valia 0,5 como parede e
            # 0,8 como quina teto-parede, e a parede saía em √(r² − h²), perto demais)
            fator = 0.65
        else:
            fator = 0.8  # previsão sem direção (vai-e-volta) num eco de direção confiável
        usados.add(i)
        pares.append((nome, i, bom_k))
        v = w * _peso(e, piso) * fator
        pontos += v
        if nome != "teto" and i not in ancoras:
            apoio += v
    return pontos, pares, apoio


def _vagas(ka):
    s = math.sqrt(max(0.0, 1 - ka * ka))
    return {"A": ka, "B": -ka, "C": s, "D": -s}


def _ordem_hipotese(hp):
    """Mais forte primeiro; na mesma força, o eco direto antes da quina teto-parede (regressão S12: o mesmo eco
    dava as duas hipóteses com força igual, a quina, mais perto, vinha antes e a parede verdadeira ficava fora das
    opções da vaga)."""
    return (-hp["forca"], 0 if "direto" in hp else 1, hp["d"])


TOL_VAGA, TOL_VAGA_INCERTA = 0.3, 0.7  # kappa da hipótese x kappa da vaga: direção confiável / sem confiança


def _opcoes(hs, anc, vagas, n_por_vaga):
    """As hipóteses de cada vaga (B, C, D) compatíveis com a âncora, as mais fortes primeiro, mais "nenhuma". Um eco
    sem direção confiável tem kappa ruidoso: cabe numa faixa mais larga (regressão S14)."""
    opcoes = {}
    for n in ("B", "C", "D"):
        c = [hp for hp in hs if hp is not anc and abs(hp["kappa"] - vagas[n]) <=
             (TOL_VAGA if hp.get("confiavel", True) else TOL_VAGA_INCERTA)]
        opcoes[n] = [None] + sorted(c, key=_ordem_hipotese)[:n_por_vaga]
    return opcoes


N_ANCORAS, N_INICIAL, N_MAX, RODADAS = 8, 3, 10, 3


def ajustar(ecos, teto, n_ancoras=N_ANCORAS, n_por_vaga=N_INICIAL):
    """A melhor sala-caixa: 4 paredes perpendiculares (kappas cos φ, -cos φ, sen φ, -sen φ) presas nos ecos.
    A busca é a de `_caixas` (todas as combinações das 3 hipóteses mais fortes de cada vaga e depois subida
    coordenada, vaga por vaga, entre as 10 mais fortes); a escolhida é a de mais pontos."""
    if not teto:
        return None
    vazio = {"h": teto["r"], "paredes": {n: None for n in ORDEM}, "pontos": 0.0, "apoio": 0.0, "pares": []}
    melhor = None
    for s in _caixas(ecos, teto, n_ancoras, n_por_vaga):
        if melhor is None or s["_bruto"] > melhor["pontos"]:
            melhor = s
    if melhor is None:
        return vazio
    return {k: v for k, v in melhor.items() if k != "_bruto"}


def teste_nulo(ecos, teto, n=24, semente=7):
    """Quantas vezes ecos embaralhados (mesmas direções, distâncias trocadas) ajustam uma sala tão bem quanto os
    medidos. p pequeno = a sala achada não é sorte. Em 10/12 a sala inteira não passou (p≈0,4): só teto e S1."""
    if not teto or len(ecos) < 6:
        return None
    real = ajustar(ecos, teto)
    if not real:
        return None
    fixos = {teto["i"]} | ({teto["i_duplo"]} if teto.get("i_duplo") is not None else set())
    livres = [i for i in range(len(ecos)) if i not in fixos]
    rng = random.Random(semente)
    acima = 0
    for _ in range(n):
        rs = [ecos[i]["r"] for i in livres]
        rng.shuffle(rs)
        falsos = [dict(e) for e in ecos]
        for i, r in zip(livres, rs):
            falsos[i]["r"] = r
        alt = ajustar(falsos, teto)
        if alt and alt["apoio"] >= real["apoio"]:
            acima += 1
    return round((acima + 1) / (n + 1), 3)


# --------------------------------------------------------------------------- candidatos e veredito
# Não há catálogo de plantas: os "candidatos" são as melhores salas-caixa distintas montadas a partir dos próprios ecos.
# explica, cobertura e concordancia são frações (0–1) e `pontos` é um escore: nenhum deles é probabilidade.
# Os limiares do veredito foram calibrados em exemplos SEPARADOS dos de teste (testes/sala_cenas.py, `calibrar`):
# cenas sem áudio (sementes 1000–1119: 60 caixas; 15 em L, 15 divisória, 15 móvel, 15 lixo) e 100 salas-caixa com
# áudio simulado (sementes 2000–2099). Valem para os simuladores; com medições reais (trena) têm de ser refeitos.
# No teste (sementes 7000–7119 e 8000–8099, rodado uma vez): ecos de lixo aceitos 2/15; salas-caixa recusadas 18/160.
# Uma posição só NÃO separa a caixa de uma sala em L, com divisória ou com um móvel grande: 39 de 45 passaram. A forma
# se separa com mais posições (poses.py).
LIMIAR_CONCORDANCIA = 0.77  # concordância mínima: abaixo disso os ecos não formam sala (ruído, ou outra forma)
MARGEM_AMBIGUA = 0.07       # 1ª − 2ª candidata abaixo disso: ambíguo (calibrado só nas salas-caixa aceitas)
PESO_FORTE = 0.5           # previsões com peso >= isto (paredes, teto, quinas, duplo) entram na `cobertura`
RES_DETECTOR_M = 0.10      # o eco.py soma os 4 pares alto-falante→microfone: cada eco se espalha até ±8 cm conforme a
                           # direção, e retornos mais perto que ~10 cm saem como um eco só (medido na sala simulada)


def _contam(ecos):
    """Índices dos ecos que entram no `explica`: direção confiável e, quando fundidos, repetíveis."""
    return [i for i, e in enumerate(ecos)
            if e.get("confiavel") and e.get("kappa") is not None and e.get("repetivel") is not False]


def _imagens_1d(a, b):
    """Imagens ao longo de um eixo com paredes a +a e −b (None = sem parede): [(deslocamento, nº de reflexões)]."""
    out = []
    if a:
        out.append((2 * a, 1))
    if b:
        out.append((-2 * b, 1))
    if a and b:
        out += [(-2 * (a + b), 2), (2 * (a + b), 2), (4 * a + 2 * b, 3), (-(2 * a + 4 * b), 3)]
    return out


def _prever_ordem3(sala):
    """Ecos de 3ª ordem da sala-caixa que `prever` não lista (três paredes, vai-e-volta com o teto, parede com o
    duplo), com peso 0,3. kappa vem das duas direções da caixa: u ao longo de A (kappa_A), v ao longo de C."""
    h, P = sala["h"], sala["paredes"]
    ka = P["A"][1] if P.get("A") else (-P["B"][1] if P.get("B") else 0.0)
    kc = P["C"][1] if P.get("C") else (-P["D"][1] if P.get("D") else 0.0)
    eixo_u = [(0.0, 0)] + _imagens_1d((P.get("A") or (None,))[0], (P.get("B") or (None,))[0])
    eixo_v = [(0.0, 0)] + _imagens_1d((P.get("C") or (None,))[0], (P.get("D") or (None,))[0])
    out = []
    for du, ou in eixo_u:
        for dv, ov in eixo_v:
            for z, oz in ((0.0, 0), (2 * h, 1), (4 * h, 2)):
                if ou + ov + oz != 3 or ou == ov == oz == 1:
                    continue
                L = math.sqrt(du * du + dv * dv + z * z)
                out.append(("ordem 3", L / 2, (du * ka + dv * kc) / L, 0.3))
    return out


def _explicados(sala, ecos):
    """Índices dos ecos que a sala explica: os pares de `casar` e, nos ecos que sobraram, os de 3ª ordem."""
    usados = {i for _, i, _ in sala["pares"]}
    for _, r, k, _ in sorted(_prever_ordem3(sala), key=lambda p: p[1]):
        i = _perto(ecos, r, 1.2 * TOL_R, k, usados=usados)
        if i is not None:
            usados.add(i)
    return usados


def _caixas(ecos, teto, n_ancoras=N_ANCORAS, n_por_vaga=N_INICIAL, n_max=N_MAX, rodadas=RODADAS):
    """Todas as salas-caixa avaliadas, na ordem em que foram avaliadas, com o escore bruto.

    Para cada âncora (as n_ancoras hipóteses mais fortes): todas as combinações das n_por_vaga hipóteses mais fortes
    de B, C e D (ou nenhuma) e, a partir da melhor, subida coordenada: troca uma vaga por vez por qualquer uma das
    n_max mais fortes enquanto o escore sobe (até `rodadas` voltas). O corte fixo em 3 deixava a sala verdadeira de
    fora em metade das salas-caixa sintéticas (regressão S12)."""
    h = teto["r"]
    excluir = {teto[c] for c in ("i", "i_duplo") if teto.get(c) is not None}
    hs = hipoteses(ecos, h, excluir)
    if not hs:
        return []
    piso = _piso(ecos)
    for hp in hs:
        hp["forca"] = _forca(hp, ecos, piso)
        hp["ancora"] = hp.get("direto", hp.get("quina"))
    out = []
    for anc in sorted(hs, key=_ordem_hipotese)[:n_ancoras]:
        vagas = _vagas(anc["kappa"])
        todas = _opcoes(hs, anc, vagas, max(n_max, n_por_vaga))
        vistas = {}

        def avaliar(b, c, d):
            chave = tuple(None if x is None else id(x) for x in (b, c, d))
            if chave in vistas:
                return vistas[chave]
            esc = [x for x in (anc, b, c, d) if x is not None]
            if len({x["ancora"] for x in esc}) < len(esc):
                vistas[chave] = None  # um eco não pode ser duas paredes (regressão S10)
                return None
            sala = {"h": h, "paredes": {"A": (anc["d"], vagas["A"])}}
            for n, x in (("B", b), ("C", c), ("D", d)):
                sala["paredes"][n] = (x["d"], vagas[n]) if x else None
            pontos, pares, apoio = casar(sala, ecos, piso, {x["ancora"] for x in esc})
            tipos = {n: ("direto" if "direto" in x else "quina") for n, x in zip(ORDEM, (anc, b, c, d)) if x is not None}
            cx = {**sala, "pontos": round(pontos, 3), "apoio": round(apoio, 3), "pares": pares, "ancora": tipos,
                  "_bruto": pontos}
            vistas[chave] = cx
            out.append(cx)
            return cx

        melhor, escolha = None, None
        ini = {n: todas[n][:n_por_vaga + 1] for n in ("B", "C", "D")}
        for b in ini["B"]:
            for c in ini["C"]:
                for d in ini["D"]:
                    cx = avaliar(b, c, d)
                    if cx and (melhor is None or cx["_bruto"] > melhor["_bruto"]):
                        melhor, escolha = cx, [b, c, d]
        for _ in range(rodadas if melhor else 0):
            subiu = False
            for k, n in enumerate(("B", "C", "D")):
                for x in todas[n]:
                    tentativa = list(escolha)
                    tentativa[k] = x
                    cx = avaliar(*tentativa)
                    if cx and cx["_bruto"] > melhor["_bruto"] + 1e-9:
                        melhor, escolha, subiu = cx, tentativa, True
            if not subiu:
                break
    return out


def _mesma_caixa(a, b, tol_d=2 * TOL_R, tol_k=TOL_K):
    """a e b são a mesma interpretação: todas as paredes de uma estão na outra (uma pode ter paredes a menos)."""
    pa = [p for p in a["paredes"].values() if p]
    pb = [p for p in b["paredes"].values() if p]

    def contida(x, y):
        livres = list(y)
        for d, k in x:
            j = next((j for j, (d2, k2) in enumerate(livres) if abs(d - d2) <= tol_d and abs(k - k2) <= tol_k), None)
            if j is None:
                return False
            livres.pop(j)
        return True
    return contida(pa, pb) or contida(pb, pa)


def _quanto_explica(sala, ecos, piso):
    """explica, cobertura e concordância de uma sala-caixa, mais os ecos que ela não explica (índices)."""
    perto = min([p[0] for p in sala["paredes"].values() if p] or [math.inf])
    conta = [i for i in _contam(ecos) if ecos[i]["r"] >= perto - 0.05]  # mais perto que as paredes: objeto
    usados = _explicados(sala, ecos)
    total = sum(_peso(ecos[i], piso) for i in conta)
    explica = sum(_peso(ecos[i], piso) for i in conta if i in usados) / total if total else 0.0
    fortes = [p for p in prever(sala) if p[3] >= PESO_FORTE and 0.45 <= p[1] <= 8.5]
    vistos = {nome for nome, _, _ in sala["pares"]}
    # previsões mais perto que a resolução do detector viram um retorno só (regressão S13): o grupo conta como
    # visto se qualquer uma delas casou, com o peso da mais forte
    grupos = []
    for p in sorted(fortes, key=lambda p: p[1]):
        if grupos and p[1] - grupos[-1][-1][1] <= RES_DETECTOR_M:
            grupos[-1].append(p)
        else:
            grupos.append([p])
    peso_f = sum(max(p[3] for p in g) for g in grupos)
    cobertura = sum(max(p[3] for p in g) for g in grupos if any(p[0] in vistos for p in g)) / peso_f if peso_f else 0.0
    conc = 2 * explica * cobertura / (explica + cobertura) if explica + cobertura else 0.0
    nao = sorted((i for i in conta if i not in usados), key=lambda i: -_peso(ecos[i], piso))
    return explica, cobertura, conc, nao, len(_contam(ecos)) - len(conta)


def candidatos(ecos, teto, k=3):
    """As k melhores salas-caixa distintas, pela ordem de `pontos`. A 1ª é a mesma de `ajustar`.

    Cada uma traz o que `ajustar` dá (h, paredes, pontos, apoio, pares, ancora) e mais:
    - explica: fração (0–1) do peso dos ecos confiáveis (direção confiável e, se fundidos, repetíveis) que ela casa
      dentro da tolerância (TOL_R, TOL_K), contando também os ecos de 3ª ordem. Ecos mais perto que a parede mais
      próxima não entram: são objetos (`objetos`), e a semelhança da sala é um resultado separado da presença deles;
    - cobertura: fração do peso das previsões fortes (paredes, teto, quinas, duplo, dentro de 0,45–8,5 m) que
      aparecem nos ecos. Uma caixa presa em lixo ou num móvel baixo prevê quinas que não existem;
    - concordancia: média harmônica de explica e cobertura (a sala explica o que se ouviu e se ouve o que ela prevê);
    - nao_explicados: os ecos confiáveis que ela não explica, do mais forte para o mais fraco;
    - ecos_de_objeto: quantos ecos confiáveis ficaram de fora por estarem mais perto que as paredes.
    Duas caixas são a mesma candidata se as paredes de uma estão todas na outra. Uma medição só não separa o espelho
    esquerda/direita: caixas espelhadas são a mesma candidata aqui (poses.py separa com várias posições)."""
    if not teto or not ecos:
        return []
    caixas = _caixas(ecos, teto)
    if not caixas:
        return []
    melhor = None  # a mesma regra de `ajustar`: o primeiro que supera o melhor já arredondado
    for i, s in enumerate(caixas):
        if melhor is None or s["_bruto"] > caixas[melhor]["pontos"]:
            melhor = i
    ordem = [caixas[melhor]] + sorted((s for i, s in enumerate(caixas) if i != melhor), key=lambda s: -s["_bruto"])
    escolhidas = []
    for s in ordem:
        if not any(_mesma_caixa(s, e) for e in escolhidas):
            escolhidas.append(s)
            if len(escolhidas) >= k:
                break
    piso = _piso(ecos)
    out = []
    for s in escolhidas:
        explica, cobertura, conc, nao, objetos_ = _quanto_explica(s, ecos, piso)
        c = {x: v for x, v in s.items() if x != "_bruto"}
        c.update(explica=round(explica, 3), cobertura=round(cobertura, 3), concordancia=round(conc, 3),
                 nao_explicados=[{"i": i, **{x: ecos[i][x] for x in ("r", "kappa", "nivel", "apoio") if x in ecos[i]}}
                                 for i in nao], ecos_de_objeto=objetos_)
        out.append(c)
    return out


def veredito(cands, limiar=None, margem_min=None):
    """"explica", "ambíguo" ou "nenhum modelo explica bem", com a margem entre a 1ª e a 2ª candidata.

    - nenhum modelo explica bem: não há candidata, ou a concordância da 1ª fica abaixo de `limiar`;
    - ambíguo: a 2ª concorda quase tanto quanto a 1ª (margem < `margem_min`);
    - explica: o resto.
    `margem` = concordância da 1ª − concordância da 2ª (sem 2ª, é a própria concordância da 1ª). Os padrões são os
    limiares calibrados (LIMIAR_CONCORDANCIA, MARGEM_AMBIGUA). Nada aqui é probabilidade."""
    limiar = LIMIAR_CONCORDANCIA if limiar is None else limiar
    margem_min = MARGEM_AMBIGUA if margem_min is None else margem_min
    if not cands:
        return {"veredito": "nenhum modelo explica bem", "concordancia": 0.0, "margem": None, "limiar": limiar,
                "margem_min": margem_min, "leitura": "sem teto ou sem paredes: não há sala-caixa para comparar"}

    def conc(c):
        return c.get("concordancia", c.get("explica", 0.0))
    c1 = conc(cands[0])
    c2 = conc(cands[1]) if len(cands) > 1 else 0.0
    margem = round(c1 - c2, 3)
    e1, cob = cands[0].get("explica"), cands[0].get("cobertura")
    detalhe = f"explica {e1:.0%} do que se ouviu e se ouve {cob:.0%} do que ela prevê" if e1 is not None and \
        cob is not None else f"concordância {c1:.0%}"
    if c1 < limiar:
        v = "nenhum modelo explica bem"
        leitura = (f"a melhor sala-caixa {detalhe} (concordância {c1:.0%}, limiar {limiar:.0%}): os ecos não formam "
                   "uma sala-caixa (ruído, teto errado, ou a sala tem outra forma)")
    elif len(cands) > 1 and margem < margem_min:
        v = "ambíguo"
        # a 2ª pode concordar MAIS que a 1ª (a ordem é a do ajuste, pelos pontos): dizer "quase o mesmo (95% e 100%)"
        # confundia (S19)
        leitura = ((f"outra sala-caixa concorda até mais que a escolhida ({c2:.0%} contra {c1:.0%})" if c2 > c1 else
                    f"duas salas-caixa concordam quase o mesmo ({c1:.0%} e {c2:.0%})")
                   + ": meça de outra posição para separar")
    else:
        v = "explica"
        leitura = f"a melhor sala-caixa {detalhe}; concordância {c1:.0%}, {margem:.0%} acima da 2ª"
    return {"veredito": v, "concordancia": c1, "segunda": c2 if len(cands) > 1 else None, "margem": margem,
            "explica": e1, "cobertura": cob, "limiar": limiar, "margem_min": margem_min, "leitura": leitura,
            "limite": "uma posição só não separa uma sala-caixa de uma sala em L, com divisória ou com móvel grande "
                      "(na simulação, 39 de 45 dessas passaram como caixa); mais posições separam"}


def _onde(k):
    if k >= 0.5:
        return "à frente (lado de cima do celular)"
    if k <= -0.5:
        return "atrás (lado do conector)"
    return "de lado (esquerda ou direita: uma medição só não separa)"


def paredes(sala, ecos):
    """Cada parede com distância, direção, confiança e as pistas que a sustentam."""
    if not sala:
        return []
    out = []
    for n in ORDEM:
        p = sala["paredes"].get(n)
        if not p:
            out.append({"vaga": n, "distancia_m": None, "confianca": "nao_vista"})
            continue
        d, k = p
        pistas, bons, outros = [], 0, []
        for nome, i, bom in sala["pares"]:
            alvo = nome.split(" ")[-1]
            if nome in ("parede " + n, "quina teto " + n):
                e = ecos[i]
                rot = "eco direto" if nome.startswith("parede") else "quina teto-parede"
                kk = _num(e["kappa"]) if e.get("kappa") is not None else "?"
                pistas.append(f"{rot} em {_num(e['r'])} m (kappa {kk}{'' if bom else ', direção incerta'})")
                bons += bom
            elif len(alvo) == 2 and n in alvo:
                outros.append(nome + ("" if bom else " (só a distância)"))
                bons += bom
        direto = sala.get("ancora", {}).get(n) == "direto"
        if outros:
            pistas.append("também: " + ", ".join(sorted(outros)))
        if direto and bons >= 2:
            conf = "alta"
        elif bons >= 2 or (direto and bons >= 1):
            conf = "media"
        else:
            conf = "baixa"
        if not pistas:
            pistas.append("só pelo encaixe da sala (nenhum eco próprio)")
        out.append({"vaga": n, "distancia_m": round(d, 2), "kappa": round(k, 2), "onde": _onde(k),
                    "confianca": conf, "pistas": pistas})
    return out


MARGEM = {"alta": 0.03, "media": 0.10, "baixa": 0.30}


def medidas(sala, lista, altura_mesa=0.75, rt60=None):
    """Largura, comprimento, área e volume como [mínimo, estimativa, máximo]."""
    if not sala:
        return {}
    por = {p["vaga"]: p for p in lista}
    h = sala["h"]
    pe = h + altura_mesa

    def eixo(a, b):
        pa, pb = por.get(a), por.get(b)
        if not (pa and pa["distancia_m"]) or not (pb and pb["distancia_m"]):
            vista = pa if pa and pa["distancia_m"] else pb if pb and pb["distancia_m"] else None
            if not vista:
                return None
            return {"minimo": round(vista["distancia_m"] + R_MIN_PAREDE, 2), "estimativa": None, "maximo": None,
                    "nota": "só um dos lados foi visto"}
        est = pa["distancia_m"] + pb["distancia_m"]
        m = MARGEM[pa["confianca"]] + MARGEM[pb["confianca"]]
        return {"minimo": round(est - m, 2), "estimativa": round(est, 2), "maximo": round(est + m, 2)}

    ab, cd = eixo("A", "B"), eixo("C", "D")
    out = {"pe_direito_m": round(pe, 2), "teto_acima_do_celular_m": round(h, 3),
           "eixo_AB_m": ab, "eixo_CD_m": cd, "nota_altura": f"pé-direito = teto acima do celular + mesa de {_num(altura_mesa)} m"}
    if ab and cd and ab.get("estimativa") and cd.get("estimativa"):
        out["area_m2"] = {k: round(ab[k] * cd[k], 1) for k in ("minimo", "estimativa", "maximo")}
        out["volume_m3"] = {k: round(ab[k] * cd[k] * pe, 0) for k in ("minimo", "estimativa", "maximo")}
    elif rt60:
        # Sabine com absorção típica de sala de aula (α≈0,12): V ≈ RT60·S·α/0,161, com S ≈ 6·V^(2/3)
        v = (rt60 * 6 * 0.12 / 0.161) ** 3
        out["volume_m3_pela_reverberacao"] = {"minimo": round(v * 0.4), "estimativa": round(v), "maximo": round(v * 2.5)}
    return out


# --------------------------------------------------------------------------- pessoas e objetos
def pessoas(mov, bluetooth=None, db_claro=6.0, db_fraco=4.0):
    """Quem se mexe: picos do trem de chirps (respiração, gestos) e, à parte, quantos celulares e relógios o
    Bluetooth ouve por perto (só contagem por tipo: nada de nome nem endereço)."""
    out = {"movimento": []}
    for p in (mov or {}).get("picos") or []:
        if p["db"] < db_fraco or p["r"] < 0.25:
            continue
        nivel = "claro" if p["db"] >= db_claro else "fraco"
        item = {"distancia_m": p["r"], "kappa": p.get("kappa"), "movimento": nivel}
        if p.get("kappa") is not None:
            item["onde"] = _onde(p["kappa"])
        if p.get("ritmo_hz") and 0.15 <= p["ritmo_hz"] <= 0.6 and nivel == "claro":
            item["ritmo"] = f"{p['ritmo_hz'] * 60:.0f}/min (pode ser respiração)"
        out["movimento"].append(item)
    if bluetooth:
        out["bluetooth"] = bluetooth
    return out


def objetos(ecos, sala, teto, limite=8):
    """Ecos fortes que a sala não explica, mais perto que as paredes: móveis, gente parada, luminárias."""
    if not ecos:
        return []
    usados = {i for _, i, _ in (sala or {}).get("pares", [])}
    if teto:
        usados.add(teto["i"])
    perto = min([p[0] for p in ((sala or {}).get("paredes") or {}).values() if p] or [8.0])
    piso = _piso(ecos)
    out = []
    for i, e in enumerate(ecos):
        if i in usados or e["r"] >= perto - 0.05 or not e.get("confiavel"):
            continue
        acima_teto = teto and abs(e.get("kappa") or 0) < 0.3 and e["r"] > 0.8 * teto["r"]
        out.append({"distancia_m": e["r"], "kappa": e["kappa"], "onde": "no teto ou perto dele" if acima_teto else _onde(e["kappa"]),
                    "forca": round(_peso(e, piso), 2)})
    out.sort(key=lambda o: -o["forca"])
    return out[:limite]


# --------------------------------------------------------------------------- duas medições (celular girado)
def direcao(ka, kb, giro_graus):
    """Duas medições no mesmo lugar, a 2ª girada `giro_graus` (anti-horário, visto de cima): kappa_A = cos(el)cos(α),
    kappa_B = cos(el)cos(α-Δ). Devolve (α em graus, cos(el)) no referencial da 1ª, ou None se não fechar."""
    d = math.radians(giro_graus)
    if abs(math.sin(d)) < 0.5:
        return None
    X = ka
    Y = (kb - ka * math.cos(d)) / math.sin(d)
    ce = math.hypot(X, Y)
    if ce > 1.3:
        return None
    return math.degrees(math.atan2(Y, X)), min(1.0, ce)


def combinar(A, B, giro_graus, h=None):
    """Junta duas medições (mesmo lugar, celular girado) em paredes com direção completa, sem o espelho
    esquerda/direita. A e B: listas de ecos. Ângulos no referencial da 1ª (0° = topo do celular, anti-horário)."""
    pares, usados = [], set()
    for ea in sorted(A, key=lambda e: -e["nivel"]):
        if ea.get("kappa") is None or ea["r"] < 0.45:
            continue
        melhor = None
        for j, eb in enumerate(B):
            if j in usados or eb.get("kappa") is None or abs(eb["r"] - ea["r"]) > 0.03:
                continue
            if melhor is None or abs(eb["r"] - ea["r"]) < abs(B[melhor]["r"] - ea["r"]):
                melhor = j
        if melhor is None:
            continue
        eb = B[melhor]
        dr = direcao(ea["kappa"], eb["kappa"], giro_graus)
        if not dr:
            continue
        usados.add(melhor)
        alfa, ce = dr
        w = (1.0 if ea.get("confiavel") else 0.5) * (1.0 if eb.get("confiavel") else 0.5) * \
            max(0.2, min(1.0, (min(ea["nivel"], eb["nivel"]) + 45) / 25))
        pares.append({"r": round((ea["r"] + eb["r"]) / 2, 3), "alfa": round(alfa, 1), "cos_el": round(ce, 2),
                      "x": round(-ea["r"] * ce * math.sin(math.radians(alfa)), 2),
                      "y": round(ea["r"] * ce * math.cos(math.radians(alfa)), 2), "peso": round(w, 2)})
    teto = None
    altos = [p for p in pares if p["cos_el"] < 0.5 and 1.2 <= p["r"] <= 4.5]
    if h is None and altos:
        teto = min(altos, key=lambda p: (p["r"], -p["peso"]))["r"]
    else:
        teto = h
    horiz = [p for p in pares if p["cos_el"] >= 0.8 and p["r"] >= R_MIN_PAREDE]
    out = {"giro_graus": giro_graus, "ecos_casados": len(pares), "teto_m": teto, "pontos": pares[:40]}
    if len(horiz) < 2:
        out["paredes"] = []
        out["nota"] = "poucos ecos horizontais nas duas medições para achar as paredes"
        return out
    sx = sum(p["peso"] * math.sin(math.radians(4 * p["alfa"])) for p in horiz)
    cx = sum(p["peso"] * math.cos(math.radians(4 * p["alfa"])) for p in horiz)
    th0 = math.degrees(math.atan2(sx, cx)) / 4
    out["giro_da_sala_graus"] = round(th0, 1)
    lista = []
    for k in range(4):
        ang = th0 + 90 * k
        setor = [p for p in horiz if abs(((p["alfa"] - ang + 180) % 360) - 180) <= 20]
        if not setor:
            lista.append({"angulo_graus": round(((ang + 180) % 360) - 180, 1), "distancia_m": None,
                          "confianca": "nao_vista"})
            continue
        forte = max(p["peso"] for p in setor)
        perto = min((p for p in setor if p["peso"] >= 0.5 * forte), key=lambda p: p["r"])
        apoio = 0
        if teto:
            R = math.hypot(perto["r"], teto)
            apoio = sum(1 for p in pares if abs(p["r"] - R) <= 0.05 and
                        abs(((p["alfa"] - ang + 180) % 360) - 180) <= 25 and p["cos_el"] < 0.95)
        conf = "alta" if perto["peso"] >= 0.5 and (apoio or len(setor) >= 2) else ("media" if perto["peso"] >= 0.25 else "baixa")
        lista.append({"angulo_graus": round(((ang + 180) % 360) - 180, 1), "distancia_m": perto["r"],
                      "confianca": conf, "quina_teto_confirma": bool(apoio)})
    out["paredes"] = lista
    d = [p["distancia_m"] for p in lista]
    if d[0] and d[2]:
        out["eixo_0_180_m"] = round(d[0] + d[2], 2)
    if d[1] and d[3]:
        out["eixo_90_270_m"] = round(d[1] + d[3], 2)
    return out
