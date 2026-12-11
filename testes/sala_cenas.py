"""Cenas sintéticas do sonar da sala no nível de ECOS (sem áudio), para os testes de várias poses e a calibração.

O celular fica deitado numa superfície horizontal (a mesa) e só "vê" da mesa para cima. As paredes são segmentos
verticais no plano (qualquer polígono, divisórias e móveis); o teto fica em z = H. Para cada pose, os retornos vêm de:
- fontes-imagem até a 3ª ordem (paredes, teto e teto-mesa-teto), com visibilidade: o caminho tem de bater DENTRO de
  cada segmento e não pode cruzar outro; segmentos baixos (divisória, móvel) só refletem e só tapam abaixo do topo;
- difração fraca nas quinas convexas (a quina de dentro de uma sala em L, a ponta de uma divisória, o canto de um
  móvel), como um ponto;
- refletores pontuais (objetos).
Depois: retornos a menos de 1,2 cm viram um eco só, direção pouco confiável quando há outro a menos de 8 cm, nível
abaixo do piso some, ruído em r e kappa, ecos perdidos e ecos de lixo. A "fusão" de 5 disparos aqui é mínima e só
serve aos testes (a de verdade é `disparos.fundir`, do especialista de sinais).

Este gerador é independente do preditor de `poses.py` (que só conhece a caixa): os testes não ficam circulares.

Referencial: o da 1ª pose (origem no celular, +y = topo dele, z para cima, giro anti-horário visto de cima). Uma parede
se descreve pela normal do celular para ela, n(α) = (−sen α, cos α), e pela distância D da origem ao plano.

Rodar a calibração: python3 testes/sala_cenas.py
"""
from __future__ import annotations

import importlib.util
import math
import random
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TETO = 2.06           # m: teto acima da mesa (z = 0 é o tampo da mesa da 1ª pose)
BETA_TETO = 0.85
BETA_MESA = 0.9
ALCANCE = (0.45, 8.5)  # m: faixa em que o eco.py procura ecos
JUNTA_M = 0.012        # retornos mais perto que isso viram um eco só
MISTURA_M = 0.08       # mais perto que isso, a direção sai pouco confiável
GANHO = 0.5
TIPOS_FORA = ("em_l", "divisoria", "movel", "lixo")

# Conjuntos da calibração do veredito (geometria.LIMIAR_EXPLICA): sementes disjuntas. Semente par = sala-caixa,
# ímpar = fora do catálogo (em L, divisória, móvel grande e lixo, em rodízio).
SEMENTES_CALIBRACAO = range(1000, 1120)
SEMENTES_TESTE = range(7000, 7120)
# Salas-caixa com ÁUDIO simulado (testes/sala_simulada.py + eco.analisar): ecos que se misturam como no aparelho
# (retornos a menos de ~8 cm viram um), kappa com o viés do afastamento lateral dos alto-falantes. Entram como
# positivas na calibração (as cenas acima, sem áudio, são otimistas demais: só juntam retornos a menos de 1,2 cm).
SEMENTES_AUDIO_CALIBRACAO = range(2000, 2100)
SEMENTES_AUDIO_TESTE = range(8000, 8100)


# --------------------------------------------------------------------------- geometria plana
def _girar(p, graus):
    a = math.radians(graus)
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def topo(giro_graus):
    a = math.radians(giro_graus)
    return (-math.sin(a), math.cos(a))


def _refletir(q, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = ((q[0] - a[0]) * dx + (q[1] - a[1]) * dy) / (dx * dx + dy * dy)
    fx, fy = a[0] + t * dx, a[1] + t * dy
    return (2 * fx - q[0], 2 * fy - q[1])


def _corte(p, q, a, b):
    """(u ao longo de p→q, v ao longo de a→b) do cruzamento das retas, ou None se paralelas."""
    rx, ry = q[0] - p[0], q[1] - p[1]
    sx, sy = b[0] - a[0], b[1] - a[1]
    den = rx * sy - ry * sx
    if abs(den) < 1e-12:
        return None
    wx, wy = a[0] - p[0], a[1] - p[1]
    return (wx * sy - wy * sx) / den, (wx * ry - wy * rx) / den


def _dobra(z, h):
    """Altura física de um ponto do caminho desdobrado (espelhos no teto e na mesa)."""
    if h <= 0:
        return 0.0
    m = z % (2 * h)
    return m if m <= h else 2 * h - m


def seg(a, b, beta=0.8, topo_z=None, nome=""):
    """Segmento de parede vertical de a a b (plano), com refletância e topo (None = até o teto)."""
    return {"a": (float(a[0]), float(a[1])), "b": (float(b[0]), float(b[1])), "beta": beta, "topo": topo_z,
            "nome": nome}


def cena(segmentos, H=TETO, quinas=(), pontos=(), verdade=None, rotulo="caixa"):
    return {"segmentos": list(segmentos), "H": H, "quinas": list(quinas), "pontos": list(pontos),
            "verdade": verdade or {}, "rotulo": rotulo}


def _girar_cena(c, graus, espelhar=False):
    """Gira (e espelha em x, se pedido) a cena inteira em torno da origem (o celular da 1ª pose fica no lugar)."""
    def f(p):
        p = (-p[0], p[1]) if espelhar else p
        return _girar(p, graus)
    out = dict(c)
    out["segmentos"] = [{**s, "a": f(s["a"]), "b": f(s["b"])} for s in c["segmentos"]]
    out["quinas"] = [{**q, "p": f(q["p"])} for q in c["quinas"]]
    out["pontos"] = [{**p, "p": (*f(p["p"][:2]), p["p"][2])} for p in c["pontos"]]
    ver = dict(c["verdade"])
    if "paredes" in ver:
        ver["paredes"] = [{**w, "angulo_graus": ((-w["angulo_graus"] if espelhar else w["angulo_graus"]) + graus
                                                  + 180) % 360 - 180} for w in ver["paredes"]]
    out["verdade"] = ver
    return out


# --------------------------------------------------------------------------- salas
def caixa(esq, dir_, frente, tras, H=TETO, giro_graus=0.0, betas=None):
    """Sala-caixa com o celular da 1ª pose na origem: paredes a `esq` (−x), `dir_` (+x), `frente` (+y) e `tras` (−y),
    girada `giro_graus` (anti-horário) em torno da origem. verdade.paredes: [{lado, angulo_graus, D}]."""
    betas = betas or (0.8, 0.8, 0.8, 0.8)
    vs = [(-esq, -tras), (dir_, -tras), (dir_, frente), (-esq, frente)]
    nomes = ("trás", "direita", "frente", "esquerda")
    segs = [seg(vs[i], vs[(i + 1) % 4], betas[i], nome=n) for i, n in enumerate(nomes)]
    paredes = [{"lado": "frente", "angulo_graus": 0.0, "D": frente},
               {"lado": "esquerda", "angulo_graus": 90.0, "D": esq},
               {"lado": "trás", "angulo_graus": 180.0, "D": tras},
               {"lado": "direita", "angulo_graus": -90.0, "D": dir_}]
    c = cena(segs, H, verdade={"paredes": paredes, "H": H}, rotulo="caixa")
    return _girar_cena(c, giro_graus)


def em_l(esq, dir_, frente, tras, corte_x, corte_y, H=TETO, giro_graus=0.0, espelhar=False):
    """Sala em L: a caixa sem o retângulo do canto direito da frente (corte_x × corte_y). A quina de dentro difrata."""
    x1, y1 = dir_ - corte_x, frente - corte_y
    vs = [(-esq, -tras), (dir_, -tras), (dir_, y1), (x1, y1), (x1, frente), (-esq, frente)]
    segs = [seg(vs[i], vs[(i + 1) % 6], 0.8, nome=f"L{i}") for i in range(6)]
    c = cena(segs, H, quinas=[{"p": (x1, y1), "amp": 0.06, "segs": (2, 3)}], verdade={"H": H}, rotulo="em_l")
    return _girar_cena(c, giro_graus, espelhar)


def com_divisoria(c, a, b, topo_z=None, beta=0.8):
    """Divisória (dois lados) de a até b. A ponta livre (b) difrata."""
    out = dict(c)
    out["segmentos"] = c["segmentos"] + [seg(a, b, beta, topo_z, "divisória")]
    out["quinas"] = c["quinas"] + [{"p": tuple(b), "amp": 0.05, "segs": (len(c["segmentos"]),), "topo": topo_z}]
    out["rotulo"] = "divisoria"
    return out


def com_movel(c, centro, largura, profundidade, giro_graus, topo_z, beta=0.85):
    """Móvel grande (armário, estante): um retângulo que reflete e tapa até `topo_z`. Os cantos difratam."""
    cx, cy = centro
    w, d = largura / 2, profundidade / 2
    vs = [(cx + q[0], cy + q[1]) for q in (_girar(v, giro_graus) for v in ((-w, -d), (w, -d), (w, d), (-w, d)))]
    n0 = len(c["segmentos"])
    out = dict(c)
    out["segmentos"] = c["segmentos"] + [seg(vs[i], vs[(i + 1) % 4], beta, topo_z, "móvel") for i in range(4)]
    out["quinas"] = c["quinas"] + [{"p": vs[i], "amp": 0.04, "segs": (n0 + (i - 1) % 4, n0 + i), "topo": topo_z}
                                   for i in range(4)]
    out["rotulo"] = "movel"
    return out


def com_pontos(c, pontos):
    """Refletores pontuais [((x, y, z), refl)]."""
    out = dict(c)
    out["pontos"] = c["pontos"] + [{"p": tuple(p), "refl": r} for p, r in pontos]
    return out


def vazia(pontos=()):
    """Campo livre (sem sala): só os refletores pontuais. O teste de ambiguidade do dono usa esta."""
    return com_pontos(cena([], H=None, rotulo="campo_livre"), pontos)


# --------------------------------------------------------------------------- retornos ideais
def _bloqueado(segs, p, q, ignorar, z0, z1, H, zp):
    """O trecho p→q (alturas desdobradas z0→z1) cruza algum segmento fora de `ignorar` abaixo do topo dele?"""
    for j, s in enumerate(segs):
        if j in ignorar:
            continue
        c = _corte(p, q, s["a"], s["b"])
        if c is None:
            continue
        u, v = c
        if 1e-9 < u < 1 - 1e-9 and -1e-9 <= v <= 1 + 1e-9:
            if s["topo"] is None:
                return True
            z = zp + _dobra(z0 + u * (z1 - z0), H - zp) if H is not None else zp
            if z <= s["topo"]:
                return True
    return False


def _caminhos(segs, p, ordem_max):
    """Caminhos só com paredes, do celular a ele mesmo: [(imagem, [segmentos na ordem da ida], pontos de reflexão
    a partir do receptor [(ponto, segmento, distância desdobrada)])]."""
    out = []
    fila = [((p[0], p[1]), [], [])]
    for _ in range(ordem_max):
        nova = []
        for img, seq, imgs in fila:
            for j, s in enumerate(segs):
                if seq and seq[-1] == j:
                    continue
                im = _refletir(img, s["a"], s["b"])
                nova.append((im, seq + [j], imgs + [im]))
        for im, seq, imgs in nova:
            atual, pts, ok, dist = p, [], True, 0.0
            for k in range(len(seq) - 1, -1, -1):
                s = segs[seq[k]]
                c = _corte(atual, imgs[k], s["a"], s["b"])
                if c is None or not (-1e-9 <= c[0] < 1 - 1e-9) or not (-1e-9 <= c[1] <= 1 + 1e-9):
                    ok = False
                    break
                if c[0] < 1e-7:
                    # duas reflexões no mesmo ponto: só vale no vértice de uma quina côncava (retrorrefletora),
                    # com o caminho chegando de dentro do ângulo entre as duas paredes
                    if not pts or not _quina_concava(segs[pts[-1][1]], s, atual, pts[-2][0] if len(pts) > 1 else p):
                        ok = False
                        break
                X = (atual[0] + c[0] * (imgs[k][0] - atual[0]), atual[1] + c[0] * (imgs[k][1] - atual[1]))
                dist += math.dist(atual, X)
                pts.append((X, seq[k], dist))
                atual = X
            if ok:
                out.append((im, seq, pts))
        fila = nova
    return out


def _quina_concava(s1, s2, v, de):
    """v é a ponta comum de s1 e s2, e a direção de v para `de` fica dentro do ângulo (< 180°) entre os dois?"""
    def ponta(s):
        if math.dist(s["a"], v) < 1e-6:
            return s["b"]
        if math.dist(s["b"], v) < 1e-6:
            return s["a"]
        return None
    a, b = ponta(s1), ponta(s2)
    if a is None or b is None:
        return False
    d1, d2, w = (a[0] - v[0], a[1] - v[1]), (b[0] - v[0], b[1] - v[1]), (de[0] - v[0], de[1] - v[1])

    def cruz(x, y):
        return x[0] * y[1] - x[1] * y[0]
    c12 = cruz(d1, d2)
    if abs(c12) < 1e-12:
        return False
    return cruz(d1, w) * c12 > 0 and cruz(w, d2) * c12 > 0


def retornos(c, pose, ordem=3):
    """Retornos ideais de uma pose: [{r, kappa, amp, cima, tipo}]. pose: {x, y, z, giro_graus}."""
    p = (pose.get("x", 0.0), pose.get("y", 0.0))
    zp = pose.get("z", 0.0)
    t = topo(pose.get("giro_graus", 0.0))
    H = c.get("H")
    hp = None if H is None else H - zp
    segs = c["segmentos"]
    out = []
    verticais = [(0, 0.0)] + ([(1, 2 * hp), (2, 4 * hp)] if hp else [])
    if hp:
        out.append({"r": hp, "kappa": 0.0, "amp": GANHO * BETA_TETO / (2 * hp), "cima": True, "tipo": "teto"})
        out.append({"r": 2 * hp, "kappa": 0.0, "amp": GANHO * BETA_TETO ** 2 * BETA_MESA / (4 * hp), "cima": True,
                    "tipo": "duplo"})
    for im, seq, pts in _caminhos(segs, p, ordem):
        Lh = math.dist(p, im)
        beta = 1.0
        for j in seq:
            beta *= segs[j]["beta"]
        for nv, Z in verticais:
            if len(seq) + nv > ordem:
                continue
            ok = True
            for X, j, sx in pts:  # cada reflexão tem de acontecer abaixo do topo do segmento
                s = segs[j]
                if s["topo"] is not None and zp + (_dobra(Z * sx / Lh, hp) if hp else 0.0) > s["topo"]:
                    ok = False
                    break
            if not ok:
                continue
            nos = [(p, -1, 0.0)] + pts + [(p, -1, Lh)]
            for (A, ja, sa), (B, jb, sb) in zip(nos, nos[1:]):
                if _bloqueado(segs, A, B, {ja, jb}, Z * sa / Lh, Z * sb / Lh, H, zp):
                    ok = False
                    break
            if not ok:
                continue
            L = math.hypot(Lh, Z)
            kap = ((im[0] - p[0]) * t[0] + (im[1] - p[1]) * t[1]) / L
            amp = GANHO * beta * (BETA_TETO ** nv) * (BETA_MESA if nv == 2 else 1.0) / L
            out.append({"r": L / 2, "kappa": kap, "amp": amp, "cima": nv > 0,
                        "tipo": "+".join(segs[j]["nome"] or str(j) for j in seq) + ("+teto" * nv)})
    for q in c["quinas"]:  # difração na aresta vertical: o ponto mais perto da aresta fica na altura do celular
        if q.get("topo") is not None and q["topo"] <= zp:
            continue
        r = math.dist(p, q["p"])
        if r < 0.05 or _bloqueado(segs, p, q["p"], set(q.get("segs", ())), 0.0, 0.0, H, zp):
            continue
        kap = ((q["p"][0] - p[0]) * t[0] + (q["p"][1] - p[1]) * t[1]) / r
        out.append({"r": r, "kappa": kap, "amp": GANHO * q["amp"] / r ** 1.5, "cima": False, "tipo": "quina convexa"})
    for o in c["pontos"]:
        qx, qy, qz = o["p"]
        r = math.dist((p[0], p[1], zp), (qx, qy, qz))
        if r < 0.05 or _bloqueado(segs, p, (qx, qy), set(), 0.0, (qz - zp), H, zp):
            continue
        kap = ((qx - p[0]) * t[0] + (qy - p[1]) * t[1]) / r
        out.append({"r": r, "kappa": kap, "amp": GANHO * o["refl"] / r ** 2, "cima": False, "tipo": "ponto"})
    return [x for x in out if ALCANCE[0] <= x["r"] <= ALCANCE[1]]


# --------------------------------------------------------------------------- ecos medidos (com ruído)
def _juntar(rets):
    """Retornos a menos de JUNTA_M viram um só (a banda do sonar não separa)."""
    rets = sorted(rets, key=lambda x: x["r"])
    grupos = []
    for x in rets:
        if grupos and x["r"] - grupos[-1][-1]["r"] < JUNTA_M:
            grupos[-1].append(x)
        else:
            grupos.append([x])
    out = []
    for g in grupos:
        w = sum(x["amp"] for x in g)
        ks = [x["kappa"] for x in g]
        out.append({"r": sum(x["r"] * x["amp"] for x in g) / w, "kappa": sum(k * x["amp"] for k, x in zip(ks, g)) / w,
                    "amp": math.sqrt(sum(x["amp"] ** 2 for x in g)), "cima": any(x["cima"] for x in g),
                    "misturado": len(g) > 1 and max(ks) - min(ks) > 0.3, "tipos": [x["tipo"] for x in g]})
    return out


def ecos(c, pose, rng, ruido_r=0.002, ruido_k=0.07, p_perda=0.05, n_lixo=0, piso_db=-38.0, n=5, ordem=3):
    """Ecos fundidos de uma pose, na forma que `disparos.fundir` entrega: {r, kappa, nivel, confiavel, cima_db,
    apoio, n, mad_m, repetivel, atipicos}. `tipos` (o que gerou cada eco) só existe aqui, para conferir."""
    out = []
    lista = _juntar(retornos(c, pose, ordem))
    for i, x in enumerate(lista):
        nivel = 20 * math.log10(x["amp"]) + rng.gauss(0, 1.0)
        if nivel < piso_db or rng.random() < p_perda:
            continue
        perto = any(abs(y["r"] - x["r"]) < MISTURA_M for j, y in enumerate(lista) if j != i)
        # como no eco.py: a direção só sai confiável quando os dois alto-falantes concordam, o que falha mais nos
        # ecos fracos e nos que têm outro a menos de 8 cm
        p_conf = 0.95 if nivel >= -24 else (0.65 if nivel >= -29 else 0.35)
        confiavel = not x["misturado"] and not (perto and rng.random() < 0.8) and rng.random() < p_conf
        k = x["kappa"] + rng.gauss(0, ruido_k if confiavel else 0.3)
        apoio = n if nivel >= piso_db + 6 or rng.random() < 0.5 else max(1, n - 1 - int(rng.random() * 3))
        out.append({"r": round(x["r"] + rng.gauss(0, ruido_r), 4), "kappa": round(max(-1.0, min(1.0, k)), 2),
                    "nivel": round(nivel, 1), "confiavel": confiavel,
                    "cima_db": round(rng.gauss(4.0, 1.5) if x["cima"] else rng.gauss(0.0, 1.0), 1),
                    "apoio": apoio, "n": n, "mad_m": round(rng.uniform(0.0008, 0.004), 4),
                    "repetivel": apoio >= n - 1, "atipicos": [], "tipos": x["tipos"]})
    out += lixo(rng, n_lixo, n)
    out.sort(key=lambda e: e["r"])
    return out


def lixo(rng, quantos, n=5):
    """Ecos de lixo: distância e direção ao acaso; a maioria não se repete entre os disparos, alguns sim (ventilador,
    interferência)."""
    out = []
    for _ in range(quantos):
        fixo = rng.random() < 0.3
        apoio = n - int(rng.random() * 2) if fixo else 1 + int(rng.random() * 2)
        out.append({"r": round(rng.uniform(0.5, 8.0), 4), "kappa": round(rng.uniform(-1, 1), 2),
                    "nivel": round(rng.uniform(-38, -27), 1), "confiavel": rng.random() < 0.5,
                    "cima_db": round(rng.gauss(0.0, 2.0), 1), "apoio": apoio, "n": n,
                    "mad_m": round(rng.uniform(0.001, 0.02), 4), "repetivel": apoio >= n - 1, "atipicos": [],
                    "tipos": ["lixo"]})
    return out


# --------------------------------------------------------------------------- cinco disparos (campo livre)
def disparos(c, pose, rng, n=5, ruido_r=0.0005, ruido_k=0.03):
    """`n` disparos crus de uma pose (sem fusão): listas de ecos {r, kappa, nivel, confiavel} com ruído pequeno."""
    lista = _juntar(retornos(c, pose))
    out = []
    for _ in range(n):
        out.append([{"r": round(x["r"] + rng.gauss(0, ruido_r), 4),
                     "kappa": round(max(-1.0, min(1.0, x["kappa"] + rng.gauss(0, ruido_k))), 2),
                     "nivel": round(20 * math.log10(x["amp"]) + rng.gauss(0, 0.3), 1),
                     "confiavel": not x["misturado"]} for x in lista])
    return out


def fundir_simples(listas, tol=0.01):
    """Fusão mínima de disparos da mesma pose, só para os testes: agrupa por distância (±tol), mediana de r e kappa,
    apoio = em quantos disparos o eco aparece. A fusão de verdade é `disparos.fundir` (especialista de sinais)."""
    n = len(listas)
    todos = sorted(((e, i) for i, lst in enumerate(listas) for e in lst), key=lambda x: x[0]["r"])
    grupos = []
    for e, i in todos:
        if grupos and e["r"] - grupos[-1][-1][0]["r"] <= tol:
            grupos[-1].append((e, i))
        else:
            grupos.append([(e, i)])

    def med(v):
        v = sorted(v)
        m = len(v) // 2
        return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2

    out = []
    for g in grupos:
        rs = [e["r"] for e, _ in g]
        r = med(rs)
        apoio = len({i for _, i in g})
        out.append({"r": round(r, 4), "kappa": round(med([e["kappa"] for e, _ in g]), 2),
                    "nivel": round(med([e["nivel"] for e, _ in g]), 1),
                    "confiavel": sum(e["confiavel"] for e, _ in g) * 2 > len(g), "apoio": apoio, "n": n,
                    "mad_m": round(med([abs(x - r) for x in rs]), 4), "repetivel": apoio == n, "atipicos": []})
    return out


# --------------------------------------------------------------------------- exemplos para calibrar e testar
def _dentro(c, p, folga):
    """O ponto p está a mais de `folga` de todos os segmentos?"""
    for s in c["segmentos"]:
        a, b = s["a"], s["b"]
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
        if math.dist(p, (a[0] + t * dx, a[1] + t * dy)) < folga:
            return False
    return True


def _objetos(rng, c, n):
    pts = []
    while len(pts) < n:
        q = (rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5))
        if math.hypot(*q) > 0.6 and _dentro(c, q, 0.4) and _ponto_dentro(c, q):
            pts.append(((q[0], q[1], rng.uniform(0.0, 0.5)), rng.uniform(0.08, 0.25)))
    return pts


def _ponto_dentro(c, q):
    """q está dentro do polígono da sala? (raio para +x cruzando os segmentos de parede, sem móveis/divisórias)"""
    dentro = False
    for s in c["segmentos"]:
        if s["nome"] in ("móvel", "divisória"):
            continue
        (x1, y1), (x2, y2) = s["a"], s["b"]
        if (y1 > q[1]) != (y2 > q[1]) and q[0] < x1 + (q[1] - y1) * (x2 - x1) / (y2 - y1):
            dentro = not dentro
    return dentro


def exemplo(semente):
    """Uma cena e os ecos de uma pose (a origem). Semente par = sala-caixa; ímpar = fora do catálogo, em rodízio."""
    rng = random.Random(semente)
    H = rng.uniform(1.7, 2.4)
    giro = rng.uniform(-45, 45)
    betas = tuple(rng.uniform(0.6, 0.9) for _ in range(4))
    d = [rng.uniform(1.2, 3.8) for _ in range(4)]
    if semente % 2 == 0:
        tipo = "caixa"
    else:
        tipo = TIPOS_FORA[(semente // 2) % len(TIPOS_FORA)]
    if tipo == "caixa":
        c = caixa(*d, H=H, giro_graus=giro, betas=betas)
    elif tipo == "em_l":
        d = [rng.uniform(1.4, 4.0) for _ in range(4)]
        for _ in range(100):  # corte que deixa o celular a ≥ 0,6 m das paredes novas
            cx, cy = rng.uniform(0.35, 0.65) * (d[0] + d[1]), rng.uniform(0.35, 0.65) * (d[2] + d[3])
            if d[1] - cx > 0.6 or d[2] - cy > 0.6:
                break
        c = em_l(*d, cx, cy, H=H, giro_graus=giro + 90 * rng.randrange(4), espelhar=rng.random() < 0.5)
    elif tipo == "divisoria":
        c = caixa(*d, H=H, giro_graus=0.0, betas=betas)
        lado = rng.choice((-1, 1))
        y = lado * rng.uniform(0.6, 0.9) * (d[2] if lado > 0 else d[3])
        comp = rng.uniform(0.4, 0.75) * (d[0] + d[1])
        topo_z = None if rng.random() < 0.5 else rng.uniform(0.6, 1.2)
        c = com_divisoria(c, (-d[0], y), (-d[0] + comp, y), topo_z)
        c = _girar_cena(c, giro, rng.random() < 0.5)
        c["rotulo"] = "divisoria"
    elif tipo == "movel":
        c = caixa(*d, H=H, giro_graus=0.0, betas=betas)
        larg, prof = rng.uniform(1.2, 2.2), rng.uniform(0.45, 0.7)
        parede = rng.randrange(4)  # 0 frente, 1 esquerda, 2 trás, 3 direita
        if parede in (0, 2):
            sinal = 1 if parede == 0 else -1
            cy = sinal * ((d[2] if sinal > 0 else d[3]) - prof / 2 - 0.02)
            centro, g = (rng.uniform(-d[0] + larg / 2, d[1] - larg / 2), cy), 0.0
        else:
            sinal = -1 if parede == 1 else 1
            cx = sinal * ((d[0] if sinal < 0 else d[1]) - prof / 2 - 0.02)
            centro, g = (cx, rng.uniform(-d[3] + larg / 2, d[2] - larg / 2)), 90.0
        c = com_movel(c, centro, larg, prof, g, rng.uniform(0.9, 1.5))
        if not _dentro(c, (0.0, 0.0), 0.5):
            c = com_movel(caixa(*d, H=H, betas=betas), (centro[0] * 1.6, centro[1] * 1.6), larg, prof, g, 1.2)
        c = _girar_cena(c, giro, rng.random() < 0.5)
        c["rotulo"] = "movel"
    else:
        c = cena([], H=None, rotulo="lixo")
    if tipo != "lixo":
        c = com_pontos(c, _objetos(rng, c, rng.randrange(3)))
        e = ecos(c, {"x": 0.0, "y": 0.0, "z": 0.0, "giro_graus": 0.0}, rng, n_lixo=rng.randrange(4))
    else:  # sem sala: só lixo, às vezes com um "teto" que se repete (um teto de verdade sem paredes)
        e = lixo(rng, rng.randrange(12, 30))
        if rng.random() < 0.5:
            e += [{"r": round(H, 4), "kappa": 0.02, "nivel": -19.0, "confiavel": True, "cima_db": 4.0, "apoio": 5,
                   "n": 5, "mad_m": 0.002, "repetivel": True, "atipicos": [], "tipos": ["teto"]},
                  {"r": round(2 * H, 4), "kappa": -0.03, "nivel": -27.0, "confiavel": False, "cima_db": 3.0,
                   "apoio": 5, "n": 5, "mad_m": 0.002, "repetivel": True, "atipicos": [], "tipos": ["duplo"]}]
        e.sort(key=lambda x: x["r"])
    return {"semente": semente, "rotulo": c["rotulo"], "positivo": c["rotulo"] == "caixa", "cena": c, "ecos": e}


def _modulo(nome, arquivo):
    spec = importlib.util.spec_from_file_location(nome, arquivo)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


_ECO = []


def sala_audio(semente):
    """Uma sala-caixa com áudio simulado e os ecos que o eco.py tira dela (o mesmo formato de `exemplo`).

    Paredes de 1,8 a 4 m, teto de 1,7 a 2,6 m acima da mesa, celular girado 0–90°. Blocos curtos (us e au, 2
    repetições) para caber nos testes; a varredura usa blocos mais longos, com ecos um pouco mais limpos."""
    if not _ECO:
        sys.path.insert(0, str(AQUI))
        _ECO.append(_modulo("cap_sala_eco_cenas", AQUI.parent / "controle-ir" / "capacidades" / "sala" / "eco.py"))
        import sala_simulada
        _ECO.append(sala_simulada)
    E, SIM = _ECO
    rng = random.Random(semente)
    esq, dir_, frente, tras = (round(rng.uniform(1.8, 4.0), 2) for _ in range(4))
    h = round(rng.uniform(1.7, 2.6), 2)
    giro = round(rng.uniform(0.0, 90.0), 1)
    blocos = [dict(E.BLOCOS_COMPLETO[0], dur=0.2, periodo=0.4, reps=2),
              dict(E.BLOCOS_COMPLETO[1], dur=0.25, periodo=0.45, reps=2)]
    d, agenda, _ = SIM.simular(blocos, E.montar_sinal, paredes=(esq, dir_, frente, tras), h=h, yaw=giro,
                               semente=semente)
    r = E.analisar(d, agenda, SIM.TAXA, blocos, 343.2)
    # normal de cada parede no referencial do celular: n(α) = (−sen α, cos α), kappa = cos α
    paredes = [{"lado": "frente", "angulo_graus": -giro, "D": frente},
               {"lado": "tras", "angulo_graus": 180.0 - giro, "D": tras},
               {"lado": "esquerda", "angulo_graus": 90.0 - giro, "D": esq},
               {"lado": "direita", "angulo_graus": -90.0 - giro, "D": dir_}]
    c = cena([], H=h, verdade={"H": h, "paredes": paredes, "giro_graus": giro}, rotulo="caixa_audio")
    return {"semente": semente, "rotulo": "caixa_audio", "positivo": True, "cena": c, "ecos": r["ecos"]}


def _geometria():
    spec = importlib.util.spec_from_file_location(
        "cap_sala_geometria_cenas", AQUI.parent / "controle-ir" / "capacidades" / "sala" / "geometria.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def certa(cand, verdade, tol_d=0.05, tol_k=0.35):
    """A candidata (uma pose, na origem com giro 0) bate com a sala de verdade? Teto e cada parede dela a ±tol_d de
    uma parede de verdade com kappa compatível (kappa da parede = cos do ângulo)."""
    if not cand or "paredes" not in verdade or abs(cand["h"] - verdade["H"]) > tol_d:
        return False
    livres = [(w["D"], math.cos(math.radians(w["angulo_graus"]))) for w in verdade["paredes"]]
    paredes = [p for p in cand["paredes"].values() if p]
    for d, k in paredes:
        j = next((j for j, (D, kk) in enumerate(livres) if abs(d - D) <= tol_d and abs(k - kk) <= tol_k), None)
        if j is None:
            return False
        livres.pop(j)
    return len(paredes) >= 2


def avaliar(sementes, G=None, audio=()):
    """Para cada semente: rótulo, se é sala-caixa, as candidatas, a concordância da 1ª, a margem e se a 1ª está
    certa (só nas salas-caixa). `audio`: sementes de salas-caixa com áudio simulado (`sala_audio`), avaliadas junto."""
    G = G or _geometria()
    out = []
    for s, ex in [(s, None) for s in sementes] + [(s, "audio") for s in audio]:
        ex = exemplo(s) if ex is None else sala_audio(s)
        teto = G.achar_teto(ex["ecos"])
        cands = G.candidatos(ex["ecos"], teto) if teto else []
        v = G.veredito(cands, limiar=0.0, margem_min=0.0)
        out.append({"semente": s, "rotulo": ex["rotulo"], "positivo": ex["positivo"],
                    "concordancia": v["concordancia"], "margem": v["margem"] if v["margem"] is not None else 0.0,
                    "certa": ex["positivo"] and certa(cands[0] if cands else None, ex["cena"]["verdade"]),
                    "candidatos": cands, "exemplo": ex})
    return out


def contar_paredes(cand, verdade, tol_d=0.05, tol_k=0.35):
    """(teto certo, paredes certas, paredes falsas) da candidata contra a verdade: cada parede dela casa com no
    máximo uma de verdade (±tol_d, kappa ±tol_k); a que não casa é falsa."""
    if not cand or "paredes" not in verdade:
        return False, 0, 0
    livres = [(w["D"], math.cos(math.radians(w["angulo_graus"]))) for w in verdade["paredes"]]
    certas = falsas = 0
    for d, k in (p for p in cand["paredes"].values() if p):
        j = next((j for j, (D, kk) in enumerate(livres) if abs(d - D) <= tol_d and abs(k - kk) <= tol_k), None)
        if j is None:
            falsas += 1
        else:
            certas += 1
            livres.pop(j)
    return abs(cand["h"] - verdade["H"]) <= tol_d, certas, falsas


def taxas(avaliados, limiar, margem_min=0.0):
    """Falsa aceitação: fora do catálogo que NÃO sai como "nenhum modelo explica bem". Falsa rejeição: sala-caixa
    que sai como "nenhum modelo explica bem". Nas salas-caixa aceitas: quantas saem "explica" com a sala certa,
    "explica" com a sala errada e "ambíguo"."""
    pos = [a for a in avaliados if a["positivo"]]
    neg = [a for a in avaliados if not a["positivo"]]
    aceitas = [a for a in pos if a["concordancia"] >= limiar]
    por_tipo, rejeitadas = {}, {}
    for a in neg:
        t = por_tipo.setdefault(a["rotulo"], [0, 0])
        t[0] += a["concordancia"] >= limiar
        t[1] += 1
    for a in pos:
        t = rejeitadas.setdefault(a["rotulo"], [0, 0])
        t[0] += a["concordancia"] < limiar
        t[1] += 1
    paredes = {}
    for a in pos:
        teto, certas, falsas = contar_paredes(a["candidatos"][0] if a["candidatos"] else None,
                                              a["exemplo"]["cena"]["verdade"])
        t = paredes.setdefault(a["rotulo"], {"teto_certo": 0, "salas": 0, "paredes_certas": 0, "paredes_falsas": 0,
                                             "paredes": 0})
        t["teto_certo"] += teto
        t["salas"] += 1
        t["paredes_certas"] += certas
        t["paredes_falsas"] += falsas
        t["paredes"] += len(a["exemplo"]["cena"]["verdade"]["paredes"])
    return {"falsa_aceitacao": round(sum(a["concordancia"] >= limiar for a in neg) / max(1, len(neg)), 3),
            "falsa_rejeicao": round(sum(a["concordancia"] < limiar for a in pos) / max(1, len(pos)), 3),
            "aceitas_por_tipo": {k: f"{v[0]}/{v[1]}" for k, v in por_tipo.items()},
            "rejeitadas_por_tipo": {k: f"{v[0]}/{v[1]}" for k, v in rejeitadas.items()},
            "por_parede": paredes,
            "caixas": {"explica_certa": sum(a["margem"] >= margem_min and a["certa"] for a in aceitas),
                       "explica_errada": sum(a["margem"] >= margem_min and not a["certa"] for a in aceitas),
                       "ambigua": sum(a["margem"] < margem_min for a in aceitas),
                       "rejeitada": len(pos) - len(aceitas)},
            "positivos": len(pos), "negativos": len(neg)}


def _melhor_corte(valores, custo):
    """O corte de menor custo entre os pontos médios dos valores; empate: o meio do melhor intervalo."""
    vs = sorted(set(valores))
    cortes = [vs[0] - 0.01] + [(a + b) / 2 for a, b in zip(vs, vs[1:])] + [vs[-1] + 0.01]
    custos = [(custo(c), c) for c in cortes]
    menor = min(x for x, _ in custos)
    melhores = [c for x, c in custos if abs(x - menor) < 1e-9]
    return round((melhores[0] + melhores[-1]) / 2, 2)


def calibrar(sementes=SEMENTES_CALIBRACAO, G=None, audio=SEMENTES_AUDIO_CALIBRACAO):
    """Os dois limiares do veredito, só com o conjunto de calibração (cenas sem áudio + salas-caixa com áudio):
    1. `limiar` da concordância: minimiza falsa aceitação + falsa rejeição (pesos iguais);
    2. `margem_min`: nas salas-caixa aceitas, minimiza "explica" com a sala errada + "ambíguo" com a sala certa.
    Devolve os dois (2 casas) e as taxas nesse mesmo conjunto."""
    av = avaliar(sementes, G, audio)

    def custo_limiar(c):
        t = taxas(av, c)
        return t["falsa_aceitacao"] + t["falsa_rejeicao"]
    limiar = _melhor_corte([a["concordancia"] for a in av], custo_limiar)
    aceitas = [a for a in av if a["positivo"] and a["concordancia"] >= limiar]

    def custo_margem(m):
        return sum((a["margem"] >= m) != a["certa"] for a in aceitas)
    margem = max(0.0, _melhor_corte([a["margem"] for a in aceitas] or [0.0], custo_margem))
    return {"limiar": limiar, "margem_min": margem, **taxas(av, limiar, margem),
            "sementes": [min(sementes), max(sementes)],
            "sementes_audio": [min(audio), max(audio)] if audio else None, "n": len(av)}


if __name__ == "__main__":
    G = _geometria()
    r = calibrar(G=G)
    print("calibração:", r)
    if "--teste" in sys.argv:
        print("teste:", taxas(avaliar(SEMENTES_TESTE, G, SEMENTES_AUDIO_TESTE), r["limiar"], r["margem_min"]))
