"""Sonar da sala, parte do modelo 3D: a medição vira uma cena em metros (sala, mesa, celular, pessoas, objetos) e
duas saídas para ver em qualquer lugar: uma página HTML que funciona sem internet (visor3d.html: girar e aproximar
com o dedo) e um arquivo OBJ (abre no Blender, no Visualizador 3D do Windows e em apps de 3D).

Coordenadas da cena: x de 0 (parede da esquerda) até a largura, y de 0 (fundo) até o comprimento (frente), z do chão
(0) ao teto. "Frente" é a parede para onde o topo do celular mais aponta. Com uma medição só, esquerda e direita são
uma convenção (o kappa é um cosseno): a cena diz isso em `espelho_possivel`. Com duas medições (celular girado no
mesmo lugar), as paredes têm direção completa.
"""
import html
import json
import math
import os
import unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
VISOR = os.path.join(AQUI, "visor3d.html")
MESA = (0.65, 0.5)              # tampo típico de carteira: largura × profundidade (m)
SENTADO, EM_PE = 1.25, 1.65     # altura de quem aparece no desenho (o sonar não mede a altura)
PEITO = 0.35                    # o eco de quem está sentado vem do tronco, ~35 cm acima do tampo
LADOS = ("frente", "fundo", "esquerda", "direita")
NOMES = {"frente": "Parede da frente", "fundo": "Parede do fundo", "esquerda": "Parede da esquerda",
         "direita": "Parede da direita"}
CONF = {"alta": "alta", "media": "média", "baixa": "baixa", "nao_vista": "não vista"}
ORDEM_CONF = ("nao_vista", "baixa", "media", "alta")
# o que o mapa mostra de cada superfície (legenda pedida): sustentada por medição, inferida pelo modelo da sala ou sem
# cobertura; e a faixa de incerteza (a mesma de geometria.MARGEM)
CATEGORIA = {"alta": "medida", "media": "medida", "baixa": "inferida", "nao_vista": "sem_cobertura"}
TEXTO_CAT = {"medida": "Medida", "inferida": "Inferida pelo modelo da sala",
             "sem_cobertura": "Sem cobertura suficiente"}
INCERTEZA = {"alta": 0.03, "media": 0.10, "baixa": 0.30}
PLURAL = {"celular": "celulares", "computador": "computadores", "relógio ou pulseira": "relógios ou pulseiras",
          "fone ou caixa de som": "fones ou caixas de som", "celular ou computador": "celulares ou computadores"}


def num(v, casas=2):
    """Número em português: 2,06."""
    return f"{v:.{casas}f}".replace(".", ",")


def frase(partes):
    """Junta pistas numa frase com maiúscula e ponto final."""
    t = "; ".join(p for p in partes if p)
    return (t[:1].upper() + t[1:] + ("" if t.endswith(".") else ".")) if t else ""


def data_br(quando):
    """'2026-12-10 14:03:22' → '10/12/2026 às 14:03'."""
    if not quando:
        return ""
    dia, _, hora = str(quando).partition(" ")
    p = dia.split("-")
    if len(p) != 3:
        return str(quando)
    return f"{p[2]}/{p[1]}/{p[0]}" + (f" às {hora[:5]}" if hora else "")


def _normal(angulo_graus):
    """Direção no plano do celular (x à direita, y para o topo) a partir do topo, em graus anti-horários."""
    a = math.radians(angulo_graus)
    return (-math.sin(a), math.cos(a))


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def _girar(p, graus):
    """Gira um ponto do plano (anti-horário, visto de cima)."""
    if not graus:
        return p
    a = math.radians(graus)
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def lados_por_kappa(ka):
    """{vaga: lado físico} de uma sala-caixa cuja vaga A tem kappa ka (as outras: -ka, √(1-ka²), -√(1-ka²)).
    frente = a de kappa maior (para onde o topo do celular aponta), fundo = a oposta; das duas laterais, a de kappa
    maior é a esquerda. Numa posição só, esquerda e direita são uma convenção (o espelho não se separa), mas a mesma
    em todos os disparos. As vagas não servem de rótulo: A é a parede que prendeu a caixa e muda entre disparos
    (regressão S17). O empate (sala a 45°) fica com a ordem A, B, C, D. varredura.lados_por_kappa é a mesma regra."""
    ka = max(-1.0, min(1.0, float(ka)))
    s = math.sqrt(max(0.0, 1 - ka * ka))
    kappas = {"A": ka, "B": -ka, "C": s, "D": -s}
    ordem = sorted("ABCD", key=lambda v: -kappas[v])
    return {ordem[0]: "frente", ordem[1]: "esquerda", ordem[2]: "direita", ordem[3]: "fundo"}


def paredes_do_celular(med):
    """Paredes no referencial do celular (na fusão, o da 1ª medição): [{n, d, confianca, pistas, vaga}] e se
    esquerda e direita podem estar trocadas."""
    duas = med.get("duas_medicoes") or {}
    if len([p for p in duas.get("paredes") or [] if p.get("distancia_m")]) >= 3:
        return [{"n": _normal(p["angulo_graus"]), "d": p.get("distancia_m"), "vaga": None,
                 "confianca": p.get("confianca", "baixa") if p.get("distancia_m") else "nao_vista",
                 "pistas": ["vista nas duas medições, com direção completa"] +
                           (["a quina com o teto confirma"] if p.get("quina_teto_confirma") else [])}
                for p in duas["paredes"]], False
    lista = {p.get("vaga"): p for p in med.get("paredes") or []}
    a = lista.get("A")
    if not a or a.get("distancia_m") is None:
        return [], True
    ka = max(-1.0, min(1.0, float(a.get("kappa", 0.0))))
    s = math.sqrt(max(0.0, 1 - ka * ka))
    # kappas cos φ, -cos φ, sen φ, -sen φ (geometria._vagas). O espelho segue `lados_por_kappa`: a lateral de kappa
    # maior fica à esquerda, em qualquer disparo, seja qual for a parede que prendeu a caixa (regressão S17)
    normais = {"A": (s, ka), "B": (-s, -ka), "C": (-ka, s), "D": (ka, -s)}
    esq = next(v for v, lado in lados_por_kappa(ka).items() if lado == "esquerda")
    if normais[esq][0] > 0:
        normais = {v: (-x, y) for v, (x, y) in normais.items()}
    return [{"n": normais[v], "d": (lista.get(v) or {}).get("distancia_m"), "vaga": v,
             "confianca": (lista.get(v) or {}).get("confianca", "nao_vista"),
             "pistas": (lista.get(v) or {}).get("pistas") or []} for v in "ABCD"], True


def _lados(paredes, topo=(0.0, 1.0)):
    """Eixos da sala no plano do celular: Y' = parede para onde o topo mais aponta, X' = Y' girado para a direita."""
    yv = max((p["n"] for p in paredes), key=lambda n: _dot(n, topo))
    xv = (yv[1], -yv[0])
    lados = {}
    for p in paredes:
        c = {"frente": _dot(p["n"], yv), "fundo": -_dot(p["n"], yv), "direita": _dot(p["n"], xv),
             "esquerda": -_dot(p["n"], xv)}
        lado = max(c, key=c.get)
        if lado not in lados or (p["d"] and not lados[lado]["d"]):
            lados[lado] = p
    return xv, yv, lados


def _lugar(r_h, kappa, dentro, giro=0.0, lado=1):
    """Ponto a r_h m na horizontal com cosseno kappa ao longo do celular, já no referencial das paredes. Tenta primeiro
    o `lado` (+1 = à direita do celular) e usa o outro (o espelho) se cair fora da sala.
    Devolve (ponto, lado) ou (None, None)."""
    k = max(-1.0, min(1.0, kappa))
    s = math.sqrt(max(0.0, 1 - k * k))
    for sinal in (lado, -lado):
        p = _girar((sinal * s * r_h, k * r_h), giro)
        if dentro(p):
            return p, sinal
    return None, None


def cena(med, titulo=None):
    """Medição (a que principal.medir guarda) → cena 3D com textos prontos. Parede sem eco fica na distância típica
    das outras, marcada como 'nao_vista'. Pessoas e objetos podem trazer x, y (m, referencial do celular desta
    medição) para fixar o lugar; sem eles, o lado vem do kappa e da sala."""
    h = float((med.get("teto") or {}).get("r") or 0.0)
    if h <= 0:
        raise ValueError("a medição não tem teto: sem ele não há modelo 3D")
    mesa = float(med.get("altura_mesa", 0.75))
    paredes, espelho = paredes_do_celular(med)
    if not paredes:
        raise ValueError("a medição não tem paredes")
    duas = med.get("duas_medicoes") or {}
    giro = 0.0 if espelho else float(duas.get("giro_graus") or 0.0)  # desta medição para a 1ª (a das paredes)
    topo = _normal(giro)
    xv, yv, lados = _lados(paredes, topo)
    conhecidas = sorted(p["d"] for p in lados.values() if p.get("d"))
    padrao = conhecidas[len(conhecidas) // 2] if conhecidas else 3.0
    d = {}
    for lado in LADOS:
        p = lados.get(lado) or {"d": None, "confianca": "nao_vista", "pistas": [], "vaga": None}
        conf = p["confianca"] if p["d"] else "nao_vista"
        d[lado] = {"d": p["d"] or padrao, "confianca": conf, "pistas": p["pistas"], "vaga": p.get("vaga"),
                   "categoria": p.get("categoria") or CATEGORIA.get(conf, "inferida"),
                   "incerteza": p.get("incerteza_m", INCERTEZA.get(conf))}
    W, L, H = d["esquerda"]["d"] + d["direita"]["d"], d["fundo"]["d"] + d["frente"]["d"], h + mesa
    ox, oy = d["esquerda"]["d"], d["fundo"]["d"]

    def sala(p, z=0.0):
        return [round(_dot(p, xv) + ox, 3), round(_dot(p, yv) + oy, 3), round(z, 3)]

    def dentro(p, folga=0.15):
        x, y, _ = sala(p)
        return folga < x < W - folga and folga < y < L - folga

    out = {"versao": 1, "titulo": titulo or "Sala em 3D", "quando": med.get("quando"),
           "sala": {"largura": round(W, 3), "comprimento": round(L, 3), "altura": round(H, 3)},
           "mesa": {"centro": [round(ox, 3), round(oy, 3)], "largura": MESA[0], "profundidade": MESA[1],
                    "altura": mesa},
           "celular": {"pos": [round(ox, 3), round(oy, 3), mesa],
                       "angulo_graus": round(math.degrees(math.atan2(-_dot(topo, xv), _dot(topo, yv))), 1)},
           "teto": {"acima_da_mesa": round(h, 3), "confianca": (med.get("teto") or {}).get("confianca", "media")},
           "paredes": [{"lado": k, "distancia": round(v["d"], 3), "confianca": v["confianca"],
                        "categoria": v["categoria"], "incerteza_m": v["incerteza"]} for k, v in d.items()],
           "pessoas": [], "objetos": [], "espelho_possivel": espelho}
    out["poses"] = [{"id": "P1", "pos": out["celular"]["pos"], "angulo_graus": out["celular"]["angulo_graus"],
                     "rotulo": "celular"}]
    extra = []
    # pessoas: o que se mexe. Quem está a menos de 0,8 m, atrás do celular, é quem o usa.
    mov = [m for m in ((med.get("pessoas") or {}).get("movimento") or []) if m.get("distancia_m")]
    voce = next((m for m in mov if m["distancia_m"] <= 0.8 and m.get("kappa") is not None and m["kappa"] <= -0.5), None)
    for m in mov:
        r, k = m["distancia_m"], m.get("kappa")
        fraco = m.get("movimento") != "claro"
        quem = "Movimento fraco" if fraco else "Movimento"
        r_h = math.sqrt(max(0.0, r * r - PEITO * PEITO))
        if "x" in m and "y" in m:
            p, sinal, r_h = _girar((m["x"], m["y"]), giro), (1 if m["x"] >= 0 else -1), math.hypot(m["x"], m["y"])
            if not dentro(p, 0.05):
                p = None
        elif k is None:
            extra.append(f"{quem} a {num(r, 1)} m sem direção: fica fora do desenho.")
            continue
        else:
            p, sinal = _lugar(r_h, k, dentro, giro)
        if p is None:
            extra.append(f"{quem} a {num(r, 1)} m cai fora da sala: deve ser o eco de alguém numa parede.")
            continue
        nome = "você" if m is voce else ("movimento fraco" if fraco else "pessoa se mexendo")
        item = {"pos": sala(p), "altura": EM_PE if m.get("em_pe") else SENTADO, "fraco": fraco,
                "rotulo": nome if m is voce else f"{nome} · {num(r, 1)} m"}
        if not m.get("lado_certo", k is None or abs(k) >= 0.95):
            # onde a pessoa pode estar: a faixa de kappa do mesmo lado (o outro lado é o espelho)
            k0, k1 = m.get("kappa_faixa") or (k - 0.15, k + 0.15)
            arco = []
            for i in range(13):
                kk = max(-1.0, min(1.0, k0 + (k1 - k0) * i / 12))
                arco.append(sala(_girar((sinal * math.sqrt(1 - kk * kk) * r_h, kk * r_h), giro))[:2])
            item["arco"] = arco
        out["pessoas"].append(item)
    for o in med.get("objetos") or []:
        r = o.get("distancia_m")
        if r is None:
            continue
        no_teto = str(o.get("onde", "")).startswith("no teto")
        if "x" in o and "y" in o:
            p = _girar((o["x"], o["y"]), giro)
        else:
            k, r_h = o.get("kappa") or 0.0, r
            if no_teto:  # o eco vem de cima: a distância na horizontal é o que sobra da inclinada
                alt = min(h - 0.1, r)
                r_h = math.sqrt(max(0.0, r * r - alt * alt))
                k = max(-1.0, min(1.0, k * r / r_h)) if r_h > 0.05 else 0.0
            p, _ = _lugar(r_h, k, dentro, giro)
        if p is None or not dentro(p, 0.0):
            continue
        out["objetos"].append({"pos": sala(p, H - 0.1 if no_teto else mesa), "no_teto": no_teto,
                               "rotulo": o.get("rotulo") or (f"no teto · {num(r, 1)} m" if no_teto
                                                             else f"{num(r, 1)} m")})
    out["textos"] = textos(out, med, d, extra)
    out["obj"] = obj(out)
    return out


def _planta(c, med, d):
    """Linha da planta: área e volume com a faixa, quando a medição traz."""
    W, L, H = c["sala"]["largura"], c["sala"]["comprimento"], c["sala"]["altura"]
    pior = min((v["confianca"] for v in d.values()), key=ORDEM_CONF.index)
    duas = med.get("duas_medicoes") or {}
    m = med.get("medidas") or {}
    linha = {"rotulo": "Planta", "confianca": pior}
    if not c["espelho_possivel"] and duas.get("area_m2"):
        linha.update(valor=f"≈ {num(duas['area_m2'], 0)} m²",
                     texto=f"{num(W, 1)} m de largura × {num(L, 1)} m de comprimento; volume ≈ "
                           f"{num(duas.get('volume_m3') or W * L * H, 0)} m³.")
        return linha
    area, vol = m.get("area_m2") or {}, m.get("volume_m3") or {}
    if area.get("estimativa"):
        ab, cd = m.get("eixo_AB_m") or {}, m.get("eixo_CD_m") or {}
        larg, comp = (ab, cd) if d["direita"]["vaga"] in ("A", "B") else (cd, ab)

        def eixo(nome, e, v):
            if e.get("minimo") is None or e.get("maximo") is None:
                return f"{nome} ≈ {num(v, 1)} m"
            return f"{nome} ≈ {num(v, 1)} m ({num(e['minimo'], 1)} a {num(e['maximo'], 1)})"

        texto = eixo("largura", larg, W) + " × " + eixo("comprimento", comp, L)
        if vol.get("estimativa"):
            texto += f"; volume ≈ {num(vol['estimativa'], 0)} m³ ({num(vol['minimo'], 0)} a {num(vol['maximo'], 0)})"
        linha.update(valor=f"≈ {num(area['estimativa'], 0)} m²",
                     faixa=f"{num(area['minimo'], 0)}–{num(area['maximo'], 0)}", texto=frase([texto]))
        return linha
    linha.update(valor=f"≈ {num(W * L, 0)} m²",
                 texto=f"{num(W, 1)} × {num(L, 1)} m, com paredes não vistas na distância típica das outras; "
                       f"volume ≈ {num(W * L * H, 0)} m³.")
    return linha


def textos(c, med, d, extra=()):
    """Título, lista de medidas e notas, já em português (a página só mostra)."""
    W, L, H = c["sala"]["largura"], c["sala"]["comprimento"], c["sala"]["altura"]
    certo = all(v["confianca"] == "alta" for v in d.values())
    nb = "\u00a0"  # sem quebra dentro das medidas
    t = {"h1": f"A sala tem {'' if certo else 'cerca de '}{num(W, 1)}{nb}×{nb}{num(L, 1)}{nb}m e {num(H, 1)}{nb}m de "
               "pé-direito",
         "lede": ("Maquete montada só com o som do celular deitado na mesa, sem câmera. As paredes de traço cheio "
                  "foram medidas; as tracejadas são estimativas, com a confiança marcada ao lado.")}
    teto = c["teto"]
    linhas = [{"rotulo": "Teto, acima da mesa", "valor": f"{num(teto['acima_da_mesa'])} m",
               "confianca": teto["confianca"],
               "texto": frase((med.get("teto") or {}).get("pistas") or ["o eco que vem de cima"])}]
    for lado in LADOS:
        v = d[lado]
        rot = NOMES[lado] + (" (lado incerto)" if c["espelho_possivel"] and lado in ("esquerda", "direita") else "")
        linha = {"rotulo": rot, "confianca": v["confianca"]}
        if v["confianca"] == "nao_vista":
            linha.update(valor=f"? (≈ {num(v['d'], 1)} m)",
                         texto="Sem cobertura suficiente: nenhum eco próprio; posta na distância típica das outras.")
        else:
            casas = 1 if v["confianca"] == "baixa" else 2
            linha["valor"] = ("" if v["confianca"] == "alta" else "≈ ") + num(v["d"], casas) + " m"
            if v["incerteza"]:
                linha["faixa"] = f"±{v['incerteza'] * 100:.0f} cm"
            linha["texto"] = TEXTO_CAT[v["categoria"]] + ". " + (frase(v["pistas"][:3]) or "Só pelo encaixe da sala.")
        linhas.append(linha)
    linhas.append(_planta(c, med, d))
    if med.get("rt60_s"):
        linhas.append({"rotulo": "Reverberação", "valor": f"{num(med['rt60_s'])} s", "confianca": "alta",
                       "texto": "Tempo para o som cair 60 dB: quanto maior, mais dura e vazia a sala."})
    t["medidas"] = linhas
    notas = []
    if c["espelho_possivel"]:
        notas.append("Esquerda e direita podem estar trocadas: com uma medição só, os dois microfones em linha dão o "
                     "ângulo em relação ao comprimento do celular, não o lado. Girar o celular 90° no mesmo lugar e "
                     "medir de novo resolve.")
    else:
        notas.append("Duas medições com o celular girado no mesmo lugar: as paredes têm direção completa.")
    notas.append(f"A altura da mesa ({num(c['mesa']['altura'])} m) é a típica, não medida; o teto foi medido a partir "
                 "do tampo.")
    if any(p.get("arco") for p in c["pessoas"]):
        notas.append("A faixa clara no chão mostra onde a pessoa pode estar: o sonar dá a distância e o ângulo com o "
                     "celular, mas não o lado.")
    p = (med.get("encaixe") or {}).get("p_acaso")
    if p is not None and p > 0.1:
        notas.append("No teste do acaso, a sala inteira não se destacou de ecos sorteados: valem o teto e as paredes "
                     "de confiança alta ou média.")
    bt = (med.get("pessoas") or {}).get("bluetooth") or {}
    if bt.get("por_tipo"):
        partes = [f"{n} {PLURAL.get(tipo, tipo) if n > 1 else tipo} {faixa}"
                  for tipo, faixas in bt["por_tipo"].items() for faixa, n in faixas.items()]
        notas.append("Pelo Bluetooth (só contagem, sem nomes): " + "; ".join(partes) + ".")
    t["notas"] = notas + list(extra) + list(med.get("notas_3d") or [])
    return t


# --------------------------------------------------------------------------- OBJ
def _caixa(x0, y0, z0, x1, y1, z1):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (3, 0, 4, 7), (1, 2, 6, 5)]  # normais para fora
    return v, f


def obj(c):
    """A cena em OBJ (metros, Y para cima, como esperam os visualizadores). Chão, teto e paredes virados para dentro;
    o nome de cada parede leva a confiança."""
    W, L, H = c["sala"]["largura"], c["sala"]["comprimento"], c["sala"]["altura"]
    grupos = [("chao", [(0, 0, 0), (W, 0, 0), (W, L, 0), (0, L, 0)], [(0, 1, 2, 3)]),
              ("teto", [(0, 0, H), (0, L, H), (W, L, H), (W, 0, H)], [(0, 1, 2, 3)])]
    planos = {"fundo": [(0, 0, 0), (0, 0, H), (W, 0, H), (W, 0, 0)],
              "frente": [(0, L, 0), (W, L, 0), (W, L, H), (0, L, H)],
              "esquerda": [(0, 0, 0), (0, L, 0), (0, L, H), (0, 0, H)],
              "direita": [(W, 0, 0), (W, 0, H), (W, L, H), (W, L, 0)]}
    for p in c["paredes"]:
        grupos.append((f"parede_{p['lado']}_{p['confianca']}", planos[p["lado"]], [(0, 1, 2, 3)]))
    m = c["mesa"]
    (mx, my), a = m["centro"], m["altura"]
    grupos.append(("mesa", *_caixa(mx - m["largura"] / 2, my - m["profundidade"] / 2, a - 0.03,
                                   mx + m["largura"] / 2, my + m["profundidade"] / 2, a)))
    cx, cy, cz = c["celular"]["pos"]
    grupos.append(("celular", *_caixa(cx - 0.04, cy - 0.08, cz, cx + 0.04, cy + 0.08, cz + 0.01)))
    for i, p in enumerate(c["pessoas"]):
        x, y, _ = p["pos"]
        grupos.append((f"pessoa_{i + 1}", *_caixa(x - 0.2, y - 0.15, 0, x + 0.2, y + 0.15, p["altura"])))
    for i, o in enumerate(c["objetos"]):
        x, y, z = o["pos"]
        if o["no_teto"]:
            grupos.append((f"objeto_teto_{i + 1}", *_caixa(x - 0.25, y - 0.25, H - 0.1, x + 0.25, y + 0.25, H)))
        else:
            grupos.append((f"objeto_{i + 1}", *_caixa(x - 0.12, y - 0.12, z - 0.12, x + 0.12, y + 0.12, z + 0.12)))
    linhas = ["# Sala medida pelo sonar do celular (capacidade sala do controle-ir). Metros, Y para cima.",
              f"# largura {W:.2f} x comprimento {L:.2f} x altura {H:.2f}"]
    base = 1
    for nome, vs, fs in grupos:
        linhas.append(f"o {nome}")
        linhas += [f"v {x:.3f} {z:.3f} {-y:.3f}" for x, y, z in vs]
        linhas += ["f " + " ".join(str(base + i) for i in face) for face in fs]
        base += len(vs)
    return "\n".join(linhas) + "\n"


# --------------------------------------------------------------------------- página
def _pips(conf):
    n = {"alta": 3, "media": 2, "baixa": 1}.get(conf, 0)
    return "".join('<i class="f"></i>' if i < n else "<i></i>" for i in range(3)) + \
        f"<span>{html.escape(CONF.get(conf, conf))}</span>"


def pagina(c):
    """Página HTML completa e sem dependências obrigatórias: o visor com a cena embutida."""
    with open(VISOR, encoding="utf-8") as f:
        modelo = f.read()
    t = c["textos"]
    esc = html.escape
    medidas = "".join(
        f'<div class="it"><dt>{esc(x["rotulo"])}</dt><dd class="v">{esc(x["valor"])}'
        + (f' <small>{esc(x["faixa"])}</small>' if x.get("faixa") else "")
        + f'</dd><dd class="c">{_pips(x["confianca"])}</dd><dd class="p">{esc(x["texto"])}</dd></div>'
        for x in t["medidas"])
    notas = "".join(f"<li>{esc(n)}</li>" for n in t["notas"])
    quando = data_br(c.get("quando"))
    rodape = (f"Medição de {quando}, com o celular deitado na mesa. " if quando else "") + \
        "Nenhuma câmera foi usada: o áudio é apagado e só os números ficam guardados."
    # dentro de <script>, "<" vira < (JSON válido) para nada fechar a tag antes da hora
    dados = json.dumps({k: v for k, v in c.items() if k != "textos"}, ensure_ascii=False).replace("<", "\\u003c")
    trocas = {"__TITULO__": esc(c["titulo"]), "__H1__": esc(t["h1"]), "__LEDE__": esc(t["lede"]),
              "__MEDIDAS__": medidas, "__NOTAS__": notas, "__RODAPE__": esc(rodape), "__CENA__": dados}
    for chave, valor in trocas.items():
        modelo = modelo.replace(chave, valor)
    return modelo


def salvar(c, pasta, nome="modelo3d"):
    """Grava a página, o OBJ e a cena em `pasta`. Devolve os caminhos."""
    os.makedirs(pasta, exist_ok=True)
    caminhos = {"html": os.path.join(pasta, nome + ".html"), "obj": os.path.join(pasta, nome + ".obj"),
                "cena": os.path.join(pasta, nome + ".json")}
    with open(caminhos["html"], "w", encoding="utf-8") as f:
        f.write(pagina(c))
    with open(caminhos["obj"], "w", encoding="utf-8") as f:
        f.write(c["obj"])
    with open(caminhos["cena"], "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in c.items() if k != "obj"}, f, ensure_ascii=False)
    return caminhos


# Acerto medido nas 100 salas-caixa de teste com áudio simulado (testes/sala_cenas.py, sementes 8000–8099): parede a
# ±5 cm e com a direção certa; teto a ±3 cm. É o que a descrição diz sobre "quanto confiar". Vale para o simulador:
# refaça com medições de trena quando houver.
ACERTO_PAREDE = {"alta": (53, 66), "media": (145, 188), "baixa": (40, 146)}
ACERTO_TETO = {"alta": (50, 53), "media": (22, 25), "baixa": (10, 22)}
CONF_TXT = {"alta": "confiança alta", "media": "confiança média", "baixa": "confiança baixa",
            "nao_vista": "não vista"}


def _pct(par):
    return f"{round(100 * par[0] / par[1])}%"


def _onde_celular(c, d):
    """Onde o celular está na planta, em palavras."""
    W, L = c["sala"]["largura"], c["sala"]["comprimento"]
    x, y = d["esquerda"]["distancia"], d["fundo"]["distancia"]
    partes = []
    for frac, perto, longe in ((y / L, "fundo", "frente"), (x / W, "esquerda", "direita")):
        if abs(frac - 0.5) <= 0.08:
            partes.append(None)
        else:
            partes.append(perto if frac < 0.5 else longe)
    a, b = partes
    if a is None and b is None:
        return "quase no centro da sala"
    if a is None:
        return f"no meio do comprimento, mais perto da parede da {b}"
    nome_a = "do fundo" if a == "fundo" else "da frente"
    if b is None:
        return f"no meio da largura, mais perto {nome_a}"
    return f"mais perto {nome_a} e da parede da {b}"


def _mov_txt(p):
    """Um ponto com movimento em palavras: "você (perto do celular)" ou "pessoa se mexendo a 2,2 m"."""
    rot = str(p.get("rotulo") or "movimento")
    if " · " in rot:
        nome, dist = rot.split(" · ", 1)
        return f"{nome} a {dist}"
    return "você (perto do celular)" if rot == "você" else rot


def _lista(itens):
    """["a", "b", "c"] → "a, b e c"."""
    itens = list(itens)
    return " e ".join(itens) if len(itens) <= 2 else ", ".join(itens[:-1]) + " e " + itens[-1]


def descrever(c, med, ctx=None):
    """A sala em parágrafos curtos, do mais firme para o menos firme: tamanho, teto, cada parede vista do celular,
    onde o celular está, o que há dentro, quanto confiar e o que firmaria a medição. Só diz o que a medição sustenta;
    o incerto vem marcado como incerto. ctx (opcional): origem, disparos, poses, temperatura_c, c_m_s, veredito."""
    ctx = ctx or {}
    S, nb = c["sala"], "\u00a0"
    W, L, H = S["largura"], S["comprimento"], S["altura"]
    d = {p["lado"]: p for p in c["paredes"]}
    confs = [p["confianca"] for p in c["paredes"]]
    todas_altas = all(x == "alta" for x in confs)
    quando = data_br(c.get("quando"))
    como = ctx.get("origem") or "medição com o celular"
    out = [f"{'Sala' if todas_altas else 'Sala de cerca de'} {num(W, 1)}{nb}×{nb}{num(L, 1)}{nb}m "
           f"(≈{nb}{num(W * L, 0)}{nb}m²) e pé-direito de {num(H, 1)}{nb}m (volume ≈{nb}{num(W * L * H, 0)}{nb}m³). "
           f"Levantada só com o som do celular deitado numa mesa, sem câmera"
           + (f", em {quando}" if quando else "") + f": {como}."]
    t = c["teto"]
    pistas = (med.get("teto") or {}).get("pistas") or []
    out.append(f"O teto está {num(t['acima_da_mesa'])}{nb}m acima do tampo, com {CONF_TXT.get(t['confianca'], t['confianca'])}"
               + (f": {'; '.join(x[:1].lower() + x[1:] for x in pistas[:2])}" if pistas else "") + ". Com a mesa de "
               f"{num(c['mesa']['altura'])}{nb}m (altura típica, não medida), o pé-direito fica em {num(H, 2)}{nb}m.")
    linhas = []
    for lado in LADOS:
        p = d[lado]
        nome = NOMES[lado]
        if p["confianca"] == "nao_vista":
            linhas.append(f"{nome}: não vista (desenhada a ≈{nb}{num(p['distancia'], 1)}{nb}m, a distância típica "
                          "das outras)")
            continue
        faixa = f", ±{round(p['incerteza_m'] * 100)}{nb}cm" if p.get("incerteza_m") else ""
        casas = 1 if p["confianca"] == "baixa" else 2
        rot = "medida" if p["categoria"] == "medida" else "inferida pelo formato da sala"
        linhas.append(f"{nome} a {num(p['distancia'], casas)}{nb}m do celular ({rot}, {CONF_TXT[p['confianca']]}{faixa})")
    texto = "Vistas do celular, com a frente para onde aponta o topo dele: " + "; ".join(
        x[:1].lower() + x[1:] for x in linhas) + "."
    if c.get("espelho_possivel"):
        texto += (" Esquerda e direita podem estar trocadas: numa posição só, o eco dá o ângulo com o comprimento do "
                  "celular, não o lado.")
    out.append(texto)
    out.append(f"O celular está {_onde_celular(c, d)}: {num(d['esquerda']['distancia'], 1)}{nb}m da esquerda, "
               f"{num(d['direita']['distancia'], 1)}{nb}m da direita, {num(d['fundo']['distancia'], 1)}{nb}m do fundo e "
               f"{num(d['frente']['distancia'], 1)}{nb}m da frente.")
    dentro = []
    objs = c.get("objetos") or []
    no_teto = [o for o in objs if o.get("no_teto")]
    soltos = [o for o in objs if not o.get("no_teto")]
    if soltos:
        dentro.append(f"{len(soltos)} {'eco' if len(soltos) == 1 else 'ecos'} de objeto mais perto que as paredes "
                      "(móveis, mochilas ou gente parada: o eco não diz o que é)")
    if no_teto:
        dentro.append(f"{len(no_teto)} no teto ou perto dele (luminária ou ventilador, provavelmente)")
    pes = c.get("pessoas") or []
    if pes:
        dentro.append(f"{len(pes)} {'ponto' if len(pes) == 1 else 'pontos'} com movimento: "
                      + _lista(_mov_txt(p) for p in pes[:4]))
    out.append(("Dentro da sala: " + "; ".join(dentro) + ".") if dentro else
               "Nenhum eco forte de objeto ou movimento mais perto que as paredes.")
    v = ctx.get("veredito") or {}
    conf = []
    if t["confianca"] in ACERTO_TETO:
        conf.append(f"o teto de {CONF_TXT[t['confianca']]} acertou {_pct(ACERTO_TETO[t['confianca']])} das vezes")
    usadas = sorted({x for x in confs if x in ACERTO_PAREDE}, key=ORDEM_CONF.index, reverse=True)
    conf += [f"paredes de {CONF_TXT[x]}, {_pct(ACERTO_PAREDE[x])}" for x in usadas]
    texto = ("Quanto confiar: em salas simuladas com áudio (acerto = até 5 cm do valor certo), " + "; ".join(conf)
             + ".")
    if v.get("veredito"):
        leitura = str(v.get("leitura") or "").strip().rstrip(".")
        texto += f" Veredito desta medição: {v['veredito']}." + (f" {leitura[:1].upper()}{leitura[1:]}." if leitura else "")
    p_acaso = (med.get("encaixe") or {}).get("p_acaso")
    if p_acaso is not None and p_acaso > 0.1:
        texto += (" No teste do acaso a sala inteira não se destacou de ecos sorteados: valem o teto e as paredes de "
                  "confiança alta ou média.")
    out.append(texto)
    passos = []
    if c.get("espelho_possivel"):
        passos.append("girar o celular ~90° no mesmo lugar e medir de novo (separa esquerda de direita)")
    if any(x in ("baixa", "nao_vista") for x in confs) or v.get("veredito") in ("ambíguo", "nenhum modelo explica bem"):
        passos.append("medir de um segundo ponto, a ~1 m deste (cada parede tem de mudar de distância do jeito certo, o "
                      "que separa parede de quina e eco de objeto)")
    passos.append("conferir uma parede com a trena (calibra a distância)")
    out.append("Para firmar: " + "; ".join(passos) + ".")
    return out


def _slug(texto, minusculas=True):
    """Trecho de caminho do banco e do #endereço da página: só letras ASCII, dígitos e hífen ("Escritório 2" →
    "escritorio-2")."""
    t = unicodedata.normalize("NFKD", str(texto))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = "".join(ch if ch.isascii() and ch.isalnum() else "-" for ch in (t.lower() if minusculas else t))
    return "-".join(x for x in t.split("-") if x) or "sala"


def registro_galeria(c, med, ctx=None):
    """O documento de uma sala para a galeria "Salas em 3D" (banco do artefato, coleção `salas`): a cena, os textos,
    a descrição, o OBJ (para copiar) e as condições. ctx: id, nome, origem, fonte ("real" ou "simulação"), disparos, poses,
    temperatura_c, c_m_s, volume, modo, veredito, versao."""
    ctx = ctx or {}
    cena_ = {k: v for k, v in c.items() if k not in ("obj", "textos")}
    quando = str(c.get("quando") or "")
    slug = _slug(ctx.get("nome") or c.get("titulo") or "sala")
    rid = _slug(ctx.get("id") or f"{quando.replace(':', '')[:15]}-{slug[:30]}", minusculas=False)
    v = ctx.get("veredito") or {}
    return {"id": rid, "nome": ctx.get("nome") or c.get("titulo") or "Sala", "quando": quando,
            "fonte": ctx.get("fonte", "real"), "origem": ctx.get("origem") or "medição com o celular",
            "cena": cena_, "textos": c.get("textos"), "descricao": descrever(c, med, ctx), "obj": c.get("obj"),
            "qualidade": {"veredito": v.get("veredito"), "leitura": v.get("leitura"),
                          "concordancia": v.get("concordancia"), "teto": c["teto"]["confianca"],
                          "paredes": {p["lado"]: p["confianca"] for p in c["paredes"]},
                          "p_acaso": (med.get("encaixe") or {}).get("p_acaso")},
            "condicoes": {k: ctx.get(k) for k in ("disparos", "poses", "temperatura_c", "c_m_s", "volume", "modo")
                          if ctx.get(k) is not None},
            "versao": ctx.get("versao")}


def resumo(c):
    """O essencial da cena para a resposta da capacidade."""
    S = c["sala"]
    return {"largura_m": S["largura"], "comprimento_m": S["comprimento"], "pe_direito_m": S["altura"],
            "paredes": {p["lado"]: {"distancia_m": p["distancia"], "confianca": p["confianca"]} for p in c["paredes"]},
            "pessoas": len(c["pessoas"]), "objetos": len(c["objetos"]),
            "espelho_possivel": c["espelho_possivel"], "titulo": c["textos"]["h1"]}
