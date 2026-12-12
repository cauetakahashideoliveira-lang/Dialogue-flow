"""Sonar da sala, várias posições (poses): junta os blocos de ecos medidos em lugares e orientações conhecidos num só
referencial e acha teto, paredes e objetos, cada um com as poses e os ecos que o sustentam. Só Python puro: roda igual
no celular e nos testes.

Referencial: o da 1ª pose. Origem no centro do celular da P1 sobre a mesa, +y = topo do celular na P1, +x = direita
dele (olhando a tela com o topo apontando para longe), z para cima (0 = tampo da mesa da P1); giro anti-horário visto
de cima, a partir do topo da P1. Topo de uma pose de giro g: t(g) = (−sen g, cos g); direita: (cos g, sen g).
Parede = plano vertical {q : n(α)·q = D}, com n(α) = (−sen α, cos α) apontando da origem para a parede.

Previsões numa pose p de giro g, com o teto h = H − z acima dela (ida e volta: r é metade do caminho):
- parede: eco direto em d = D − n·p, kappa = cos(α − g); quina teto-parede em R = √(d² + h²), kappa·d/R; o eco que
  vai e volta duas vezes nela (2d) e a parede com o duplo do teto;
- teto em h (kappa ≈ 0, vem de cima) e o eco duplo teto-mesa-teto em 2h;
- 2ª e 3ª ordem (quinas entre paredes, vai-e-volta entre opostas, com o teto) pelas fontes-imagem das paredes;
- refletor pontual Q: r = |Q − p|, kappa = (Q − p)·t(g)/r (Q na altura do celular: a altura não é medida).

Ordem: teto (consenso das poses), paredes como uma sala-caixa (a que mais ecos explica, cada eco com uma superfície
só), depois os refletores pontuais nos ecos que sobram. O teto vale se o alto-falante de cima favorece o eco ou se a
geometria decide: o eco fica na mesma distância em poses que nenhuma parede deixaria iguais. Se nenhum dos dois
decide, o candidato vira a ambiguidade "teto ou parede" e a próxima posição anda para separar (regressão S21). Uma pose só não separa esquerda de direita (kappa é um
cosseno): cada eco gera duas hipóteses, α = g ± arccos(kappa). Outra pose resolve quando as previsões das duas diferem
mais que `resolucao_m` e os ecos confirmam uma e negam a outra.

Categorias: "medida" só com os ecos que nenhuma outra superfície explica, de 2 poses ou mais (ou eco direto e quina
teto-parede na mesma pose) e com o lado resolvido; "inferida" quando a caixa precisa dela mas o apoio é fraco (uma pose,
eco dividido com outra parede, espelho aberto, ou completada pela caixa); "sem_cobertura" quando a direção da caixa
não tem eco nenhum (desenhada numa distância típica).
"""
import importlib.util
import json
import math

RESOLUCAO_M = 0.02     # separação mínima entre previsões para uma medição decidir entre hipóteses
SIGMA_ECO_MIN = 0.003  # m: incerteza mínima de um eco (mad·1,4826 abaixo disso não é real)
TOL_MIN = 0.015        # m: tolerância mínima de casamento (3σ combinado, nunca menos que isto)
TOL_MAX = 0.10         # m: eco muito disperso não casa com nada mais longe que isto
SIGMA_K = 0.15         # incerteza de um kappa confiável no ajuste fino
K_SEPARA = 0.7         # diferença de kappa prevista que um eco confiável separa (2 × TOL_K)
REP_SEMENTE = 0.6      # um eco só propõe hipótese se apareceu em pelo menos 60 % dos disparos
ALCANCE = (0.45, 8.5)  # m: faixa em que o eco.py procura ecos
DENTRO_M = 0.2         # toda pose fica pelo menos isto do lado de dentro de cada parede
CAIXA_GRAUS = 20.0     # paredes da caixa: paralelas ou perpendiculares à primeira, com esta folga
CAIXA_SIGMA = 3.0      # graus: no ajuste fino, quanto uma parede pode fugir da direção da caixa sem custo
D_TIPICA = 3.0         # m: onde desenhar uma parede sem cobertura quando não há outra referência
N_ANCORAS = 8          # hipóteses mais fortes que servem de âncora da caixa
N_POR_VAGA = 1         # hipóteses livres por direção da caixa (além de "nenhuma" e das votadas)
N_VOTADAS = 2          # paredes votadas com a direção exata da caixa: as de mais pontos e as mais perto
CIMA_DB_TETO = 1.0     # dB: o eco do teto chega mais forte no alto-falante de cima (média nas poses que o veem)
TETO_FAIXA = (1.2, 4.5)  # m acima da mesa da pose que propõe: a mesma faixa do geometria.achar_teto (S22)
MAX_OBJETOS = 12
PESO_TIPO = {"direto": 1.0, "quina teto": 0.8}
ORDEM_CONF = {"baixa": 1, "media": 2, "alta": 3}
PADRAO_INCERTEZA = {"xy_m": 0.01, "z_m": 0.01, "giro_graus": 3.0}
GRADE_M = (-1.0, -0.5, -0.25, 0.0, 0.25, 0.5, 1.0)
GIROS_GRADE = (90.0, -90.0)
EXPLORAR_M = (0.25, 0.5)  # m: passos para andar de lado quando nada ficou ambíguo e a sala não está determinada
MAX_POSES_EXPLORAR = 5    # andar para explorar a sala até esta posição (P5); depois, só para separar ambiguidades
PASSO_PAREDE_GRAUS = 1.0  # direções de parede testadas contra um candidato a teto (teto ou parede?)
PASSOS_TETO = ((0.25, 0.0), (-0.25, 0.0), (0.0, 0.25), (0.0, -0.25), (0.5, 0.0), (-0.5, 0.0), (0.0, 0.5), (0.0, -0.5))
REFERENCIAL = ("o da 1ª pose: origem no centro do celular da P1 sobre a mesa, +y = topo do celular na P1, +x = "
               "direita dele, z para cima (0 = tampo da mesa da P1), giro anti-horário visto de cima; metros e graus")
LADOS = ((0.0, "frente"), (90.0, "esquerda"), (180.0, "fundo"), (-90.0, "direita"))


def _irmao(nome):
    """Um módulo desta pasta (geometria.py), carregado pelo caminho como fazem os outros da capacidade."""
    base = __file__.replace("\\", "/").rsplit("/", 1)[-1]
    pasta = __file__[: len(__file__) - len(base)]
    spec = importlib.util.spec_from_file_location(f"cap_sala_{nome}_poses", pasta + nome + ".py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


G = _irmao("geometria")
TOL_K = G.TOL_K


# --------------------------------------------------------------------------- números e ângulos
def _num(v, padrao=0.0):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return padrao
    return v if math.isfinite(v) else padrao


def _ang(graus):
    """Ângulo em graus no intervalo (−180, 180]."""
    a = (graus + 180.0) % 360.0 - 180.0
    return 180.0 if a <= -180.0 else a


def _txt(v, casas=2):
    """Número em português: 2,06."""
    return f"{v:.{casas}f}".replace(".", ",")


def _cm(m):
    return f"{abs(m) * 100:.0f} cm" if abs(m) < 1 else f"{_txt(abs(m), 2).rstrip('0').rstrip(',')} m"


def _lado(alfa_graus):
    """frente, esquerda, fundo ou direita em relação à P1 (a direção mais perto da normal)."""
    return min(LADOS, key=lambda x: abs(_ang(alfa_graus - x[0])))[1]


def _primeiro(v, x):
    """Primeira posição de v (ordenada) com valor >= x."""
    lo, hi = 0, len(v)
    while lo < hi:
        m = (lo + hi) // 2
        if v[m] < x:
            lo = m + 1
        else:
            hi = m
    return lo


# --------------------------------------------------------------------------- poses
def pose_normal(p, padrao_id="P1"):
    """{id, x, y, z, giro_graus, incerteza:{xy_m, z_m, giro_graus}, fonte} com os padrões: origem, giro 0, incerteza
    {0,01 m, 0,01 m, 3°} e fonte "marca manual". Aceita só o id (texto). Fonte que não é marca manual (IMU,
    rastreamento visual) fica como veio: é assistência e aparece em `assistencia`."""
    if isinstance(p, str):
        p = {"id": p}
    p = p if isinstance(p, dict) else {}
    inc = dict(PADRAO_INCERTEZA)
    for k, v in (p.get("incerteza") or {}).items():
        if k in inc and v is not None:
            inc[k] = abs(_num(v, inc[k]))
    fonte = str(p.get("fonte") or "marca manual").strip()
    if fonte.lower() == "imu":
        fonte = "IMU"
    elif fonte.lower() in ("marca manual", "manual", "marca"):
        fonte = "marca manual"
    giro = p.get("giro_graus", p.get("giro"))
    return {"id": str(p.get("id") or padrao_id), "x": _num(p.get("x")), "y": _num(p.get("y")), "z": _num(p.get("z")),
            "giro_graus": _ang(_num(giro)), "incerteza": inc, "fonte": fonte}


def _no_referencial(poses):
    """Leva as poses para o referencial da 1ª, se ela não estiver na origem com giro 0. Devolve (poses, mudou)."""
    if not poses:
        return poses, False
    p1 = poses[0]
    if p1["x"] == 0 and p1["y"] == 0 and p1["z"] == 0 and p1["giro_graus"] == 0:
        return poses, False
    g = math.radians(p1["giro_graus"])
    c, s = math.cos(g), math.sin(g)
    out = []
    for p in poses:
        dx, dy = p["x"] - p1["x"], p["y"] - p1["y"]
        out.append({**p, "x": round(dx * c + dy * s, 6), "y": round(-dx * s + dy * c, 6),
                    "z": round(p["z"] - p1["z"], 6), "giro_graus": _ang(p["giro_graus"] - p1["giro_graus"])})
    return out, True


def _ecos(ecos):
    """Ecos fundidos com os campos que o ajuste usa: r, kappa (None = sem direção), confiável, nível, repetição e σ."""
    out = []
    for i, e in enumerate(ecos or []):
        if not isinstance(e, dict):
            continue
        r = _num(e.get("r"), None)
        if r is None or r <= 0:
            continue
        k = e.get("kappa")
        k = None if k is None or _num(k, None) is None else max(-1.0, min(1.0, float(k)))
        n = int(_num(e.get("n"), 0))
        apoio = e.get("apoio")
        rep = min(1.0, max(0.0, _num(apoio, n) / n)) if n > 0 and apoio is not None else 1.0
        out.append({"i": i, "r": r, "k": k, "conf": bool(e.get("confiavel")) and k is not None,
                    "nivel": _num(e.get("nivel"), -30.0), "apoio": apoio, "rep": rep,
                    "sig": max(SIGMA_ECO_MIN, 1.4826 * abs(_num(e.get("mad_m"), 0.0))), "cima_db": e.get("cima_db")})
    out.sort(key=lambda e: (e["r"], e["i"]))
    for pos, e in enumerate(out):
        e["pos"] = pos
    return out


def _contexto(poses, blocos):
    ps, E = [], []
    for p, b in zip(poses, blocos):
        g = math.radians(p["giro_graus"])
        ps.append({"id": p["id"], "x": p["x"], "y": p["y"], "z": p["z"], "g": g, "tx": -math.sin(g),
                   "ty": math.cos(g), "sxy": p["incerteza"]["xy_m"], "sz": p["incerteza"]["z_m"],
                   "sg": math.radians(p["incerteza"]["giro_graus"]), "h": None, "sh": p["incerteza"]["z_m"]})
        E.append(_ecos(b.get("ecos")))
    niveis = sorted(e["nivel"] for lst in E for e in lst) or [0.0]
    piso = niveis[max(0, int(len(niveis) * 0.2) - 1)]  # como geometria._piso, com os ecos de todas as poses
    for lst in E:
        for e in lst:
            e["w"] = max(0.2, min(1.0, (e["nivel"] - piso + 2.0) / 12.0)) * e["rep"]
    return {"ps": ps, "E": E, "rs": [[e["r"] for e in lst] for lst in E], "H": None, "sH": 0.0}


# --------------------------------------------------------------------------- casar previsões e ecos
def _tol(e, sig):
    return min(TOL_MAX, max(TOL_MIN, 3.0 * math.hypot(e["sig"], sig)))


def _casar(ctx, j, r, k, sig, dk, bloq, extra=None):
    """O eco da pose j mais perto de r dentro da tolerância (3σ do eco e da previsão, mínimo TOL_MIN) e com kappa
    compatível: só eco confiável veta pela direção. bloq: ecos já usados; extra: usados que ainda valem aqui."""
    rs, E = ctx["rs"][j], ctx["E"][j]
    q = _primeiro(rs, r - TOL_MAX)
    melhor, md = None, 0.0
    while q < len(rs) and rs[q] <= r + TOL_MAX:
        e = E[q]
        q += 1
        if (j, e["pos"]) in bloq and not (extra and (j, e["pos"]) in extra):
            continue
        dr = abs(e["r"] - r)
        if dr > _tol(e, sig):
            continue
        if k is not None and e["conf"] and abs(e["k"] - k) > TOL_K + 3.0 * dk:
            continue
        if melhor is None or dr < md:
            melhor, md = e, dr
    return melhor


def _prever_parede(alfa, D):
    """Previsões de uma parede (α em rad) numa pose: [(tipo, r, kappa, σ, |∂kappa/∂giro|·σ_giro)], ou None se a pose
    ficar do lado de fora (ou em cima) da parede."""
    s, c = math.sin(alfa), math.cos(alfa)

    def prever(p):
        d = D - (-s * p["x"] + c * p["y"])
        if d < DENTRO_M:
            return None
        kw, sw = math.cos(alfa - p["g"]), abs(math.sin(alfa - p["g"])) * p["sg"]
        out = [("direto", d, kw, p["sxy"], sw)]
        h = p["h"]
        if h:
            R = math.hypot(d, h)
            out.append(("quina teto", R, kw * d / R, math.hypot(d / R * p["sxy"], h / R * p["sh"]), sw * d / R))
        return out
    return prever


def _prever_ponto(X, Y):
    """Previsão de um refletor pontual (na altura do celular) numa pose."""
    def prever(p):
        dx, dy = X - p["x"], Y - p["y"]
        r = math.hypot(dx, dy)
        if r < 0.1:
            return None
        dk = abs(dx * p["ty"] - dy * p["tx"]) / r * p["sg"]
        return [("direto", r, (dx * p["tx"] + dy * p["ty"]) / r, p["sxy"], dk)]
    return prever


def _prever(forma, x):
    return _prever_parede(*x) if forma == "parede" else _prever_ponto(*x)


def _apoio(ctx, prever, bloq, extra=None):
    """Casa as previsões de uma hipótese com os ecos de todas as poses. Devolve (pontos, [(j, tipo, pos, r, kappa)])
    ou None se a hipótese for impossível em alguma pose."""
    pontos, apoio = 0.0, []
    for j, p in enumerate(ctx["ps"]):
        prev = prever(p)
        if prev is None:
            return None
        for tipo, r, k, sig, dk in prev:
            if not ALCANCE[0] <= r <= ALCANCE[1]:
                continue
            e = _casar(ctx, j, r, k, sig, dk, bloq, extra)
            if e is None:
                continue
            pontos += e["w"] * (1.0 if e["conf"] and k is not None else 0.6) * PESO_TIPO[tipo]
            apoio.append((j, tipo, e["pos"], r, k))
    return pontos, apoio


# --------------------------------------------------------------------------- mínimos quadrados
def _residuos(ctx, forma, x, apoio, prior=None):
    """Resíduos normalizados: distância (σ do eco e da pose), o kappa nos ecos confiáveis e, com `prior` (α, σ), a
    direção que a caixa espera para a parede."""
    prever = _prever(forma, x)
    out, cache = [], {}
    for j, tipo, pos, _, _ in apoio:
        if j not in cache:
            cache[j] = prever(ctx["ps"][j])
        e = ctx["E"][j][pos]
        prev = cache[j]
        alvo = next((t for t in prev if t[0] == tipo), None) if prev else None
        if alvo is None:
            out.append(1e3)
            if e["conf"]:
                out.append(1e3)
            continue
        _, r, k, sig, dk = alvo
        out.append((e["r"] - r) / math.hypot(e["sig"], sig))
        if e["conf"]:
            out.append((e["k"] - k) / math.hypot(SIGMA_K, dk))
    if prior is not None:
        out.append(math.radians(_ang(math.degrees(x[0] - prior[0]))) / prior[1])
    return out


def _mq(ctx, forma, x0, apoio, iteracoes=15, prior=None):
    """Levenberg-Marquardt com derivadas numéricas nos 2 parâmetros da hipótese: (α, D) da parede ou (x, y) do ponto.
    Devolve (x, covariância 2×2 ou None)."""
    def f(x):
        return _residuos(ctx, forma, x, apoio, prior)

    def jac(x, r):
        cols = []
        for q in range(2):
            xp = list(x)
            xp[q] += 1e-6
            cols.append([(a - b) / 1e-6 for a, b in zip(f(xp), r)])
        return cols

    def normal(x, r):
        J0, J1 = jac(x, r)
        return (sum(v * v for v in J0), sum(u * v for u, v in zip(J0, J1)), sum(v * v for v in J1),
                sum(u * v for u, v in zip(J0, r)), sum(u * v for u, v in zip(J1, r)))

    x = list(x0)
    r = f(x)
    custo = sum(v * v for v in r)
    lam = 1e-3
    for _ in range(iteracoes):
        a, b, c, g0, g1 = normal(x, r)
        passo = None
        while lam < 1e8:
            A, C = a * (1 + lam) + 1e-12, c * (1 + lam) + 1e-12
            det = A * C - b * b
            if det > 0:
                d0, d1 = -(C * g0 - b * g1) / det, -(A * g1 - b * g0) / det
                xn = [x[0] + d0, x[1] + d1]
                rn = f(xn)
                cn = sum(v * v for v in rn)
                if cn < custo:
                    passo = (d0, d1)
                    x, r, custo = xn, rn, cn
                    lam = max(lam / 10, 1e-9)
                    break
            lam *= 10
        if passo is None or (abs(passo[0]) < 1e-10 and abs(passo[1]) < 1e-10):
            break
    a, b, c, _, _ = normal(x, r)
    det = a * c - b * b
    cov = [[c / det, -b / det], [-b / det, a / det]] if det > 1e-18 * max(1.0, a * c) else None
    return x, cov


def _refinar(ctx, forma, x, res, bloq, extra=None):
    """Ajuste fino com os ecos que sustentam; casa de novo e repete enquanto o apoio mudar."""
    hip = {"forma": forma, "x": list(x), "pontos": res[0], "apoio": res[1], "cov": None}
    for _ in range(4):
        x2, cov = _mq(ctx, forma, hip["x"], hip["apoio"])
        res2 = _apoio(ctx, _prever(forma, x2), bloq, extra)
        if res2 is None or res2[0] < hip["pontos"] - 1e-9:
            if hip["cov"] is None:
                hip["cov"] = _mq(ctx, forma, hip["x"], hip["apoio"], iteracoes=0)[1]
            break
        mesmo = [a[:3] for a in res2[1]] == [a[:3] for a in hip["apoio"]]
        hip.update(x=x2, pontos=res2[0], apoio=res2[1], cov=cov)
        if mesmo:
            break
    if forma == "parede":
        hip["x"][0] = math.radians(_ang(math.degrees(hip["x"][0])))
    return hip


def _sigmas(hip):
    cov = hip.get("cov")
    if not cov:
        return 1.0, 1.0
    return math.sqrt(max(0.0, cov[0][0])), math.sqrt(max(0.0, cov[1][1]))


# --------------------------------------------------------------------------- teto
def _de_cima(e):
    """O eco pode ter vindo de cima: cima_db ausente ou de pelo menos CIMA_DB_TETO."""
    return not isinstance(e["cima_db"], (int, float)) or e["cima_db"] >= CIMA_DB_TETO


def _paredes_compativeis(ctx, sup):
    """Direções α (graus, de PASSO_PAREDE_GRAUS em PASSO_PAREDE_GRAUS) de uma parede vertical que, sozinha, explicaria
    os ecos `sup` [(pose, eco)] de um candidato a teto: a mesma D = r + n(α)·p em todas as poses (dentro de 3σ do eco e
    da pose, nunca menos que TOL_MIN) e o kappa dos ecos confiáveis. O teto fica na mesma distância em qualquer lugar da
    mesa; uma parede só fica quando o celular anda ao longo dela. Vazio: nenhuma parede faz isso, e o eco vem de cima."""
    out = []
    for i in range(int(round(360.0 / PASSO_PAREDE_GRAUS))):
        a = math.radians(-180.0 + i * PASSO_PAREDE_GRAUS)
        s, c = math.sin(a), math.cos(a)
        Ds, ok = [], True
        for k, e in sup:
            p = ctx["ps"][k]
            if e["conf"] and abs(math.cos(a - p["g"]) - e["k"]) > TOL_K + 3.0 * abs(math.sin(a - p["g"])) * p["sg"]:
                ok = False
                break
            Ds.append((e["r"] + (-s * p["x"] + c * p["y"]), math.hypot(e["sig"], p["sxy"])))
        if ok and all(abs(Ds[u][0] - Ds[v][0]) <= max(TOL_MIN, 3.0 * math.hypot(Ds[u][1], Ds[v][1]))
                      for u in range(len(Ds)) for v in range(u + 1, len(Ds))):
            out.append(round(math.degrees(a), 3))
    return out


def _intervalos(angs, passo=PASSO_PAREDE_GRAUS):
    """[α em graus] → [[início, fim], ...] contínuos, em graus; o que atravessa ±180° fica num intervalo só (o fim
    passa de 180) e o círculo inteiro vira [[-180, 180]]."""
    angs = sorted(angs)
    if not angs:
        return []
    if len(angs) >= int(round(360.0 / passo)):
        return [[-180.0, 180.0]]
    blocos = [[angs[0], angs[0]]]
    for a in angs[1:]:
        if a - blocos[-1][1] <= 1.5 * passo:
            blocos[-1][1] = a
        else:
            blocos.append([a, a])
    if len(blocos) > 1 and blocos[0][0] <= -180.0 + 0.5 * passo and blocos[-1][1] >= 180.0 - 1.5 * passo:
        primeiro = blocos.pop(0)
        blocos[-1][1] = primeiro[1] + 360.0
    return [[round(lo, 1), round(hi, 1)] for lo, hi in blocos]


def _lados_de(intervalos):
    """Os lados da P1 (frente, esquerda, fundo, direita) a até 45° de alguma direção dos intervalos."""
    out = []
    for centro, nome in LADOS:
        for lo, hi in intervalos:
            dentro = any(lo <= centro + v <= hi for v in (-360.0, 0.0, 360.0))
            if dentro or min(abs(_ang(centro - lo)), abs(_ang(centro - hi))) <= 45.0:
                out.append(nome)
                break
    return out


def _lados_txt(lados):
    """["frente", "fundo"] → "da frente ou de trás"; os quatro → "de qualquer lado"."""
    if len(lados) >= 4:
        return "de qualquer lado"
    nomes = {"frente": "da frente", "fundo": "de trás", "esquerda": "da esquerda", "direita": "da direita"}
    return " ou ".join(nomes[x] for x in lados) or "de lado nenhum"


def _teto(ctx, blocos):
    """Teto no referencial da P1 (H acima da mesa da P1) pelo consenso das poses: cada pose propõe um (o do bloco ou o
    de geometria.achar_teto, e cada par de ecos vindos de cima em h e 2h) e vale o H que mais poses confirmam com um
    eco quase sem kappa em H − z (e o duplo em 2(H − z)). Um H que outras poses negam (nenhum eco onde ele devia
    estar) não entra. O eco precisa vir de cima: o alto-falante de cima o favorece (CIMA_DB_TETO) ou a geometria
    decide, porque nenhuma parede ficaria na mesma distância em todas as poses que o veem. Sem nenhum dos dois, o melhor
    candidato que nenhuma pose nega fica em ctx["teto_pendente"] (a ambiguidade teto ou parede, regressão S21)."""
    cands = []
    for j, b in enumerate(blocos):
        p, E = ctx["ps"][j], ctx["E"][j]
        t = b.get("teto")
        if not (isinstance(t, dict) and _num(t.get("r"), 0.0) > 0):
            t = G.achar_teto([{"r": e["r"], "kappa": e["k"], "nivel": e["nivel"], "confiavel": e["conf"],
                               "cima_db": e["cima_db"]} for e in E])
        if t:
            cands.append((round(float(t["r"]) + p["z"], 6), ORDEM_CONF.get(t.get("confianca") or "baixa", 0), j))
        # Teto e duplo na mesma pose (eco em h e outro em 2h, os dois vindos de cima) também propõem um H: com muito
        # eco espúrio o achar_teto de cada pose pode escolher errado em todas, e o certo nem entraria na disputa.
        for e in E:
            if e["r"] < 0.3 or not _de_cima(e):
                continue
            e2 = _casar(ctx, j, 2 * e["r"], 0.0, 2 * p["sz"], 0.0, {(j, e["pos"])})
            if e2 is not None and _de_cima(e2):
                cands.append((round(e["r"] + p["z"], 6), 0, j))
    melhor, pendente = None, None
    ctx["teto_pendente"] = None
    # um teto a 0,4 m da mesa é um objeto perto (S22): fora da faixa do achar_teto, nenhum par teto-duplo propõe
    cands = [c for c in cands if TETO_FAIXA[0] <= c[0] - ctx["ps"][c[2]]["z"] <= TETO_FAIXA[1]]
    for H, oc, j in sorted(cands):
        sup, duplos, contra = [], [], 0
        for k, q in enumerate(ctx["ps"]):
            h = H - q["z"]
            if h < 0.3:
                continue
            e = _casar(ctx, k, h, 0.0, q["sz"], 0.0, set())
            if e is None:
                contra += ALCANCE[0] <= h <= ALCANCE[1]
                continue
            sup.append((k, e))
            e2 = _casar(ctx, k, 2 * h, 0.0, 2 * q["sz"], 0.0, {(k, e["pos"])})
            if e2 is not None:
                duplos.append((k, e2))
        if len(sup) < contra or (len(sup) == contra and not duplos):
            continue
        chave = (sum(e["w"] for _, e in sup) + 0.5 * sum(e["w"] for _, e in duplos), oc, -H)
        cimas = [e["cima_db"] for _, e in sup if isinstance(e["cima_db"], (int, float))]
        cima = sum(cimas) / len(cimas) if cimas else None
        geometria = None
        if cima is not None and cima < CIMA_DB_TETO:
            # não vem mais forte pelo alto-falante de cima: pode ser parede de lado (kappa ≈ 0 também). Vale se as
            # poses decidem: todas as que o alcançam o veem na mesma distância (uma que não vê pode estar vendo outra
            # superfície por coincidência) e nenhuma parede sozinha fica assim. Senão, fica pendente
            if contra:
                continue
            angs = _paredes_compativeis(ctx, sup)
            if angs:
                if pendente is None or chave > pendente[0]:
                    pendente = (chave, sup, angs, cima)
                continue
            geometria = cima
        if melhor is None or chave > melhor[0]:
            melhor = (chave, sup, duplos, max(oc, *(c[1] for c in cands if abs(c[0] - H) <= 0.03)), geometria)
    acima = None
    if melhor is not None and melhor[4] is None and pendente is not None:
        # um eco de cima mais longe que um candidato ainda não decidido pode ser a quina dele com uma parede
        # (R = √(d² + h²) > h; a do fundo não muda andando de lado): só vale depois que o mais baixo cair
        Hm, Hp = _media_teto(ctx, melhor[1])[0], _media_teto(ctx, pendente[1])[0]
        if Hp < Hm - 0.05:
            acima, melhor = (Hm, [k for k, _ in melhor[1]]), None
    if melhor is None:
        if pendente is not None:
            _, sup, angs, cima = pendente
            H, sH = _media_teto(ctx, sup)
            ctx["teto_pendente"] = {"H": H, "sH": sH, "sup": sup, "angulos": angs, "cima_db": cima, "acima": acima}
        return None, set()
    _, sup, duplos, oc, geometria = melhor
    H, sH = _media_teto(ctx, sup)
    if (len(sup) >= 2 and duplos) or oc == 3:
        conf = "alta"
    elif len(sup) >= 2 or duplos or oc == 2:
        conf = "media"
    else:
        conf = "baixa"
    usados = {(k, e["pos"]) for k, e in sup} | {(k, e["pos"]) for k, e in duplos}
    sust = sorted([(k, e, "teto") for k, e in sup] + [(k, e, "duplo") for k, e in duplos],
                  key=lambda x: (x[0], x[1]["r"]))
    return {"H": H, "sH": sH, "confianca": conf, "sust": sust, "geometria": geometria}, usados


def _media_teto(ctx, sup):
    """H (acima da mesa da P1) e σ pela média ponderada dos ecos do teto nas poses."""
    pesos = [1.0 / (e["sig"] ** 2 + ctx["ps"][k]["sz"] ** 2) for k, e in sup]
    H = sum(w * (e["r"] + ctx["ps"][k]["z"]) for w, (k, e) in zip(pesos, sup)) / sum(pesos)
    return H, 1.0 / math.sqrt(sum(pesos))


# --------------------------------------------------------------------------- hipóteses
def _solucoes(delta, v, folga):
    """Ângulos a com n(a)·delta = v, n(a) = (−sen a, cos a). Quase tangente (|v| passa |delta| por até `folga`) vira
    a solução única do encosto."""
    m = math.hypot(delta[0], delta[1])
    if m < 1e-9:
        return []
    th = math.atan2(-delta[0], delta[1])
    c = v / m
    if abs(c) <= 1.0:
        a = math.acos(c)
        return [th + a, th - a] if a > 1e-9 else [th]
    if abs(c) <= 1.0 + folga / m:
        return [th if c > 0 else th + math.pi]
    return []


def _obs_parede(e, p):
    """O que um eco diz de uma parede: [(tipo, d, f)], d = distância da pose à parede e f = kappa da parede / kappa do
    eco (1 no eco direto, R/d na quina teto-parede)."""
    out = []
    if e["r"] >= G.R_MIN_PAREDE:
        out.append(("direto", e["r"], 1.0))
    h = p["h"]
    if h and e["r"] > h + 0.25:
        d = math.sqrt(e["r"] ** 2 - h * h)
        if d >= G.R_MIN_PAREDE and (e["k"] is None or abs(e["k"] * e["r"] / d) <= 1.15):
            out.append(("quina teto", d, e["r"] / d))
    return out


def _candidatos(ctx, forma, j, d, bloq):
    """Ângulos em que a hipótese de uma semente (pose j, distância d) também passa por um eco de outra pose."""
    p = ctx["ps"][j]
    out = []
    for k, q in enumerate(ctx["ps"]):
        if k == j:
            continue
        delta = (p["x"] - q["x"], p["y"] - q["y"])
        m = math.hypot(delta[0], delta[1])
        for e in ctx["E"][k]:
            if (k, e["pos"]) in bloq:
                continue
            obs = _obs_parede(e, q) if forma == "parede" else [("direto", e["r"], 1.0)]
            for _, d2, f2 in obs:
                tol = _tol(e, q["sxy"])
                if m < 0.005:  # mesmo lugar, outro giro: a distância não muda e só o kappa dá o ângulo
                    if abs(d2 - d) <= tol and e["conf"]:
                        a = math.acos(max(-1.0, min(1.0, e["k"] * f2)))
                        out += [q["g"] + a, q["g"] - a]
                elif forma == "parede":
                    out += _solucoes(delta, d2 - d, tol)
                else:
                    out += _solucoes(delta, (d2 * d2 - m * m - d * d) / (2 * d), tol * d2 / d)
    return out


def _sementes(ctx, forma, bloq):
    """Hipóteses de cada eco confiável e repetível: as duas do espelho (α = g ± arccos kappa) e, em cada lado, o
    ângulo (dentro da folga do kappa) que mais poses explicam; depois o ajuste fino."""
    brutas = []
    for j, p in enumerate(ctx["ps"]):
        for e in ctx["E"][j]:
            if (j, e["pos"]) in bloq or not e["conf"] or e["rep"] < REP_SEMENTE:
                continue
            if forma == "parede":
                obs = _obs_parede(e, p)
            else:
                obs = [("direto", e["r"], 1.0)] if ALCANCE[0] <= e["r"] <= ALCANCE[1] else []
            for _, d, f in obs:
                lo = math.acos(max(-1.0, min(1.0, (e["k"] + TOL_K) * f)))
                hi = math.acos(max(-1.0, min(1.0, (e["k"] - TOL_K) * f)))
                phi0 = math.acos(max(-1.0, min(1.0, e["k"] * f)))
                cands = _candidatos(ctx, forma, j, d, bloq)
                for lado in (-1, 1):
                    angs = {round(phi0, 6)}
                    for a in cands:
                        phi = _ang(math.degrees(a - p["g"]))
                        if (lado < 0) != (phi < 0) and abs(phi) > 1.0 and abs(phi) < 179.0:
                            continue
                        phi = math.radians(abs(phi))
                        if lo - 1e-9 <= phi <= hi + 1e-9:
                            angs.add(round(phi, 6))
                    melhor = None
                    for phi in sorted(angs):
                        a = p["g"] + lado * phi
                        if forma == "parede":
                            x = (a, d + (-math.sin(a) * p["x"] + math.cos(a) * p["y"]))
                        else:
                            x = (p["x"] - d * math.sin(a), p["y"] + d * math.cos(a))
                        res = _apoio(ctx, _prever(forma, x), bloq)
                        if res is None:
                            continue
                        chave = (round(res[0], 9), -abs(phi - phi0))
                        if melhor is None or chave > melhor[0]:
                            melhor = (chave, x, res)
                    if melhor:
                        brutas.append((melhor[0][0], j, e["pos"], lado, melhor[1], melhor[2]))
    # a mesma hipótese vinda de sementes diferentes: fica a de mais pontos (só essas vão para o ajuste fino)
    brutas.sort(key=lambda b: (-b[0], b[1], b[2], b[3]))
    unicas = []
    for b in brutas:
        if not any(_perto_hip(forma, b[4], u[4], 3.0, 0.04) for u in unicas):
            unicas.append(b)
    hips = [_refinar(ctx, forma, b[4], b[5], bloq) for b in unicas]
    hips.sort(key=_chave)
    out = []
    for h in hips:
        if not any(_perto_hip(forma, h["x"], u["x"], 2.0, 0.02) for u in out):
            out.append(h)
    return out


def _perto_hip(forma, a, b, graus, metros):
    if forma == "parede":
        return abs(_ang(math.degrees(a[0] - b[0]))) <= graus and abs(a[1] - b[1]) <= metros
    return math.hypot(a[0] - b[0], a[1] - b[1]) <= 1.5 * metros


def _chave(h):
    return (-round(h["pontos"], 9), -len({a[0] for a in h["apoio"]}), round(h["x"][0], 9), round(h["x"][1], 9))


def _poses_de(h):
    return sorted({a[0] for a in h["apoio"]})


# --------------------------------------------------------------------------- paredes
def _aceitavel(ctx, h):
    """Sustenta uma parede: eco direto e quina teto-parede na mesma pose, ou duas poses com alguma quina, ou três
    poses. A quina teto-parede é o que um ponto (móvel, objeto) não faz; sem teto, só três poses."""
    pd = {a[0] for a in h["apoio"] if a[1] == "direto"}
    pc = {a[0] for a in h["apoio"] if a[1] == "quina teto"}
    n = len(pd | pc)
    if ctx["H"] is None:
        return n >= 3
    return bool(pd & pc) or (n >= 2 and pc) or n >= 3


def _sustenta(ctx, apoio, mix):
    """Uma parede se sustenta dentro da caixa: pelo critério de _aceitavel, por um eco direto que se repete com direção
    confiável, ou por um eco direto e mais um eco de ordem maior que só existe com ela (a quina com outra parede da
    caixa, o vai-e-volta). No celular de verdade a quina teto-parede some em várias direções (diretividade): a parede
    fica pela caixa, e a categoria (medida ou inferida) diz quanto ela vale."""
    if _aceitavel(ctx, {"apoio": apoio}):
        return True
    diretos = [ctx["E"][j][pos] for j, t, pos, _, _ in apoio if t == "direto"]
    return any(e["conf"] and e["rep"] >= 0.8 for e in diretos) or (bool(diretos) and len(mix) >= 1)


def _previsoes(paredes, p, completo=False):
    """Ecos que um conjunto de paredes e o teto produzem numa pose: [(peso, parede, tipo, r, kappa, σ, dk, paredes
    envolvidas)], ou None se a pose ficar fora de alguma parede. 1ª ordem (direto e quina teto-parede), o eco que vai e
    volta duas vezes na mesma parede (2d, pela mesa e o celular) e a parede com o duplo do teto; pelas fontes-imagem, a
    quina entre duas paredes e o vai-e-volta entre opostas (ordem 2) e os mesmos com o teto (ordem 3), com os pesos de
    geometria.prever; `completo` soma as de três paredes."""
    out, planos = [], []
    h = p["h"]
    for w, (alfa, D, peso) in enumerate(paredes):
        prev = _prever_parede(alfa, D)(p)
        if prev is None:
            return None
        so = (w,)
        for tipo, r, k, sig, dk in prev:
            out.append((PESO_TIPO[tipo] * peso, w, tipo, r, k, sig, dk, so))
        d, kw = prev[0][1], prev[0][2]
        out.append((0.3, w, "parede dupla", 2 * d, kw, math.hypot(2 * p["sxy"], 0.01), p["sg"], so))
        if h:
            L = math.hypot(d, 2 * h)
            out.append((0.3, w, "parede e duplo", L, kw * d / L, math.hypot(p["sxy"], 0.01), p["sg"], so))
        planos.append((-math.sin(alfa), math.cos(alfa), D))
    for img, n, ws in _imagens(planos, (p["x"], p["y"]), 3 if completo else 2):
        if n < 2:
            continue
        dx, dy = img[0] - p["x"], img[1] - p["y"]
        Lh = math.hypot(dx, dy)
        for nv in range(4 - n):
            if nv and not h:
                continue
            L = math.hypot(Lh, 2 * nv * h) if nv else Lh
            if L < 1e-9:
                continue
            peso = (0.6 if nv == 0 else 0.5) if n == 2 else 0.3
            out.append((peso, -1, f"ordem {n + nv}", L / 2, (dx * p["tx"] + dy * p["ty"]) / L,
                        math.hypot(p["sxy"], 0.005 * (n + nv)), p["sg"], tuple(sorted(ws))))
    return out


def _atribuir(ctx, paredes, bloq, completo=False):
    """Casa as previsões das paredes (e do teto, já em bloq) com os ecos de cada pose, da mais forte para a mais
    fraca, cada eco com uma previsão só (regressão S10). paredes: [(α, D, peso)]. Devolve (pontos, apoio de 1ª ordem
    de cada parede [(j, tipo, pos, r, kappa)], ecos usados, quantos de ordem maior, ecos de ordem maior em que cada
    parede entra [(j, pos)]) ou None se alguma pose ficar fora da caixa."""
    pontos, por, usados, altas = 0.0, [[] for _ in paredes], set(bloq), 0
    mix = [[] for _ in paredes]
    for j, p in enumerate(ctx["ps"]):
        prevs = _previsoes(paredes, p, completo)
        if prevs is None:
            return None
        for peso, w, tipo, r, k, sig, dk, ws in sorted(prevs, key=lambda x: (-x[0], x[3], x[1])):
            if not ALCANCE[0] <= r <= ALCANCE[1]:
                continue
            e = _casar(ctx, j, r, k, sig, dk, usados)
            if e is None:
                continue
            usados.add((j, e["pos"]))
            pontos += peso * e["w"] * (1.0 if e["conf"] and k is not None else 0.6)
            if tipo in PESO_TIPO:
                por[w].append((j, tipo, e["pos"], r, k))
            else:
                altas += 1
                for q in ws:
                    mix[q].append((j, e["pos"]))
    return pontos, por, usados, altas, mix


def _vaga(ctx, alfa, bloq):
    """Paredes possíveis com a direção fixa `alfa` (a de uma vaga da caixa): cada eco de cada pose propõe a distância
    em que a parede estaria (eco direto ou quina teto-parede, com o kappa compatível); valem as que têm algum eco
    direto, da de mais pontos para a de menos. Acha a parede da caixa quando a hipótese livre dela se perdeu num ângulo
    errado (um eco que faltou numa pose e outro que caiu no lugar) ou nem nasceu (eco direto sem direção confiável)."""
    s, c = math.sin(alfa), math.cos(alfa)
    Ds = set()
    for j, p in enumerate(ctx["ps"]):
        base = -s * p["x"] + c * p["y"]
        kw, dk = math.cos(alfa - p["g"]), abs(math.sin(alfa - p["g"])) * p["sg"]
        for e in ctx["E"][j]:
            if (j, e["pos"]) in bloq:
                continue
            for _, d, f in _obs_parede(e, p):
                if not (e["conf"] and abs(e["k"] - kw / f) > TOL_K + 3.0 * dk / f):
                    Ds.add(round(d + base, 3))
    cands = []
    for D in sorted(Ds):
        res = _apoio(ctx, _prever_parede(alfa, D), bloq)
        if res is not None and any(a[1] == "direto" for a in res[1]):
            cands.append({"forma": "parede", "x": [alfa, D], "pontos": res[0], "apoio": res[1], "cov": None})
    return sorted(cands, key=_chave)


def _escolhidas(cands):
    """Das votadas, as N_VOTADAS de mais pontos e as N_VOTADAS mais perto: o eco direto de uma parede chega antes das
    quinas que ela forma (√(d1² + d2²) > d1), que sozinhas somam mais pontos mas são fantasmas."""
    out, perto = [], []
    for h in cands:
        if len(out) < N_VOTADAS and not any(abs(h["x"][1] - u["x"][1]) <= 0.04 for u in out):
            out.append(h)
    for h in sorted(cands, key=lambda h: h["x"][1]):
        if len(perto) < N_VOTADAS and not any(abs(h["x"][1] - u["x"][1]) <= 0.04 for u in out + perto):
            perto.append(h)
    return out + perto


def _exclusivas(ctx, esc, res, bloq):
    """Cada parede da caixa se sustenta (_sustenta) só com os ecos que as outras paredes não preveem? Um eco que as
    outras também explicam (a quina teto-parede delas, uma quina entre duas, o vai-e-volta entre opostas, a 3ª ordem de
    três paredes) não conta: uma parede fantasma montada com ecos de ordem maior das outras não entra na caixa."""
    por, mix = res[1], res[4]
    for i in range(len(esc)):
        outras = [(x["x"][0], x["x"][1], 1.0) for q, (x, _) in enumerate(esc) if q != i]
        r2 = _atribuir(ctx, outras, bloq, completo=True) if outras else None
        ja = r2[2] if r2 is not None else set(bloq)
        if not _sustenta(ctx, [a for a in por[i] if (a[0], a[2]) not in ja], [m for m in mix[i] if m not in ja]):
            return False
    return True


def _melhor_caixa(ctx, hips, bloq):
    """A sala-caixa que mais ecos explica, como em geometria.ajustar mas com todas as poses: cada uma das hipóteses
    mais fortes como âncora e, em cada uma das outras três direções da caixa, nenhuma parede, uma das hipóteses mais
    fortes a até CAIXA_GRAUS ou uma das votadas com a direção exata da caixa (_vaga). Conta tudo o que a caixa prevê
    (quinas entre paredes e com o teto inclusive): a quina vertical entre duas paredes, que imita uma parede com a sua
    quina teto-parede, fica explicada pelas duas. A âncora passa por _aceitavel; as outras paredes, por _sustenta, com
    os ecos que só elas explicam (_exclusivas). Devolve (paredes, ecos usados, giro da caixa, hipóteses que ficaram
    fora)."""
    boas = [h for h in hips if _aceitavel(ctx, h)]
    com_direto = [h for h in hips if any(a[1] == "direto" for a in h["apoio"])]
    votadas = {}
    melhor = None
    for anc in boas[:N_ANCORAS]:
        a0 = anc["x"][0]
        opcoes = []
        for k in (1, 2, 3):
            alvo = math.radians(_ang(math.degrees(a0 + k * math.pi / 2)))
            c = [h for h in com_direto if h is not anc and abs(_ang(math.degrees(h["x"][0] - alvo))) <= CAIXA_GRAUS]
            c = c[:N_POR_VAGA]
            chave = round(math.degrees(alvo) * 2)
            if chave not in votadas:
                votadas[chave] = _vaga(ctx, alvo, bloq)
            c += [v for v in _escolhidas(votadas[chave])
                  if not any(_perto_hip("parede", v["x"], x["x"], 3.0, 0.04) for x in c)]
            opcoes.append([None] + c)
        for b in opcoes[0]:
            for c in opcoes[1]:
                for d in opcoes[2]:
                    esc = [(x, k) for x, k in ((anc, 0), (b, 1), (c, 2), (d, 3)) if x is not None]
                    res = _atribuir(ctx, [(x["x"][0], x["x"][1], 1.0) for x, _ in esc], bloq)
                    if res is None or not all(_sustenta(ctx, a, m) for a, m in zip(res[1], res[4])):
                        continue
                    if (melhor is None or res[0] > melhor[0] + 1e-9) and _exclusivas(ctx, esc, res, bloq):
                        melhor = (res[0], esc, res, a0)
    if melhor is None:
        return [], set(bloq), None, list(hips)
    _, esc, res, a0 = melhor
    for rodada in range(2):
        paredes, res = _ajuste_fino(ctx, esc, res, bloq)
        if rodada:
            break
        # com a direção da caixa já ajustada, cada direção testa todas as votadas (_melhorar)
        a0 = _giro_caixa(paredes)
        esc0 = [({"forma": "parede", "x": list(w["x"]), "apoio": w["apoio"], "cov": w["cov"]}, w["caixa"])
                for w in paredes]
        res0 = _atribuir(ctx, [(x["x"][0], x["x"][1], 1.0) for x, _ in esc0], bloq)
        if res0 is None:
            break
        esc2, res2 = _melhorar(ctx, esc0, res0, a0, {}, bloq)
        if esc2 is esc0:
            break
        esc, res = esc2, res2
    for w in paredes:
        w["pontos"] = sum(ctx["E"][j][pos]["w"] * PESO_TIPO[t] for j, t, pos, _, _ in w["apoio"])
    sobras = [h for h in hips if not any(h is x or _perto_hip("parede", h["x"], w["x"], 2.0, 0.02)
                                         for x, _ in esc for w in paredes)]
    return paredes, res[2], _giro_caixa(paredes), sobras


def _ajuste_fino(ctx, esc, res, bloq):
    """Ajuste fino de cada parede da caixa com os ecos que a caixa deu a ela (e a direção da caixa como prior), e a
    caixa casada de novo, duas vezes. Devolve (paredes, res)."""
    paredes = [{"forma": "parede", "x": list(x["x"]), "apoio": a, "caixa": k, "cov": None}
               for (x, k), a in zip(esc, res[1])]
    for _ in range(2):
        theta = _giro_caixa(paredes)
        for w in paredes:
            prior = (theta + w["caixa"] * math.pi / 2, math.radians(CAIXA_SIGMA))
            w["x"], w["cov"] = _mq(ctx, "parede", w["x"], w["apoio"], prior=prior)
            w["x"][0] = math.radians(_ang(math.degrees(w["x"][0])))
        r2 = _atribuir(ctx, [(w["x"][0], w["x"][1], 1.0) for w in paredes], bloq)
        if r2 is None:
            break
        for w, a in zip(paredes, r2[1]):
            w["apoio"] = a
        res = r2
    return paredes, res


def _melhorar(ctx, esc, res, a0, votadas, bloq):
    """Melhora a caixa direção por direção: com as outras paredes fixas, cada direção testa nenhuma parede e todas as
    votadas (_vaga), e fica a que explica mais ecos e se sustenta. Acha a parede que só um eco direto mostra (as outras
    poses não a veem) quando uma fantasma somava mais pontos sozinha. Devolve (esc, res)."""
    for _ in range(2):
        mudou = False
        for k in range(4):
            alvo = math.radians(_ang(math.degrees(a0 + k * math.pi / 2)))
            chave = round(math.degrees(alvo) * 2)
            if chave not in votadas:
                votadas[chave] = _vaga(ctx, alvo, bloq)
            atual = next((x for x, q in esc if q == k), None)
            outras = [(x, q) for x, q in esc if q != k]
            for cand in [None] + votadas[chave]:
                if cand is atual or (cand is None and not outras):
                    continue
                esc2 = sorted(outras + ([(cand, k)] if cand is not None else []), key=lambda t: t[1])
                r2 = _atribuir(ctx, [(x["x"][0], x["x"][1], 1.0) for x, _ in esc2], bloq)
                if r2 is None or r2[0] <= res[0] + 1e-9:
                    continue
                if all(_sustenta(ctx, a, m) for a, m in zip(r2[1], r2[4])) and _exclusivas(ctx, esc2, r2, bloq):
                    esc, res, atual, mudou = esc2, r2, cand, True
        if not mudou:
            break
    return esc, res


def _giro_caixa(paredes):
    """Direção da parede 0 da caixa: média circular de α − k·90° das paredes, com peso 1/σ_α² depois do 1º ajuste
    (antes, o nº de ecos). Uma parede vista de uma pose só tem a direção só pelo kappa (±20° perto do eixo do celular)
    e segue a caixa; a medida de várias poses manda nela."""
    sx = cx = 0.0
    for w in paredes:
        peso = 1.0 / max(_sigmas(w)[0], 0.002) ** 2 if w.get("cov") else float(len(w["apoio"]))
        a = w["x"][0] - w["caixa"] * math.pi / 2
        sx, cx = sx + peso * math.sin(a), cx + peso * math.cos(a)
    return math.atan2(sx, cx) if abs(sx) + abs(cx) > 1e-12 else paredes[0]["x"][0]


def _orientacao(paredes, theta0):
    """Giro da caixa: média circular de 4α das paredes aceitas (pesos = pontos), perto da primeira."""
    if theta0 is None:
        return None
    sx = sum(h["pontos"] * math.sin(4 * h["x"][0]) for h in paredes)
    cx = sum(h["pontos"] * math.cos(4 * h["x"][0]) for h in paredes)
    if abs(sx) + abs(cx) < 1e-12:
        return theta0
    t = math.atan2(sx, cx) / 4
    k = round((theta0 - t) / (math.pi / 2))
    return t + k * math.pi / 2


# --------------------------------------------------------------------------- espelho e ambiguidades
def _espelho(forma, x, p):
    """A hipótese refletida no eixo do celular da pose p (a reta pelo centro dele, ao longo do topo)."""
    if forma == "parede":
        alfa, D = x
        s, c = math.sin(alfa), math.cos(alfa)
        d = D - (-s * p["x"] + c * p["y"])
        a2 = 2 * p["g"] - alfa
        a2 = math.radians(_ang(math.degrees(a2)))
        return [a2, d + (-math.sin(a2) * p["x"] + math.cos(a2) * p["y"])]
    rx, ry = math.cos(p["g"]), math.sin(p["g"])
    dx, dy = x[0] - p["x"], x[1] - p["y"]
    lat = dx * rx + dy * ry
    return [x[0] - 2 * lat * rx, x[1] - 2 * lat * ry]


def _distinto(forma, h, x2):
    """O espelho é outra hipótese (não cabe na própria incerteza da hipótese)?"""
    s0, s1 = _sigmas(h)
    if forma == "parede":
        return abs(_ang(math.degrees(x2[0] - h["x"][0]))) > max(10.0, math.degrees(s0))
    return math.hypot(x2[0] - h["x"][0], x2[1] - h["x"][1]) > max(0.10, math.hypot(s0, s1))


def _comparar(ctx, forma, h, x2, usados, resolucao_m):
    """Confronta a hipótese com o espelho em todas as poses medidas. Devolve dict com separação máxima (r e kappa),
    as poses que separam, onde os ecos confirmam uma e negam a outra, e o apoio do espelho."""
    proprios = {(a[0], a[2]) for a in h["apoio"]}
    bloq = usados - proprios
    r2 = _apoio(ctx, _prever(forma, x2), bloq) or (0.0, [])
    p1, p2 = _prever(forma, h["x"]), _prever(forma, x2)
    m1 = {(a[0], a[1]): a for a in h["apoio"]}
    m2 = {(a[0], a[1]): a for a in r2[1]}
    sep_r = sep_k = 0.0
    separam, decide = [], []
    for j, p in enumerate(ctx["ps"]):
        a, b = p1(p), p2(p)
        if a is None or b is None:
            continue
        for (t, ra, ka, sa, da), (_, rb, kb, sb, db) in zip(a, b):
            sep_r, sep_k = max(sep_r, abs(ra - rb)), max(sep_k, abs(ka - kb))
            e1 = m1.get((j, t))
            conf1 = e1 is not None and ctx["E"][j][e1[2]]["conf"]
            if abs(ra - rb) > resolucao_m or (abs(ka - kb) > K_SEPARA and conf1):
                separam.append(j)
                # confirma: o eco dela, ou um eco ali que outra superfície também usa (retornos que chegam juntos);
                # nega o espelho: nenhum eco livre perto do que ele prevê (o que outra já explica não prova nada)
                tem1 = e1 is not None or (ALCANCE[0] <= ra <= ALCANCE[1] and _casar(ctx, j, ra, ka, sa, da, set()))
                tem2 = (j, t) in m2 or not ALCANCE[0] <= rb <= ALCANCE[1]
                if tem1 and not tem2:
                    decide.append((j, t))
    return {"sep_r": sep_r, "sep_k": sep_k, "separam": sorted(set(separam)), "decide": decide, "apoio2": r2}


def _ambiguidade(ctx, forma, h, aceitas, usados, resolucao_m):
    """A ambiguidade de espelho de uma superfície aceita, ou None se o espelho coincidir com ela. Testa o espelho em
    torno do eixo de cada pose que a sustenta e fica com o mais difícil (o não resolvido, ou o da 1ª pose)."""
    vistos, piores = [], []
    for j in _poses_de(h):
        p = ctx["ps"][j]
        x2 = _espelho(forma, h["x"], p)
        if not _distinto(forma, h, x2) or any(_perto_hip(forma, x2, v, 2.0, 0.02) for v in vistos):
            continue
        vistos.append(x2)
        par = next((o for o in aceitas if o is not h and _perto_hip(forma, x2, o["x"], 5.0, 0.05)), None)
        c = _comparar(ctx, forma, h, x2, usados, resolucao_m)
        c.update(j=j, x2=x2, par=par)
        if par is not None:
            c["estado"] = "as duas"
        elif c["decide"]:
            c["estado"] = "resolvida"
        else:
            c["estado"] = "aberta"
        piores.append(c)
    if not piores:
        return None
    abertas = [c for c in piores if c["estado"] == "aberta"]
    return min(abertas, key=lambda c: c["sep_r"]) if abertas else piores[0]


def _descrever_hip(forma, x, ctx=None):
    if forma == "parede":
        a = _ang(math.degrees(x[0]))
        return {"tipo": "parede", "angulo_graus": round(a, 1), "distancia_m": round(x[1], 3),
                "normal": [round(-math.sin(x[0]), 4), round(math.cos(x[0]), 4)], "lado": _lado(a)}
    return {"tipo": "objeto", "posicao": [round(x[0], 3), round(x[1], 3)]}


def _motivo(ctx, forma, c, nome, resolucao_m):
    ids = [p["id"] for p in ctx["ps"]]
    po = ids[c["j"]]
    if c["estado"] == "as duas":
        return (f"as duas existem: na {po} os dois retornos chegam juntos e outra pose os separa "
                f"(diferença prevista de até {_txt(c['sep_r'] * 100, 0)} cm)")
    if c["estado"] == "resolvida":
        j, t = c["decide"][0]
        return (f"na {ids[j]} as previsões diferem {_txt(c['sep_r'] * 100, 0)} cm (> {_txt(resolucao_m * 100, 0)} cm) "
                f"e o eco ({t}) confirma {nome} e nega o espelho")
    if not c["separam"]:
        if len(ctx["ps"]) == 1:
            return (f"só a {po} mediu, e nela as duas preveem o mesmo eco (mesma distância e mesmo kappa): uma pose só "
                    "não separa esquerda de direita")
        return (f"nenhuma pose medida separa as duas: as previsões diferem no máximo {_txt(c['sep_r'] * 100, 1)} cm "
                f"(resolução {_txt(resolucao_m * 100, 0)} cm) e o kappa não decide")
    return ("as poses que separam não decidem: o eco esperado não apareceu, ou os ecos sustentam as duas "
            f"(poses {', '.join(ids[j] for j in c['separam'])})")


# --------------------------------------------------------------------------- 2ª e 3ª ordem
def _imagens(planos, p, ordem=3):
    """Imagens do celular nas paredes (planos infinitos) até `ordem` reflexões, sem a mesma parede duas vezes seguidas:
    [((x, y), nº de reflexões, paredes envolvidas)], cada posição uma vez só (com o menor nº: a quina de duas paredes
    perpendiculares sai das duas ordens, e a 3ª ordem que cai numa imagem de 1ª é o mesmo caminho)."""
    out, fila = [], [((p[0], p[1]), -1, frozenset())]
    for n in range(1, ordem + 1):
        nova = []
        for q, ult, ws in fila:
            for w, (nx, ny, D) in enumerate(planos):
                if w == ult:
                    continue
                t = D - (nx * q[0] + ny * q[1])
                q2, ws2 = (q[0] + 2 * t * nx, q[1] + 2 * t * ny), ws | {w}
                if not any(abs(q2[0] - o[0][0]) < 1e-3 and abs(q2[1] - o[0][1]) < 1e-3 for o in out):
                    out.append((q2, n, ws2))
                nova.append((q2, w, ws2))
        fila = nova
    return out


# --------------------------------------------------------------------------- objetos
def _dentro(x, paredes, folga=0.05):
    return all(-math.sin(h["x"][0]) * x[0] + math.cos(h["x"][0]) * x[1] <= h["x"][1] - folga for h in paredes)


def _faltas(ctx, x, vistas):
    """Poses em que um refletor em x devia dar eco (previsão no alcance) e não há eco nenhum nessa distância, nem um
    já preso a outra superfície (que tapa o dele). Ecos de lixo combinam entre duas poses (dois círculos sempre se
    cruzam), mas as outras poses os desmentem."""
    prever = _prever_ponto(*x)
    n = 0
    for j, p in enumerate(ctx["ps"]):
        prev = None if j in vistas else prever(p)
        if prev and ALCANCE[0] <= prev[0][1] <= ALCANCE[1]:
            n += _casar(ctx, j, prev[0][1], None, prev[0][3], 0.0, set()) is None
    return n


def _escolher_objetos(ctx, hips, usados, paredes, resolucao_m):
    """Escolha gulosa dos refletores pontuais nos resíduos. Um eco já preso a outro objeto só vale de novo quando os
    dois retornos chegam juntos (previsões a menos de `resolucao_m`): retornos sobrepostos. As poses que veem o
    refletor têm de ser mais que as que deviam ver e não veem (_faltas)."""
    aceitos, dono, sozinhos = [], {}, 0
    fila = list(hips)
    while fila and len(aceitos) < MAX_OBJETOS:
        h = fila.pop(0)
        prever = _prever_ponto(*h["x"])
        res = _apoio(ctx, prever, usados | set(dono), set(dono))
        if res is None or not res[1]:
            continue
        apoio, divididos = [], []
        for a in res[1]:
            chave = (a[0], a[2])
            if chave in dono:
                o, r_o = dono[chave]
                if abs(r_o - a[3]) > resolucao_m:
                    continue
                divididos.append((a, o))
            apoio.append(a)
        proprias = {a[0] for a in apoio if (a[0], a[2]) not in dono}
        todas = {a[0] for a in apoio}
        if not proprias or not _dentro(h["x"], paredes):
            continue
        if len(todas) < 2:
            e = ctx["E"][apoio[0][0]][apoio[0][2]]
            if e["rep"] < 0.8 or not e["conf"] or sozinhos >= 8:
                continue
            sozinhos += 1
        if [a[:3] for a in apoio] != [a[:3] for a in h["apoio"]]:
            h = _refinar(ctx, "ponto", h["x"], (h["pontos"], apoio), usados | set(dono), set(dono))
            h["apoio"] = [a for a in h["apoio"] if (a[0], a[2]) not in dono or
                          abs(dono[(a[0], a[2])][1] - a[3]) <= resolucao_m]
            if not {a[0] for a in h["apoio"] if (a[0], a[2]) not in dono}:
                continue
        if _faltas(ctx, h["x"], {a[0] for a in h["apoio"]}) >= len({a[0] for a in h["apoio"]}):
            continue  # as poses que deviam ver o refletor e não veem nada ali são tantas quanto as que veem
        h["divididos"] = [((a[0], a[2]), o) for a, o in
                          ((a, dono[(a[0], a[2])][0]) for a in h["apoio"] if (a[0], a[2]) in dono)]
        aceitos.append(h)
        for a in h["apoio"]:
            if (a[0], a[2]) not in dono:
                dono[(a[0], a[2])] = (len(aceitos) - 1, a[3])
    return aceitos, dono


# --------------------------------------------------------------------------- saída
def _eco_saida(ctx, j, pos, tipo):
    e = ctx["E"][j][pos]
    return {"pose": ctx["ps"][j]["id"],
            "eco": {"r": round(e["r"], 4), "kappa": e["k"], "apoio": e["apoio"], "tipo": tipo, "i": e["i"]}}


def _sustentacao(ctx, h):
    return [_eco_saida(ctx, j, pos, tipo) for j, tipo, pos, _, _ in sorted(h["apoio"], key=lambda a: (a[0], a[1]))]


def _exclusivo(ctx, paredes, i, bloq):
    """Os ecos de 1ª ordem da parede i que nenhuma outra parede da caixa prevê (nem a quina teto-parede delas, nem uma
    quina entre duas): só eles contam para chamá-la de medida."""
    outras = [(w["x"][0], w["x"][1], 1.0) for q, w in enumerate(paredes) if q != i]
    res = _atribuir(ctx, outras, bloq, completo=True) if outras else None
    ja = res[2] if res is not None else set(bloq)
    return [a for a in paredes[i]["apoio"] if (a[0], a[2]) not in ja]


def _categoria(ctx, h, aberta):
    """medida: com os ecos que só ela explica, 2 poses ou mais, ou direto + quina teto-parede na mesma pose, e lado
    certo (sem espelho aberto); inferida: o resto (o lado ou a distância vêm do modelo da sala)."""
    apoio = h.get("exclusivo", h["apoio"])
    pd = {a[0] for a in apoio if a[1] == "direto"}
    pc = {a[0] for a in apoio if a[1] == "quina teto"}
    if aberta:
        return "inferida"
    return "medida" if len(pd | pc) >= 2 or (pd & pc) else "inferida"


def _completar(ctx, aceitas, sobras, theta, usados):
    """As direções da caixa sem parede aceita: a melhor hipótese fraca nessa direção (só uma quina, uma pose só),
    com a direção da caixa, vira "inferida"; sem nada, "sem_cobertura" numa distância típica."""
    if theta is None:
        return []
    ocupadas = {h["caixa"] for h in aceitas}
    tipica = sum(h["x"][1] for h in aceitas) / len(aceitas) if aceitas else D_TIPICA
    out = []
    for k in range(4):
        if k in ocupadas:
            continue
        alfa = math.radians(_ang(math.degrees(theta + k * math.pi / 2)))
        melhor = None
        for h in sobras:
            if abs(_ang(math.degrees(h["x"][0] - alfa))) > CAIXA_GRAUS:
                continue
            res = _apoio(ctx, _prever_parede(*h["x"]), usados)
            if res is None or not res[1]:
                continue
            chave = (round(res[0], 9), -h["x"][1])
            if melhor is None or chave > melhor[0]:
                melhor = (chave, h, res)
        if melhor:
            _, h, res = melhor
            # a direção vem da caixa; a distância, do eco (na pose que viu)
            j, tipo, pos, _, _ = max(res[1], key=lambda a: (ctx["E"][a[0]][a[2]]["w"], -a[0]))
            p, e = ctx["ps"][j], ctx["E"][j][pos]
            d = e["r"] if tipo == "direto" else math.sqrt(max(0.0, e["r"] ** 2 - p["h"] ** 2))
            D = d + (-math.sin(alfa) * p["x"] + math.cos(alfa) * p["y"])
            res2 = _apoio(ctx, _prever_parede(alfa, D), usados)
            if res2 is not None and res2[1]:
                h2 = {"forma": "parede", "x": [alfa, D], "pontos": res2[0], "apoio": res2[1], "cov": None,
                      "caixa": k, "completada": "inferida"}
                h2["cov"] = _mq(ctx, "parede", h2["x"], h2["apoio"], iteracoes=0)[1]
                out.append(h2)
                usados |= {(a[0], a[2]) for a in res2[1]}
                continue
        out.append({"forma": "parede", "x": [alfa, tipica], "pontos": 0.0, "apoio": [], "cov": None, "caixa": k,
                    "completada": "sem_cobertura"})
    return out


def _medidas(paredes, teto, altura_mesa):
    """Largura e comprimento pelas paredes opostas (D1 + D2), com a incerteza somada em quadratura."""
    out = {}
    if teto and teto.get("acima_da_mesa_m") is not None:
        out["pe_direito_m"] = round(teto["acima_da_mesa_m"] + altura_mesa, 3)
        out["nota_altura"] = (f"pé-direito = teto acima da mesa da P1 + mesa de {_txt(altura_mesa)} m "
                              "(típica, não medida)")
    eixos = []
    usadas = set()
    for a in paredes:
        if a["categoria"] == "sem_cobertura" or a["id"] in usadas:
            continue
        for b in paredes:
            if b is a or b["categoria"] == "sem_cobertura" or b["id"] in usadas:
                continue
            if abs(_ang(a["angulo_graus"] - b["angulo_graus"] - 180.0)) <= 15.0:
                inc = math.hypot(a["incerteza_m"] or 0.0, b["incerteza_m"] or 0.0)
                nome = "frente_fundo" if {a["lado"], b["lado"]} & {"frente", "fundo"} else "esquerda_direita"
                eixos.append((nome, {"estimativa_m": round(a["distancia_m"] + b["distancia_m"], 3),
                                     "incerteza_m": round(inc, 3), "paredes": [a["id"], b["id"]],
                                     "base": "medida" if a["categoria"] == b["categoria"] == "medida" else "inferida"}))
                usadas |= {a["id"], b["id"]}
                break
    for nome, v in eixos:
        out["eixo_" + nome] = v
    if len(eixos) == 2:
        (_, u), (_, v) = eixos
        lw = sorted([u["estimativa_m"], v["estimativa_m"]])
        out["largura_m"], out["comprimento_m"] = lw[0], lw[1]
        out["area_m2"] = round(lw[0] * lw[1], 2)
        if "pe_direito_m" in out:
            out["volume_m3"] = round(lw[0] * lw[1] * out["pe_direito_m"], 1)
    elif len(eixos) == 1:
        out["largura_m"] = eixos[0][1]["estimativa_m"]
        out["nota"] = "só um par de paredes opostas: a outra medida falta"
    return out


def _vazio(resolucao_m):
    return {"referencial": REFERENCIAL, "poses": [], "assistencia": "só áudio e marcas manuais",
            "teto": {"acima_da_mesa_m": None, "confianca": "nao_visto", "incerteza_m": None, "sustentacao": [],
                     "poses": []},
            "paredes": [], "objetos": [], "ambiguidades": [], "proxima_posicao": None, "medidas": {},
            "resolucao_m": resolucao_m, "notas": ["nenhum bloco de ecos para combinar"]}


def combinar(blocos, resolucao_m=RESOLUCAO_M, altura_mesa=0.75):
    """Junta os blocos [{pose, ecos (fundidos), teto ({r, confianca} ou None)}] no referencial da P1: primeiro teto e
    paredes (estruturas grandes, com apoio de várias poses), depois os refletores pontuais nos resíduos. Cada
    superfície sai com categoria (medida / inferida / sem_cobertura), incerteza_m e as poses e ecos que a sustentam;
    as hipóteses espelhadas que os dados não separam ficam em `ambiguidades`. Saída: dict JSON (listas, sem tuplas)."""
    blocos = [b for b in (blocos or []) if isinstance(b, dict)]
    if not blocos:
        return _vazio(resolucao_m)
    poses, girado = _no_referencial([pose_normal(b.get("pose"), f"P{q + 1}") for q, b in enumerate(blocos)])
    ctx = _contexto(poses, blocos)
    ids = [p["id"] for p in poses]
    notas = []
    if girado:
        notas.append(f"poses levadas para o referencial da {ids[0]} (a 1ª não estava na origem com giro 0)")

    # 1. teto
    teto, usados = _teto(ctx, blocos)
    amb_teto = None
    if teto:
        ctx["H"], ctx["sH"] = teto["H"], teto["sH"]
        for p in ctx["ps"]:
            p["h"] = teto["H"] - p["z"] if teto["H"] - p["z"] > 0.3 else None
            p["sh"] = math.hypot(teto["sH"], p["sz"])
        teto_saida = {"acima_da_mesa_m": round(teto["H"], 3), "confianca": teto["confianca"],
                      "incerteza_m": round(max(0.01, 2 * teto["sH"]), 3),
                      "sustentacao": [_eco_saida(ctx, k, e["pos"], t) for k, e, t in teto["sust"]],
                      "poses": sorted({ids[k] for k, _, t in teto["sust"] if t == "teto"}, key=ids.index)}
        if teto.get("geometria") is not None:  # S21: as poses decidiram, não o alto-falante de cima
            teto_saida["por"] = "geometria"
            teto_saida["nota"] = (f"confirmado pela geometria: o eco ficou a {_txt(teto['H'])} m em "
                                  f"{', '.join(teto_saida['poses'])}, posições em que nenhuma parede ficaria na mesma "
                                  "distância; o alto-falante de cima não o favorece "
                                  f"({_txt(teto['geometria'], 1)} dB), mas as poses decidem")
    else:
        nota = "nenhum eco de teto que as poses confirmem: sem teto, parede só com três poses"
        propostos = [{"pose": ids[j], "r": round(_num(b["teto"].get("r")), 3)} for j, b in enumerate(blocos)
                     if isinstance(b.get("teto"), dict) and _num(b["teto"].get("r"), 0.0) > 0]
        pend = ctx.get("teto_pendente")
        if pend:  # S21: o candidato que só a geometria ainda pode decidir vira ambiguidade, e a próxima posição separa
            intervalos = _intervalos(pend["angulos"])
            lados = _lados_de(intervalos)
            poses_p = [ids[k] for k, _ in pend["sup"]]
            k0, e0 = pend["sup"][0]
            p0 = ctx["ps"][k0]
            desc = (f"o eco de {_txt(pend['H'])} m ({', '.join(poses_p)}) pode ser o teto ou uma parede "
                    f"{_lados_txt(lados)}: nas posições medidas os dois dão a mesma distância, e o alto-falante de cima "
                    f"não decide ({_txt(pend['cima_db'], 1)} dB)")
            nota += ("; " + desc + ". A próxima posição separa: a distância do teto não muda, a da parede muda")
            if pend.get("acima"):
                Ha, ks = pend["acima"]
                nota += (f". Um eco que vem de cima a {_txt(Ha)} m ({', '.join(ids[k] for k in ks)}) só vale depois: "
                         f"se o teto for o de {_txt(pend['H'])} m, ele é a quina do teto com uma parede")
            amb_teto = {"tipo": "teto ou parede",
                        "hipoteses": [{"tipo": "teto", "acima_da_mesa_m": round(pend["H"], 4)},
                                      {"tipo": "parede", "angulos_graus": intervalos, "lados": lados,
                                       "distancia_m": round(e0["r"], 3), "pose": ids[k0]}],
                        "poses": poses_p, "separacao_m": 0.0, "resolvida": False, "escolhida": None,
                        "confirmadas": [], "superficies": [], "cima_db": round(pend["cima_db"], 1),
                        "referencia": {"pose": ids[k0], "x": round(p0["x"], 4), "y": round(p0["y"], 4),
                                       "r": round(e0["r"], 4)},
                        "motivo": desc}
        elif propostos:  # S20: dizer o que foi proposto e por que não vale, em vez de só "não visto"
            nota += ("; teto proposto e não confirmado ("
                     + ", ".join(f"{p['pose']} em {_txt(p['r'])} m" for p in propostos)
                     + "): o eco não chega mais forte pelo alto-falante de cima ou outra pose o nega, então pode ser "
                     "parede de lado. Andar com o celular separa: a distância do teto não muda, a de uma parede muda")
        teto_saida = {"acima_da_mesa_m": None, "confianca": "nao_visto", "incerteza_m": None, "sustentacao": [],
                      "poses": [], "nota": nota}
        if propostos:
            teto_saida["propostos"] = propostos
        if pend:
            teto_saida["pendente"] = {"candidato_m": round(pend["H"], 3), "poses": poses_p,
                                      "cima_db": round(pend["cima_db"], 1), "paredes_possiveis_graus": intervalos,
                                      "lados_possiveis": lados}

    # 2. paredes: hipóteses de cada eco, a caixa que mais ecos explica e o espelho de cada parede
    usados_teto = set(usados)
    hips = _sementes(ctx, "parede", usados_teto)
    aceitas, usados, theta0, sobras = _melhor_caixa(ctx, hips, usados_teto)
    theta = _orientacao(aceitas, theta0)
    ambs = []
    for i, h in enumerate(aceitas):
        h["amb"] = _ambiguidade(ctx, "parede", h, aceitas, usados, resolucao_m)
        h["exclusivo"] = _exclusivo(ctx, aceitas, i, usados_teto)
    caixa = [(h["x"][0], h["x"][1], 1.0) for h in aceitas]
    pre = _atribuir(ctx, caixa, usados_teto, completo=True) if aceitas else None
    completas = _completar(ctx, aceitas, sobras, theta, usados | pre[2] if pre else set(usados))
    todas = sorted(aceitas + completas, key=lambda h: (h["caixa"] - _k_frente(theta)) % 4)

    paredes = []
    for n, h in enumerate(todas, 1):
        h["id"] = f"parede{n}"
        a = _ang(math.degrees(h["x"][0]))
        c = h.get("amb")
        aberta = c is not None and c["estado"] == "aberta"
        if h.get("completada") == "sem_cobertura":
            cat, inc = "sem_cobertura", None
        elif h.get("completada") == "inferida":
            cat, inc = "inferida", round(max(0.10, 2 * _sigmas(h)[1]), 3)
        else:
            cat, inc = _categoria(ctx, h, aberta), round(max(0.01, 2 * _sigmas(h)[1]), 3)
        item = {"id": h["id"], "angulo_graus": round(a, 1), "distancia_m": round(h["x"][1], 3),
                "normal": [round(-math.sin(h["x"][0]), 4), round(math.cos(h["x"][0]), 4)], "categoria": cat,
                "incerteza_m": inc, "sustentacao": _sustentacao(ctx, h), "lado": _lado(a),
                "poses": [ids[j] for j in _poses_de(h)]}
        if cat == "sem_cobertura":
            item["nota"] = ("nenhum eco nessa direção da caixa (pode estar além de 8,5 m ou tapada): distância típica, "
                            "só para fechar o desenho")
        elif h.get("completada") == "inferida":
            item["nota"] = "completada pela caixa: a direção vem das outras paredes e a distância de um eco fraco"
        elif cat == "inferida":
            item["nota"] = ("lado incerto: o espelho segue aberto (a próxima posição separa)" if aberta else
                            "apoio fraco: " + ("uma pose só" if len(_poses_de(h)) < 2 else
                                               "os ecos das outras poses também cabem em outra parede"))
        paredes.append(item)
        if c is not None:
            ambs.append(("parede", h, c, item))

    # 3. tudo o que as paredes achadas e o teto explicam, até a 3ª ordem; o que sobra são os resíduos
    fim = _atribuir(ctx, [(h["x"][0], h["x"][1], 1.0 if h.get("completada") is None else 0.95)
                          for h in todas if h.get("completada") != "sem_cobertura"], usados_teto, completo=True)
    explicados = 0
    if fim is not None:
        usados |= fim[2]
        explicados = fim[3]

    # 4. refletores pontuais nos resíduos
    hips_o = _sementes(ctx, "ponto", usados)
    desenhadas = [h for h in todas if h.get("completada") != "sem_cobertura"]
    objs, dono = _escolher_objetos(ctx, hips_o, usados, desenhadas, resolucao_m)
    objetos = []
    for n, h in enumerate(objs, 1):
        h["id"] = f"objeto{n}"
    for h in objs:
        todas_p = {a[0] for a in h["apoio"]}
        c = _ambiguidade(ctx, "ponto", h, objs, usados | set(dono), resolucao_m)
        h["amb"] = c
        aberta = c is not None and c["estado"] == "aberta"
        s0, s1 = _sigmas(h)
        sust = _sustentacao(ctx, h)
        for s, a in zip(sust, sorted(h["apoio"], key=lambda a: (a[0], a[1]))):
            o = next((objs[o]["id"] for (ch, o) in h.get("divididos", []) if ch == (a[0], a[2])), None)
            if o is not None:
                s["eco"]["sobreposto_com"] = o
        item = {"id": h["id"], "posicao": [round(h["x"][0], 3), round(h["x"][1], 3)],
                "categoria": "medida" if len(todas_p) >= 2 and not aberta else "inferida",
                "incerteza_m": round(max(0.01, 2 * math.hypot(s0, s1)), 3), "sustentacao": sust,
                "poses": [ids[j] for j in sorted(todas_p)],
                "nota": "altura não medida: suposta na altura do celular"}
        objetos.append(item)
        if c is not None:
            ambs.append(("ponto", h, c, item))

    # 5. ambiguidades (uma por superfície; o par que existe nos dois lados entra uma vez só)
    ambiguidades, pares = ([{"id": "A1", **amb_teto}] if amb_teto else []), set()
    for forma, h, c, item in ambs:
        if c["estado"] == "as duas":
            par = frozenset((h["id"], c["par"]["id"]))
            if par in pares:
                item["ambiguidade"] = next(a["id"] for a in ambiguidades if set(a.get("superficies", [])) == par)
                continue
            pares.add(par)
        aid = f"A{len(ambiguidades) + 1}"
        nome = h["id"]
        hip0 = _descrever_hip(forma, h["x"])
        hip1 = _descrever_hip(forma, c["x2"])
        if c["estado"] == "as duas":
            confirmadas, escolhida = [0, 1], None
        elif c["estado"] == "resolvida":
            confirmadas, escolhida = [0], 0
        else:
            confirmadas, escolhida = [], None
        reg = {"id": aid, "tipo": "espelho", "hipoteses": [hip0, hip1],
               "poses": [ids[j] for j in _poses_de(h)], "separacao_m": round(c["sep_r"], 3),
               "separacao_kappa": round(c["sep_k"], 2), "resolvida": c["estado"] != "aberta",
               "escolhida": escolhida, "confirmadas": confirmadas, "superficies": [h["id"]] + (
                   [c["par"]["id"]] if c["estado"] == "as duas" else []),
               "motivo": _motivo(ctx, forma, c, nome, resolucao_m)}
        if c["estado"] == "aberta":
            reg["desenhada"] = 0
        ambiguidades.append(reg)
        item["ambiguidade"] = aid
        if c["estado"] in ("aberta", "as duas"):
            item["hipoteses"] = [hip0, hip1] if forma == "parede" else [hip0["posicao"], hip1["posicao"]]

    # retornos sobrepostos entre paredes: o eco sustenta uma só, e a outra tem apoio em outra pose
    ambiguidades += _sobrepostos(ctx, aceitas, usados, resolucao_m, len(ambiguidades))

    medidas = _medidas(paredes, teto_saida, altura_mesa)
    assist = [p["id"] for p in poses if p["fonte"] != "marca manual"]
    n_ecos = sum(len(lst) for lst in ctx["E"])
    notas.append(f"{len(poses)} pose(s), {n_ecos} ecos; {explicados} ecos de 2ª/3ª ordem explicados pelas paredes")
    if len(poses) == 1:
        notas.append("uma pose só não separa esquerda de direita: as paredes de lado ficam como inferidas")
    out = {"referencial": REFERENCIAL, "poses": poses,
           "assistencia": "só áudio e marcas manuais" if not assist else assist,
           "teto": teto_saida, "paredes": paredes, "objetos": objetos, "ambiguidades": ambiguidades,
           "medidas": medidas, "resolucao_m": resolucao_m, "notas": notas}
    out = json.loads(json.dumps(out, ensure_ascii=False))
    out["proxima_posicao"] = proxima_posicao(out, resolucao_m=resolucao_m, n_ecos=sum(len(E) for E in ctx["E"]))
    return out


def _k_frente(theta):
    """Qual direção da caixa (0–3) fica mais perto da frente da P1 (para a 1ª parede ser a da frente)."""
    if theta is None:
        return 0
    return min(range(4), key=lambda k: abs(_ang(math.degrees(theta) + 90 * k)))


def _sobrepostos(ctx, aceitas, usados, resolucao_m, n0):
    """Pose em que o retorno de uma parede cai no eco de outra (chegam juntos): o eco fica com uma só (cada eco
    sustenta uma superfície), e a outra precisa de apoio em outra pose."""
    ids = [p["id"] for p in ctx["ps"]]
    dono = {}
    for h in aceitas:
        for j, tipo, pos, r, _ in h["apoio"]:
            dono[(j, pos)] = (h, tipo, r)
    out, vistos = [], set()
    for h in aceitas:
        prever = _prever_parede(*h["x"])
        tem = {(a[0], a[1]) for a in h["apoio"]}
        for j, p in enumerate(ctx["ps"]):
            prev = prever(p)
            for tipo, r, k, sig, dk in prev or []:
                if (j, tipo) in tem or not ALCANCE[0] <= r <= ALCANCE[1]:
                    continue
                e = _casar(ctx, j, r, k, sig, dk, set())
                if e is None or (j, e["pos"]) not in dono:
                    continue
                o, tipo_o, r_o = dono[(j, e["pos"])]
                if o is h or (h["id"], o["id"], j) in vistos:
                    continue
                vistos.add((h["id"], o["id"], j))
                out.append({"id": f"A{n0 + len(out) + 1}", "tipo": "retornos sobrepostos",
                            "hipoteses": [{**_descrever_hip("parede", o["x"]), "id": o["id"], "retorno": tipo_o},
                                          {**_descrever_hip("parede", h["x"]), "id": h["id"], "retorno": tipo}],
                            "poses": [ids[j]], "separacao_m": round(abs(r - r_o), 3), "resolvida": True,
                            "escolhida": None, "confirmadas": [0, 1], "superficies": [o["id"], h["id"]],
                            "eco": _eco_saida(ctx, j, e["pos"], tipo_o)["eco"],
                            "motivo": (f"na {ids[j]} os retornos de {o['id']} ({tipo_o}) e {h['id']} ({tipo}) chegam "
                                       f"juntos em {_txt(e['r'])} m: o eco sustenta só {o['id']}, e {h['id']} tem "
                                       "apoio em outras poses")})
    return out


# --------------------------------------------------------------------------- próxima posição
def _prever_hip(hip, pose, H):
    """Previsões [(tipo, r, kappa)] de uma hipótese (como sai em `ambiguidades`) numa pose (dict de saída), ou None se
    a pose ficar fora dela ou se a hipótese não for uma superfície só (o teto e as paredes possíveis de "teto ou
    parede" têm previsão própria, em _separar_teto)."""
    g = math.radians(pose.get("giro_graus", 0.0))
    p = {"x": pose.get("x", 0.0), "y": pose.get("y", 0.0), "g": g, "tx": -math.sin(g), "ty": math.cos(g),
         "sxy": 0.0, "sg": 0.0, "sh": 0.0, "h": (H - pose.get("z", 0.0)) if H else None}
    if hip.get("tipo") == "parede" and "angulo_graus" in hip:
        prev = _prever_parede(math.radians(hip["angulo_graus"]), hip["distancia_m"])(p)
    elif hip.get("tipo") == "objeto" and "posicao" in hip:
        prev = _prever_ponto(*hip["posicao"])(p)
    else:
        return None
    return None if prev is None else [(t, r, k) for t, r, k, _, _ in prev]


def _grade(grade):
    """Movimentos a avaliar: [(dx, dy, giro)] no referencial da P1, a partir da última pose."""
    if isinstance(grade, list):
        out = []
        for g in grade:
            if isinstance(g, dict):
                out.append((_num(g.get("dx")), _num(g.get("dy")), _num(g.get("giro_graus"))))
            elif isinstance(g, (list, tuple)) and len(g) >= 2:
                out.append((_num(g[0]), _num(g[1]), _num(g[2]) if len(g) > 2 else 0.0))
        return out
    passos = GRADE_M
    giros = GIROS_GRADE
    if isinstance(grade, dict):
        passos = tuple(_num(v) for v in grade.get("passos_m", GRADE_M))
        giros = tuple(_num(v) for v in grade.get("giros_graus", GIROS_GRADE))
    out = [(dx, dy, 0.0) for dx in passos for dy in passos if dx or dy]
    return out + [(0.0, 0.0, g) for g in giros if g]


def _rumo(dx, dy):
    """(0,25; 0) → "25 cm para a direita"; (0; −0,5) → "50 cm para trás"."""
    partes = []
    if dx:
        partes.append(f"{_cm(dx)} para a {'direita' if dx > 0 else 'esquerda'}")
    if dy:
        partes.append(f"{_cm(dy)} para {'a frente' if dy > 0 else 'trás'}")
    return " e ".join(partes)


def _instrucao(dx, dy, giro, p1):
    if giro:
        sentido = "anti-horário" if giro > 0 else "horário"
        return (f"Gire o celular {abs(giro):.0f}° no sentido {sentido} no mesmo lugar (visto de cima), sem tirar "
                "o centro dele da marca, e meça de novo.")
    return (f"Mova o celular {_rumo(dx, dy)} (de quem olha a tela com o topo do celular apontando para longe, "
            f"como na {p1}), mesma orientação, e marque o lugar com fita. Se não couber na mesa, use a maior distância "
            "que couber e informe a medida real.")


def _novo_id(poses):
    ids = {p.get("id") for p in poses}
    n = len(poses) + 1
    while f"P{n}" in ids:
        n += 1
    return f"P{n}"


def _separa(abertas, cand, H, resolucao_m):
    """Quais ambiguidades abertas a pose `cand` separa: as previsões das hipóteses diferem mais que 2·resolucao_m na
    distância, ou mais que K_SEPARA no kappa. Devolve (ids, separação em m, separação em kappa, quantas pela
    distância)."""
    separa, sep_r, sep_k, por_r = [], {}, {}, 0
    for a in abertas:
        prevs = [_prever_hip(h, cand, H) for h in a["hipoteses"]]
        if any(p is None for p in prevs):
            continue
        sr = sk = 0.0
        for u in range(len(prevs)):
            for v in range(u + 1, len(prevs)):
                for (_, ra, ka), (_, rb, kb) in zip(prevs[u], prevs[v]):
                    if ALCANCE[0] <= ra <= ALCANCE[1] or ALCANCE[0] <= rb <= ALCANCE[1]:
                        sr, sk = max(sr, abs(ra - rb)), max(sk, abs(ka - kb))
        sep_r[a["id"]], sep_k[a["id"]] = round(sr, 3), round(sk, 2)
        if sr > 2 * resolucao_m or sk > K_SEPARA:
            separa.append(a["id"])
            por_r += sr > 2 * resolucao_m
    return separa, sep_r, sep_k, por_r


def _paredes_da_ambiguidade(a):
    """As paredes que a ambiguidade teto ou parede ainda admite, de grau em grau: [(α em rad, D)], com D tirado do eco
    da pose de referência (todas as poses dela dão a mesma D, por construção)."""
    hip = next((h for h in a.get("hipoteses") or [] if h.get("tipo") == "parede"), None) or {}
    ref = a.get("referencia") or {}
    r = _num(ref.get("r"), None)
    if r is None:
        return []
    x, y = _num(ref.get("x")), _num(ref.get("y"))
    angs = set()
    for lo, hi in hip.get("angulos_graus") or []:
        n = int(round((_num(hi) - _num(lo)) / PASSO_PAREDE_GRAUS))
        for i in range(n + 1):
            angs.add(round(_ang(_num(lo) + i * PASSO_PAREDE_GRAUS), 6))  # ±180° uma vez só: sem lado preferido
    out = []
    for a in sorted(angs):
        al = math.radians(a)
        out.append((al, r + (-math.sin(al) * x + math.cos(al) * y)))
    return out


def _separar_teto(resultado, poses, amb, outras, resolucao_m):
    """Próxima posição para a ambiguidade teto ou parede (S21): andar na mesa, sem girar (girar no lugar não muda
    distância nenhuma), para onde mais paredes possíveis mudam de distância mais que 2·resolucao_m enquanto o teto fica
    igual. Separa de vez quando todas mudam; senão, é o passo que mais separa, e o perpendicular a ele separa o resto
    depois. Desempate: o menor passo, depois o que mais separa as outras ambiguidades abertas. None sem lugar livre."""
    paredes = _paredes_da_ambiguidade(amb)
    teto = next((h for h in amb.get("hipoteses") or [] if h.get("tipo") == "teto"), {})
    H = _num(teto.get("acima_da_mesa_m"), None)
    if not paredes or H is None:
        return None
    atual, p1 = poses[-1], poses[0].get("id", "P1")
    ocupados = [(_num(p.get("x")), _num(p.get("y"))) for p in poses]
    firmes = [{**w, "tipo": "parede"} for w in resultado.get("paredes") or [] if w.get("categoria") == "medida"]
    melhor = None
    for q, (dx, dy) in enumerate(PASSOS_TETO):
        cand = {"x": _num(atual.get("x")) + dx, "y": _num(atual.get("y")) + dy, "z": _num(atual.get("z")),
                "giro_graus": _num(atual.get("giro_graus"))}
        if any(math.hypot(cand["x"] - a, cand["y"] - b) < 0.05 for a, b in ocupados):
            continue
        if any(_prever_hip(w, cand, H) is None for w in firmes):
            continue  # a nova posição ficaria fora da sala
        h = H - cand["z"]
        difs = [abs(D - (-math.sin(al) * cand["x"] + math.cos(al) * cand["y"]) - h) for al, D in paredes]
        frac = sum(d > 2 * resolucao_m for d in difs) / len(difs)
        sep_o = _separa(outras, cand, H, resolucao_m)
        chave = (frac < 1.0, round(math.hypot(dx, dy), 6), -round(frac, 3), -len(sep_o[0]), q)
        if melhor is None or chave < melhor[0]:
            melhor = (chave, dx, dy, cand, frac, difs, sep_o)
    if melhor is None:
        return None
    _, dx, dy, cand, frac, difs, (sep_o, sep_r, sep_k, _) = melhor
    lados = (next((h for h in amb["hipoteses"] if h.get("tipo") == "parede"), {}).get("lados")) or []
    inicio = f"o eco de {_txt(H)} m pode ser o teto ou uma parede {_lados_txt(lados)}; andando {_rumo(dx, dy)}, "
    if frac >= 1.0:
        motivo = (f"separa {amb['id']}: " + inicio + "o teto fica na mesma distância e cada uma dessas paredes muda "
                  f"pelo menos {_cm(min(difs))}")
    else:
        restam = _lados_de(_intervalos([round(math.degrees(al), 3) for (al, _), d in zip(paredes, difs)
                                        if d <= 2 * resolucao_m]))
        motivo = (f"{amb['id']}: " + inicio + "o teto fica na mesma distância e as paredes que não ficam ao longo do "
                  f"caminho mudam. Uma parede {_lados_txt(restam)} também não mudaria: se o eco ficar igual, a posição "
                  f"seguinte é {'para a frente' if dx else 'para a direita'}")
    if sep_o:
        motivo += f"; também separa {', '.join(sep_o)}"
    return {"id": _novo_id(poses), "x": round(cand["x"], 3), "y": round(cand["y"], 3), "z": round(cand["z"], 3),
            "giro_graus": round(cand["giro_graus"], 1), "instrucao": _instrucao(dx, dy, 0.0, p1),
            "separa": ([amb["id"]] if frac >= 1.0 else []) + sep_o,
            "separacao_prevista_m": {amb["id"]: round(min(difs), 3), **sep_r}, "separacao_prevista_kappa": sep_k,
            "motivo": motivo, "movimento": {"dx_m": dx, "dy_m": dy, "giro_graus": 0.0}}


def _explorar(resultado, poses, n_ecos=0):
    """Sem ambiguidade aberta e com a sala ainda não determinada (teto não confirmado ou menos de duas paredes
    medidas): andar na mesa, sem girar. O teto fica na mesma distância e uma parede muda até o deslocamento inteiro;
    as de lado (eco quase sem kappa, como o do teto) mudam mais andando de lado. Foi o caso da P1 real de 11/12: só a
    banda de 16–20,5 kHz, kappas pouco confiáveis e um candidato a teto que podia ser parede (S20). Com duas ou mais
    poses, anda no eixo em que elas menos andaram, até a P5 (MAX_POSES_EXPLORAR), e só se alguma pose viu teto: sem
    isso (as cenas de refletores do dono), nada ambíguo quer dizer que o que havia para separar já foi separado. Sem
    ecos, andar não ajuda (falta sinal). None quando a sala já está determinada ou não há lugar novo."""
    teto_d = resultado.get("teto") or {}
    teto = teto_d.get("acima_da_mesa_m")
    medidas = [w for w in resultado.get("paredes") or [] if w.get("categoria") == "medida"]
    if n_ecos < 3 or (teto is not None and len(medidas) >= 2) or len(poses) >= MAX_POSES_EXPLORAR:
        return None
    if len(poses) > 1 and teto is None and not teto_d.get("propostos"):
        return None
    atual, p1 = poses[-1], poses[0].get("id", "P1")
    ocupados = [(_num(p.get("x")), _num(p.get("y"))) for p in poses]
    ex = max(abs(x - ocupados[0][0]) for x, _ in ocupados)
    ey = max(abs(y - ocupados[0][1]) for _, y in ocupados)
    for passo in EXPLORAR_M:
        de_lado = [(passo, 0.0), (-passo, 0.0)]
        frente = [(0.0, passo), (0.0, -passo)]
        for dx, dy in (frente + de_lado if ey < ex else de_lado + frente):
            x, y = _num(atual.get("x")) + dx, _num(atual.get("y")) + dy
            if any(math.hypot(x - a, y - b) < 0.05 for a, b in ocupados):
                continue
            falta = ("o teto não foi confirmado" if teto is None else "o teto está confirmado") + \
                    (f" e só {len(medidas)} parede(s) medida(s)" if medidas else " e nenhuma parede foi medida")
            rumo = "de lado" if dx else ("para a frente" if dy > 0 else "para trás")
            return {"id": _novo_id(poses), "x": round(x, 3), "y": round(y, 3), "z": round(_num(atual.get("z")), 3),
                    "giro_graus": round(_num(atual.get("giro_graus")), 1), "instrucao": _instrucao(dx, dy, 0.0, p1),
                    "separa": [], "separacao_prevista_m": {}, "separacao_prevista_kappa": {}, "exploracao": True,
                    "motivo": (f"a sala ainda não está determinada ({falta}) e nada ficou ambíguo entre hipóteses: "
                               f"andando {_cm(passo)} {rumo}, a distância do teto fica igual e a de cada parede muda "
                               "até isso, o que separa teto de parede e mostra quais ecos são das paredes "
                               + ("de lado" if dx else "da frente e de trás")),
                    "movimento": {"dx_m": dx, "dy_m": dy, "giro_graus": 0.0}}
    return None


def proxima_posicao(resultado, grade=None, resolucao_m=RESOLUCAO_M, n_ecos=0):
    """A próxima pose que mais separa as ambiguidades não resolvidas (previsões das hipóteses diferem mais que
    2·resolucao_m, ou o kappa previsto difere mais que K_SEPARA), na mesma mesa: grade de deslocamentos a partir da
    última pose, mesma orientação, mais girar ±90° no lugar. Desempate: separar pela distância (mais precisa que o
    kappa) e o menor deslocamento. A ambiguidade teto ou parede vem antes (sem teto, parede só com três poses):
    _separar_teto. Sem ambiguidade aberta, mas com a sala ainda não determinada, andar (_explorar); None quando ela já
    está determinada."""
    abertas = [a for a in (resultado or {}).get("ambiguidades") or [] if not a.get("resolvida")]
    poses = (resultado or {}).get("poses") or []
    if not poses:
        return None
    teto_amb = next((a for a in abertas if a.get("tipo") == "teto ou parede"), None)
    if teto_amb is not None:
        abertas = [a for a in abertas if a is not teto_amb]
        prox = _separar_teto(resultado, poses, teto_amb, abertas, resolucao_m)
        if prox is not None:
            return prox
    if not abertas:
        return _explorar(resultado, poses, n_ecos)
    atual, p1 = poses[-1], poses[0].get("id", "P1")
    H = ((resultado.get("teto") or {}).get("acima_da_mesa_m"))
    firmes = [{**w, "tipo": "parede"} for w in resultado.get("paredes") or [] if w.get("categoria") == "medida"]
    melhor = None
    for q, (dx, dy, giro) in enumerate(_grade(grade)):
        cand = {"x": atual.get("x", 0.0) + dx, "y": atual.get("y", 0.0) + dy, "z": atual.get("z", 0.0),
                "giro_graus": _ang(atual.get("giro_graus", 0.0) + giro)}
        if any(_prever_hip(w, cand, H) is None for w in firmes):
            continue  # a nova posição ficaria fora da sala
        separa, sep_r, sep_k, por_r = _separa(abertas, cand, H, resolucao_m)
        desloc = math.hypot(dx, dy)
        chave = (-len(separa), -por_r, round(desloc, 6), abs(giro), -dx, -dy, q)
        if melhor is None or chave < melhor[0]:
            melhor = (chave, dx, dy, giro, cand, separa, sep_r, sep_k)
    if melhor is None:
        return None
    _, dx, dy, giro, cand, separa, sep_r, sep_k = melhor
    if separa:
        motivo = (f"separa {', '.join(separa)}: na nova posição as hipóteses de cada uma preveem ecos diferentes "
                  f"(mais de {_txt(2 * resolucao_m * 100, 0)} cm na distância"
                  + (f" ou mais de {_txt(K_SEPARA, 1)} no kappa" if giro else "") + "); é o menor movimento da grade "
                  "que separa tantas")
    else:
        motivo = ("nenhum movimento da grade separa as ambiguidades abertas além da resolução: este é o que mais se "
                  "aproxima; uma distância maior ou outra altura pode ser preciso")
    return {"id": _novo_id(poses), "x": round(cand["x"], 3), "y": round(cand["y"], 3), "z": round(cand["z"], 3),
            "giro_graus": round(cand["giro_graus"], 1), "instrucao": _instrucao(dx, dy, giro, p1), "separa": separa,
            "separacao_prevista_m": sep_r, "separacao_prevista_kappa": sep_k, "motivo": motivo,
            "movimento": {"dx_m": dx, "dy_m": dy, "giro_graus": giro}}
