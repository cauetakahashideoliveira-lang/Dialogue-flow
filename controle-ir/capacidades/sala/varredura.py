"""Sonar da sala, parte da varredura: vários disparos (padrão 5) por posição do celular, uma previsão com cada disparo
sozinho e uma acumulada depois de cada captura, e a calibração do aparelho (fundo, atraso, faixas, ganho automático).

Um só processo toca e grava durante o ensaio: o trabalhador destacado (`principal.py --trabalho <pedido.json>`), com
uma trava que também barra o `medir`. Antes de cada disparo ele confere ~/.controle-ir/PARAR (só lê) e o pedido de
parada (acao=parar); o volume volta ao de antes no fim, mesmo com erro. O volume nunca passa de 70 % do máximo e
nunca sobe sozinho para compensar eco fraco: disparo fraco é registrado como inválido, com o motivo.

Registros (reproduzíveis) em ~/.controle-ir/medicoes/sala/varreduras/<sessao>/<pose>/:
  pedido.json        parâmetros e condições (temperatura, velocidade do som, volume, orientação, sinal)
  ruido.json         o fundo antes dos disparos, gravado sem tocar nada
  disparo-<id>.json  cada captura: instante, validade e motivo, gravador, ecos das duas bandas, faixas
  disparo-<id>.npz   a resposta compacta (disparos.salvar_resposta), para inspecionar e ver o que mudou
  estados.json       previsões individuais e acumuladas, na ordem dos disparos válidos
  tabela.md          as mesmas previsões numa tabela
  estado.json        andamento (o trabalhador escreve; acao=estado lê)
  avaliacao.json     só depois, com o gabarito (acao=avaliar): a resposta certa nunca entra antes da previsão gravada
O estado k depende só dos disparos válidos 1…k: acao=refazer recalcula a partir dos arquivos e confere com o guardado.
"""
import glob
import json
import math
import os
import signal
import statistics
import subprocess
import sys
import time

import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
VOLUME_PADRAO, VOLUME_MAX = 0.6, 0.7
DISPAROS_PADRAO, DISPAROS_MAX = 5, 15
EXTRAS_PADRAO = 2            # tentativas a mais quando um disparo sai inválido (cada uma ganha id novo)
MARGEM_MS = 1200             # o gravador segue gravando isso depois do fim do som (Eco.java)
LATENCIA_S = (0.45, 0.95)    # atraso tocar→gravar aceito: 0,5 s de espera do gravador + saída (0,62–0,69 s no POCO)
SALTO_S = 0.02               # o atraso de um disparo não pode fugir mais que isso da mediana dos anteriores
SNR_MIN_DB = 15.0            # som direto acima do ruído na banda principal
PAUSA_S = (0.3, 3.0)         # pausa entre disparos: queda da reverberação até o fundo, dentro destes limites
RUIDO_S = 2.0                # gravação do fundo, sem som
FAIXAS_RUIDO = ((2000, 5000), (5000, 9000), (9000, 14000), (14000, 20500), (16000, 20500))
TOL_M = 0.02                 # mudança menor que isso entre dois estados não conta como informação nova
ESPERA_MAX_S = 140           # a Central corta a chamada em 170 s
LADOS = ("frente", "fundo", "esquerda", "direita")
_MODS = {}


# --------------------------------------------------------------------------- arquivos
def ler_json(caminho, padrao=None):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def gravar_json(caminho, o):
    """Grava de uma vez (arquivo temporário + troca): quem lê no meio nunca vê meio arquivo."""
    tmp = f"{caminho}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False)
    os.replace(tmp, caminho)


def copia(o):
    """Cópia pelo JSON: o que entra nos estados é exatamente o que fica no disco (refazer dá o mesmo)."""
    return json.loads(json.dumps(o, ensure_ascii=False))


def modulo(P, nome):
    """disparos.py, poses.py e modelo3d.py, carregados uma vez (None se o arquivo não existir)."""
    if nome not in _MODS:
        _MODS[nome] = P._mod(nome) if os.path.exists(os.path.join(AQUI, nome + ".py")) else None
    return _MODS[nome]


def raiz(P):
    return os.path.join(P.MEDICOES, "varreduras")


def pasta_pose(P, sessao, pose):
    return os.path.join(raiz(P), sessao, pose)


def blocos(E, modo):
    """rapido (padrão): as duas varreduras, que dão a geometria (~15 s de som); completo: + o trem de chirps, que
    procura o que se mexe dentro de cada captura (~23 s)."""
    return list(E.BLOCOS_COMPLETO) if modo == "completo" else list(E.BLOCOS_COMPLETO[:2])


def _db(v):
    return 20.0 * math.log10(max(float(v), 1e-9))


# --------------------------------------------------------------------------- trava e parada
def _arq_trava(P):
    return os.path.join(P.TMP, "sonar.trava")


def _arq_parar(P):
    return os.path.join(P.TMP, "parar-varredura")


def _vivo(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except PermissionError:
        return True
    except (OSError, ValueError, TypeError):
        return False


def trava_ocupada(P):
    """Quem controla o som agora ({pid, tipo, sessao, desde}) ou None. A trava de processo morto é descartada."""
    caminho = _arq_trava(P)
    if not os.path.exists(caminho):
        return None
    t = ler_json(caminho)
    if t is None:  # sendo escrita agora: vale como ocupada por alguns segundos
        try:
            if time.time() - os.path.getmtime(caminho) < 10:
                return {"tipo": "?", "pid": None}
        except OSError:
            return None
    elif _vivo(t.get("pid")):
        return t
    try:
        os.remove(caminho)
    except OSError:
        pass
    return None


def pegar_trava(P, tipo, sessao=None):
    """Reserva o som e o microfone para este processo. False se outro já tem."""
    os.makedirs(P.TMP, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(_arq_trava(P), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            if trava_ocupada(P):
                return False
            continue
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"pid": os.getpid(), "tipo": tipo, "sessao": sessao, "desde": round(time.time())}, f)
        return True
    return False


def passar_trava(P, pid):
    """O pai pega a trava e a entrega ao trabalhador que abriu."""
    t = ler_json(_arq_trava(P), {})
    t["pid"] = pid
    gravar_json(_arq_trava(P), t)


def soltar_trava(P):
    t = ler_json(_arq_trava(P))
    if t is not None and t.get("pid") not in (None, os.getpid()) and _vivo(t.get("pid")):
        return
    try:
        os.remove(_arq_trava(P))
    except OSError:
        pass


def deve_parar(P):
    """O freio geral do dono (~/.controle-ir/PARAR, só lido) ou o pedido de parada desta capacidade."""
    if os.path.exists(os.path.join(P.BASE, "PARAR")):
        return "PARAR existe em ~/.controle-ir"
    if os.path.exists(_arq_parar(P)):
        return "pedido de parada"
    return None


# --------------------------------------------------------------------------- fundo, validade e pausa
def analisar_ruido(d, taxa):
    """Gravação sem som → nível por canal e por faixa (dBFS) e se os dois canais são microfones diferentes."""
    corte = int(0.3 * taxa)  # o começo pega a abertura do microfone
    x = d[corte:] if len(d) > 2 * corte else d
    out = {"duracao_s": round(len(d) / taxa, 2), "canais": int(d.shape[1]), "por_canal": []}
    f = np.fft.rfftfreq(len(x), 1.0 / taxa)
    for m in range(d.shape[1]):
        v = x[:, m] - np.mean(x[:, m])
        rms = float(np.sqrt(np.mean(v ** 2)))
        espec = np.abs(np.fft.rfft(v)) ** 2
        total = float(np.sum(espec)) or 1e-30
        faixas = {}
        for lo, hi in FAIXAS_RUIDO:
            frac = float(np.sum(espec[(f >= lo) & (f < hi)])) / total
            faixas[f"{lo / 1000:g}-{hi / 1000:g} kHz"] = round(_db(rms * math.sqrt(frac)), 1)
        out["por_canal"].append({"rms_dbfs": round(_db(rms), 1), "pico_dbfs": round(_db(np.max(np.abs(v))), 1),
                                 "faixas_dbfs": faixas})
    if d.shape[1] >= 2:
        a, b = x[:, 0] - np.mean(x[:, 0]), x[:, 1] - np.mean(x[:, 1])
        den = math.sqrt(float(np.sum(a * a)) * float(np.sum(b * b))) or 1e-30
        rho = float(np.sum(a * b)) / den
        out["correlacao_canais"] = round(rho, 3)
        out["canais_independentes"] = bool(abs(rho) < 0.95)
    return out


def validar(info, r, n_sinal, taxa, latencias=(), config=None):
    """Confere um ciclo: gravador, amostras perdidas, saturação, mesma configuração de áudio, sincronia (atraso
    na faixa e perto dos anteriores) e som direto acima do ruído. Devolve (válido, motivos)."""
    if info.get("erro"):
        return False, ["gravador: " + str(info["erro"])[:160]]
    motivos = []
    esperado = n_sinal + taxa // 2 + taxa * MARGEM_MS // 1000
    if info.get("quadros") is not None and info["quadros"] < esperado:
        motivos.append(f"perdeu amostras: {info['quadros']} de {esperado} quadros")
    if info.get("tocado") is not None and info["tocado"] < n_sinal:
        motivos.append(f"o alto-falante tocou {info['tocado']} de {n_sinal} quadros")
    sat = info.get("saturadas") or []
    if sat and max(sat) > 0:
        motivos.append(f"o microfone saturou ({max(sat)} amostras no limite)")
    av = str(info.get("avisos") or "")
    if "read " in av or "write " in av or "não começou" in av:
        motivos.append("o gravador avisou: " + av[:120])
    for k in ("fonte", "canais", "taxa"):
        if config and info.get(k) != config.get(k):
            motivos.append(f"a configuração de áudio mudou ({k}: {config.get(k)} → {info.get(k)})")
    if r is None:
        motivos.append("sem análise")
        return False, motivos
    lat = r.get("deslocamento_s")
    if lat is None or not LATENCIA_S[0] <= lat <= LATENCIA_S[1]:
        motivos.append(f"atraso de {lat} s fora da faixa esperada: sincronia perdida")
    elif latencias:
        ref = statistics.median(latencias)
        if abs(lat - ref) > SALTO_S:
            motivos.append(f"sincronia: atraso de {lat * 1000:.1f} ms contra {ref * 1000:.1f} ms dos anteriores")
    q = ((r.get("bandas") or {}).get(r.get("principal") or "") or {}).get("qualidade") or {}
    if q.get("ref_snr_db") is not None and q["ref_snr_db"] < SNR_MIN_DB:
        motivos.append(f"som direto fraco: {q['ref_snr_db']} dB acima do ruído (mínimo {SNR_MIN_DB:.0f} dB)")
    return not motivos, motivos


def pausa(rt60, snr_db):
    """Tempo para a reverberação cair até o fundo: RT60 × (som direto acima do ruído)/60 dB, com 20 % de folga."""
    if not rt60:
        return 1.0
    queda = max(20.0, min(float(snr_db or 60.0), 90.0))
    return round(max(PAUSA_S[0], min(PAUSA_S[1], 1.2 * float(rt60) * queda / 60.0)), 2)


# --------------------------------------------------------------------------- previsões (individual e acumulada)
def _r(bandas, principal, rt60, mov):
    """Ecos por banda → o formato do eco.analisar que principal.interpretar recebe."""
    br = {n: {"ecos": e} for n, e in bandas.items()}
    br.setdefault(principal, {"ecos": []})["qualidade"] = {"rt60_s": rt60}
    return {"ecos": br[principal]["ecos"], "bandas": br, "principal": principal, "mov": {"picos": mov} if mov else None}


def _candidato(c):
    """O essencial de um candidato da geometria (as chaves que existirem)."""
    out = {k: c[k] for k in ("explica", "cobertura", "concordancia", "pontos", "apoio", "h", "ecos_de_objeto")
           if k in c}
    par = c.get("paredes")
    if isinstance(par, dict):
        out["paredes_m"] = {k: (round(v[0], 2) if isinstance(v, (list, tuple)) and v else v) for k, v in par.items()}
    if c.get("nao_explicados") is not None:
        n = c["nao_explicados"]
        out["nao_explicados"] = len(n) if isinstance(n, list) else n
    return out


def prever(P, bandas, principal, rt60, mov, altura, bt, nulo):
    """Uma previsão completa a partir de ecos (de um disparo ou fundidos): teto, paredes, medidas, objetos, pessoas,
    encaixe e, quando a geometria tem, os candidatos de sala e o veredito."""
    r = _r(copia(bandas), principal, rt60, mov)
    out, _ = P.interpretar(r, altura, copia(bt) if bt else None, nulo)
    G = P.G
    teto = G.achar_teto(r["ecos"]) if r["ecos"] else None
    if teto and hasattr(G, "candidatos"):
        cands = G.candidatos(r["ecos"], teto, k=3)
        out["candidatos"] = [_candidato(c) for c in cands or []]
        if hasattr(G, "veredito"):
            out["veredito"] = G.veredito(cands)
    return copia(out)


def lados_por_kappa(ka):
    """{vaga: lado físico} de uma sala-caixa cuja vaga A tem kappa ka: a mesma regra de modelo3d.lados_por_kappa
    (frente = kappa maior, fundo = a oposta, esquerda = a lateral de kappa maior; numa posição só, esquerda e direita
    são convenção, a mesma em todos os disparos)."""
    ka = max(-1.0, min(1.0, float(ka)))
    s = math.sqrt(max(0.0, 1 - ka * ka))
    kappas = {"A": ka, "B": -ka, "C": s, "D": -s}
    ordem = sorted("ABCD", key=lambda v: -kappas[v])
    return {ordem[0]: "frente", ordem[1]: "esquerda", ordem[2]: "direita", ordem[3]: "fundo"}


def lados_fisicos(paredes):
    """{lado: parede da geometria} pelo lado físico. As vagas A–D não servem de rótulo entre disparos: A é a parede
    que prendeu a caixa e pode ser a de trás num disparo e a da frente no outro (regressão S17: a tabela e o erro
    contra a trena trocavam frente e fundo)."""
    por = {p.get("vaga"): p for p in paredes or [] if p.get("vaga")}
    a = por.get("A") or {}
    if a.get("kappa") is None:
        return {}
    return {lado: por.get(v) or {"vaga": v, "distancia_m": None, "confianca": "nao_vista"}
            for v, lado in lados_por_kappa(a["kappa"]).items()}


def resumo(out):
    """Linha da tabela: teto, cada parede pelo lado físico (frente, fundo, esquerda, direita), área, escore e
    veredito."""
    if not out:
        return None
    lados = lados_fisicos(out.get("paredes"))
    med = out.get("medidas") or {}
    c0 = (out.get("candidatos") or [{}])[0]
    v = out.get("veredito") or {}
    linha = {"teto_m": (out.get("teto") or {}).get("r")}
    for n in LADOS:
        p = lados.get(n) or {}
        linha[n] = p.get("distancia_m")
        linha["conf_" + n] = p.get("confianca", "nao_vista")
    linha.update({"area_m2": (med.get("area_m2") or {}).get("estimativa"),
                  "p_acaso": (out.get("encaixe") or {}).get("p_acaso"),
                  "explica": c0.get("explica"), "concordancia": c0.get("concordancia"),
                  "veredito": v.get("conclusao") or v.get("veredito") if isinstance(v, dict) else v})
    if out.get("movimento"):
        linha["movimento"] = out["movimento"].get("conclusao") or out["movimento"].get("nivel")
    return linha


def individual(P, pedido, reg):
    """Previsão só com este disparo."""
    q = (reg.get("qualidade") or {}).get(reg.get("principal") or "") or {}
    return prever(P, reg.get("bandas") or {}, reg.get("principal") or "au", q.get("rt60_s"), reg.get("mov"),
                  pedido["altura_mesa"], pedido.get("bluetooth"), pedido.get("nulo", 24))


def _fundir_bandas(D, validos, metodo):
    bandas, trilhas = {}, {}
    nomes = sorted({n for v in validos for n in (v.get("bandas") or {})})
    for n in nomes:
        f = D.fundir([copia((v.get("bandas") or {}).get(n) or []) for v in validos], metodo=metodo)
        bandas[n], trilhas[n] = f.get("ecos") or [], f.get("trilhas") or []
    return bandas, trilhas


def _respostas(D, pasta, validos):
    """As respostas compactas dos disparos (para o movimento entre disparos), na ordem."""
    out = []
    for v in validos:
        arq = os.path.join(pasta, v.get("resposta") or "")
        if not v.get("resposta") or not os.path.exists(arq):
            return None
        out.append(D.ler_resposta(arq))
    return out


def movimento(P, D, pasta, validos):
    """O que mudou entre os disparos 1…k (parte estável + resíduos): nunca conclui "sala vazia"."""
    if D is None or not hasattr(D, "mudancas") or len(validos) < 2:
        return None
    resp = _respostas(D, pasta, validos)
    if resp is None:
        return {"conclusao": "sem as respostas guardadas"}
    tempos = [v["t_disparo_ms"] / 1000.0 for v in validos]
    return copia(D.mudancas(resp, tempos))


def acumulado(P, D, pedido, validos, pasta, metodo="mediana", nulo=None, com_movimento=True):
    """Previsão com os disparos válidos 1…k fundidos (associação entre disparos + fusão do disparos.py)."""
    bandas, trilhas = _fundir_bandas(D, validos, metodo)
    principal = validos[-1].get("principal") or "au"
    rts = [((v.get("qualidade") or {}).get(principal) or {}).get("rt60_s") for v in validos]
    rts = [x for x in rts if x]
    out = prever(P, bandas, principal, round(statistics.median(rts), 3) if rts else None, None,
                 pedido["altura_mesa"], pedido.get("bluetooth"), pedido.get("nulo", 24) if nulo is None else nulo)
    ecos = bandas.get(principal) or []
    out["fusao"] = {"metodo": metodo, "disparos": len(validos), "ecos": len(ecos),
                    "repetiveis": sum(1 for e in ecos if e.get("repetivel")),
                    "trilhas": sum(len(t) for t in trilhas.values()),
                    "trilhas_fora": sum(1 for t in trilhas.get(principal) or [] if not t.get("nos_ecos", True))}
    out["ecos_fundidos"] = [{k: e[k] for k in ("r", "kappa", "nivel", "apoio", "n", "mad_m", "repetivel") if k in e}
                            for e in sorted(ecos, key=lambda e: -e.get("nivel", 0))[:30]]
    if com_movimento:
        mv = movimento(P, D, pasta, validos)
        if mv is not None:
            out["movimento"] = mv
    return copia(out)


def calcular_estados(P, pedido, validos, pasta):
    """Estados 1…k a partir dos disparos válidos guardados: o mesmo cálculo da varredura (refazer usa este)."""
    D = modulo(P, "disparos")
    est = {"individuais": [], "acumulados": [], "acumulados_media": []}
    for k in range(1, len(validos) + 1):
        est["individuais"].append(individual(P, pedido, validos[k - 1]))
        if D is not None:
            est["acumulados"].append(acumulado(P, D, pedido, validos[:k], pasta))
            est["acumulados_media"].append(acumulado(P, D, pedido, validos[:k], pasta, "media", nulo=0,
                                                     com_movimento=False))
    return est


# --------------------------------------------------------------------------- o que cada disparo acrescentou
def _val(linha, chave):
    return None if not linha else linha.get(chave)


def _n(v):
    """Distância para texto em português (2.064 → "2,06")."""
    return f"{v:.2f}".replace(".", ",")


def efeito_ultimo(individuais, acumulados, tol=TOL_M):
    """Sem gabarito: o que a última captura fez com a estimativa acumulada, por grandeza (teto e cada lado).
    'não acrescentou' = mudou menos que tol; senão diz se afastou ou aproximou do que o 1º disparo sozinho dizia."""
    if len(acumulados) < 2 or not individuais:
        return None
    p1, ant, fim = resumo(individuais[0]), resumo(acumulados[-2]), resumo(acumulados[-1])
    out = {}
    for ch in ("teto_m",) + LADOS:
        a, b, p = _val(ant, ch), _val(fim, ch), _val(p1, ch)
        if a is None and b is None:
            out[ch] = "sem estimativa"
        elif a is None:
            out[ch] = f"apareceu agora ({_n(b)} m)"
        elif b is None:
            out[ch] = f"sumiu (era {_n(a)} m)"
        elif abs(b - a) < tol:
            out[ch] = "não acrescentou informação"
        elif p is not None and abs(b - p) > abs(a - p):
            out[ch] = f"afastou do 1º disparo ({_n(p)} → {_n(b)} m): corrige o 1º se ele estava errado"
        else:
            out[ch] = f"aproximou do 1º disparo ({_n(p)} m; {_n(a)} → {_n(b)} m): reforça o 1º, certo ou errado"
    return out


# --------------------------------------------------------------------------- um ciclo de toca-e-grava
def _gravacao(P, ctx, x):
    """Toca x e grava (a gravação começa 0,5 s antes do som, no Eco.java). Devolve (info, dados ou None)."""
    E = P.E
    os.makedirs(P.TMP, exist_ok=True)
    wav = os.path.join(P.TMP, f"varredura-{os.getpid()}.wav")
    t0 = time.time()
    info = P.gravar(x, ctx["tela"], wav)
    info.setdefault("t_play_ms", int(t0 * 1000))
    info["t_fim_ms"] = int(time.time() * 1000)
    d = None
    try:
        if "erro" not in info:
            d, taxa = E.ler_wav(wav)
            if taxa != E.TAXA:
                info["erro"], d = f"o gravador abriu a {taxa} Hz", None
    finally:
        try:
            os.remove(wav)
        except OSError:
            pass
    return info, d


def disparo(P, ctx, pasta, x, tentativa, sufixo=""):
    """Um ciclo completo: grava, analisa, guarda a resposta compacta e confere. Devolve o registro do disparo."""
    E = P.E
    D = modulo(P, "disparos")
    info, d = _gravacao(P, ctx, x)
    reg = {"id": f"{ctx['pose']}-d{tentativa}{sufixo}", "tentativa": tentativa, "pose": ctx["pose"],
           "t_disparo_ms": info.get("t_play_ms"), "t_gravacao_ms": info.get("t_rec_ms"),
           "t_fim_ms": info.get("t_fim_ms"),
           "gravador": {k: info.get(k) for k in ("fonte", "canais", "taxa", "quadros", "tocado", "pico", "saturadas",
                                                 "efeitos", "avisos", "erro", "mics", "rota_mic", "rota_alto")
                        if info.get(k) is not None}}
    r = None
    if d is not None:
        r = E.analisar(d, ctx["agenda"], E.TAXA, ctx["blocos"], ctx["c"], ctx["l_mic"], ctx["delta"])
        reg.update({"atraso_s": r.get("deslocamento_s"), "ambiente_dbfs": r.get("ambiente_dbfs"),
                    "pico_dbfs": r.get("pico_dbfs"), "principal": r.get("principal"),
                    "bandas": {n: b["ecos"] for n, b in r["bandas"].items() if "ecos" in b},
                    "qualidade": {n: b["qualidade"] for n, b in r["bandas"].items() if "qualidade" in b},
                    "mov": (r.get("mov") or {}).get("picos")})
        if D is not None and hasattr(D, "analisar_faixas"):
            try:
                fx = D.analisar_faixas(d, ctx["agenda"], E.TAXA, ctx["blocos"], ctx["c"],
                                       deslocamento_s=r.get("deslocamento_s"))
                if hasattr(D, "salvar_resposta"):
                    nome = f"disparo-{reg['id']}.npz"
                    D.salvar_resposta(fx, os.path.join(pasta, nome))
                    reg["resposta"] = nome
                reg["faixas"] = copia(D.resumo_faixas(fx) if hasattr(D, "resumo_faixas") else
                                      {k: v for k, v in fx.items() if k in ("sistema", "insuficientes")})
            except Exception as e:  # noqa: BLE001 — a análise por faixa não derruba o disparo
                reg["faixas"] = {"erro": str(e)[:200]}
    valido, motivos = validar(info, r, len(x), E.TAXA, ctx["latencias"], ctx.get("config"))
    reg["valido"], reg["motivos"] = valido, motivos
    return copia(reg)


# --------------------------------------------------------------------------- o trabalho (processo destacado)
def _estado(pasta, est, **mais):
    est.update(mais, atualizado=round(time.time()))
    gravar_json(os.path.join(pasta, "estado.json"), est)


def _ctx(P, pedido):
    E = P.E
    bl = blocos(E, pedido.get("modo", "rapido"))
    x, agenda = E.montar_sinal(bl)
    return {"pose": pedido["pose"]["id"], "blocos": bl, "agenda": agenda, "x": x, "c": pedido["c_m_s"],
            "l_mic": pedido.get("l_mic", E.L_MIC), "delta": pedido.get("delta_mic", 0.0), "latencias": [],
            "config": None, "tela": P._tela()}


def _volume(P, nivel):
    if nivel is not None:
        try:
            subprocess.run(["termux-volume", "music", str(nivel)], capture_output=True, timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired):
            pass


def _ruido(P, ctx, pasta):
    info, d = _gravacao(P, ctx, np.zeros((int(RUIDO_S * P.E.TAXA), 2)))
    out = {"gravador": {k: info.get(k) for k in ("fonte", "canais", "taxa", "efeitos", "erro", "mics", "rota_mic")
                        if info.get(k) is not None}}
    if d is not None:
        out.update(analisar_ruido(d, P.E.TAXA))
    gravar_json(os.path.join(pasta, "ruido.json"), out)
    return out


def executar(P, pedido, pasta):
    """Ruído de fundo e depois os disparos, um por vez, com as previsões depois de cada captura válida."""
    D = modulo(P, "disparos")
    ctx = _ctx(P, pedido)
    n, extras = pedido["disparos"], pedido.get("extras", EXTRAS_PADRAO)
    est = {"tipo": "varredura", "sessao": pedido["sessao"], "pose": ctx["pose"], "pid": os.getpid(),
           "inicio": round(time.time()), "fase": "preparando", "feitos": 0, "previstos": n, "invalidos": []}
    _estado(pasta, est)
    estados = {"individuais": [], "acumulados": [], "acumulados_media": [], "ids": []}
    validos, antes = [], pedido.get("volume_antes")
    motivo = deve_parar(P)
    if motivo:
        _estado(pasta, est, fase="parado", motivo=motivo)
        return est
    try:
        _volume(P, pedido.get("volume_usado"))
        _estado(pasta, est, fase="ruído de fundo")
        ruido = _ruido(P, ctx, pasta)
        if ruido.get("gravador", {}).get("erro"):
            _estado(pasta, est, fase="erro", erro="gravador: " + str(ruido["gravador"]["erro"])[:200])
            return est
        fim_ant, alvo_pausa, tentativa = time.time(), 1.0, 0
        while len(validos) < n and tentativa < n + extras:
            motivo = deve_parar(P)
            if motivo:
                _estado(pasta, est, fase="parado", motivo=motivo)
                break
            falta = alvo_pausa - (time.time() - fim_ant)
            if falta > 0:
                time.sleep(falta)
            tentativa += 1
            _estado(pasta, est, fase=f"disparo {len(validos) + 1} de {n} (tentativa {tentativa})")
            inicio = time.time()
            reg = disparo(P, ctx, pasta, ctx["x"], tentativa)
            reg["pausa_antes_s"] = round(inicio - fim_ant, 2) if tentativa > 1 else None
            fim_ant = (reg.get("t_fim_ms") or time.time() * 1000) / 1000.0
            if reg["valido"]:
                reg["ordem"] = len(validos) + 1
                if ctx["config"] is None:
                    ctx["config"] = {k: reg["gravador"].get(k) for k in ("fonte", "canais", "taxa")}
                ctx["latencias"].append(reg["atraso_s"])
                q = (reg.get("qualidade") or {}).get(reg.get("principal") or "") or {}
                alvo_pausa = pausa(q.get("rt60_s"), q.get("ref_snr_db"))
                validos.append(reg)
            else:
                est["invalidos"].append({"id": reg["id"], "motivos": reg["motivos"]})
            gravar_json(os.path.join(pasta, f"disparo-{reg['id']}.json"), reg)
            if reg["valido"]:
                estados["ids"].append(reg["id"])
                estados["individuais"].append(individual(P, pedido, reg))
                if D is not None:
                    estados["acumulados"].append(acumulado(P, D, pedido, validos, pasta))
                    estados["acumulados_media"].append(acumulado(P, D, pedido, validos, pasta, "media", nulo=0,
                                                                 com_movimento=False))
                gravar_json(os.path.join(pasta, "estados.json"), estados)
                est["feitos"] = len(validos)
            _estado(pasta, est)
    finally:
        _volume(P, antes)
    depois = P.orientacao()
    final = finalizar(P, pedido, pasta, estados, validos, depois)
    _estado(pasta, est, fase="fim" if est.get("fase") not in ("parado", "erro") else est["fase"],
            final=bool(final))
    return est


def finalizar(P, pedido, pasta, estados, validos, depois=None):
    """Depois dos disparos: comparação A/B/C, efeito do último disparo, tabela.md e o modelo 3D da sala."""
    if not validos:
        return None
    D = modulo(P, "disparos")
    avisos = []
    g0, g1 = (pedido.get("orientacao") or {}).get("giro_graus"), (depois or {}).get("giro_graus")
    if g0 is not None and g1 is not None and abs(((g1 - g0 + 180) % 360) - 180) > 5:
        avisos.append("o celular girou durante a varredura: as direções ficam menos confiáveis")
    fim = {"disparos_validos": len(validos), "ids": estados["ids"], "avisos": avisos, "orientacao_depois": depois}
    if D is not None and len(validos) >= 2:
        fim["comparacao"] = {
            "A_primeiro_disparo": resumo(estados["individuais"][0]),
            "B_media_simples": resumo(estados["acumulados_media"][-1]),
            "C_mediana_associada": resumo(estados["acumulados"][-1]),
            "C_ponderada": resumo(acumulado(P, D, pedido, validos, pasta, "ponderada", nulo=0,
                                            com_movimento=False))}
        fim["efeito_ultimo"] = efeito_ultimo(estados["individuais"], estados["acumulados"])
    final_out = (estados["acumulados"] or estados["individuais"])[-1]
    try:
        fim["modelo3d"] = modelo3d_da_varredura(P, pedido, final_out, pasta)
    except Exception as e:  # noqa: BLE001 — sem teto ou paredes não há 3D; a varredura vale do mesmo jeito
        fim["modelo3d"] = {"erro": str(e)[:200]}
    gravar_json(os.path.join(pasta, "final.json"), fim)
    with open(os.path.join(pasta, "tabela.md"), "w", encoding="utf-8") as f:
        f.write(tabela_md(pedido, estados, ler_disparos(pasta)))
    return fim


def _med_da_varredura(pedido, out):
    """A previsão final da posição no formato de medição que o modelo3d lê (paredes com o apoio nos disparos)."""
    ecos = out.get("ecos_fundidos") or []
    paredes = copia(out.get("paredes") or [])
    for p in paredes:
        if not p.get("distancia_m"):
            continue
        e = min(ecos, key=lambda e: abs(e["r"] - p["distancia_m"]), default=None)
        if e and abs(e["r"] - p["distancia_m"]) <= 0.03 and e.get("apoio"):
            p.setdefault("pistas", []).append(f"eco em {e['apoio']} de {e.get('n', '?')} disparos")
            if e.get("mad_m") is not None and p.get("confianca") in ("alta", "media"):
                p["incerteza_m"] = round(max(0.01, 3 * 1.4826 * e["mad_m"]), 3)
    med = {"quando": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(pedido.get("t", time.time()))),
           "altura_mesa": pedido["altura_mesa"], "teto": out.get("teto"), "paredes": paredes,
           "medidas": out.get("medidas"), "pessoas": out.get("pessoas"), "objetos": out.get("objetos"),
           "encaixe": out.get("encaixe"),
           "notas_3d": [f"Varredura de {(out.get('fusao') or {}).get('disparos', 1)} disparos na posição "
                        f"{pedido['pose']['id']} (mediana dos ecos associados)."]}
    return med


def modelo3d_da_varredura(P, pedido, out, pasta):
    """A previsão final da posição vira a cena 3D (paredes 'medida' quando o eco direto se repete nos disparos)."""
    M = modulo(P, "modelo3d")
    c = M.cena(_med_da_varredura(pedido, out), titulo="Sala em 3D (varredura)")
    caminhos = M.salvar(c, pasta)
    return {"caminhos": caminhos, "resumo": M.resumo(c)}


def galeria(P, a, ctx=None):
    """O documento da sala para a galeria "Salas em 3D", a partir da previsão final (acumulada) de uma varredura."""
    pasta = achar_pasta(P, a)
    pedido = ler_json(os.path.join(pasta or "", "pedido.json")) if pasta else None
    estados = ler_json(os.path.join(pasta or "", "estados.json"), {}) if pasta else {}
    finais = (estados or {}).get("acumulados") or (estados or {}).get("individuais") or []
    if not pedido or not finais:
        return {"erro": "nenhuma varredura terminada para levar à galeria"}
    out = finais[-1]
    med = _med_da_varredura(pedido, out)
    M = modulo(P, "modelo3d")
    ctx = dict(ctx or {})
    n = (out.get("fusao") or {}).get("disparos") or len(finais)
    ctx.setdefault("origem", f"varredura de {n} disparos na posição {pedido['pose']['id']}, fundidos pela mediana "
                             "dos ecos associados")
    ctx.update({k: v for k, v in (("disparos", n), ("poses", 1), ("temperatura_c", pedido.get("temperatura_c")),
                                  ("c_m_s", pedido.get("c_m_s")), ("volume", pedido.get("volume")),
                                  ("modo", pedido.get("modo")), ("veredito", out.get("veredito"))) if v is not None})
    c = M.cena(med, titulo=ctx.get("nome") or "Sala em 3D (varredura)")
    return {"registro": M.registro_galeria(c, med, ctx), "pasta": pasta}


def ler_disparos(pasta):
    regs = [ler_json(a) for a in glob.glob(os.path.join(pasta, "disparo-*.json"))]
    return sorted([r for r in regs if r], key=lambda r: r.get("tentativa", 0))


def _fmt(v, casas=2):
    return "—" if v is None else (f"{v:.{casas}f}".replace(".", ",") if isinstance(v, (int, float)) else str(v))


def tabela_md(pedido, estados, regs):
    """Tabela das previsões individuais e acumuladas (metros) e dos disparos inválidos."""
    cab = "| # | disparo | teto | frente | fundo | esquerda | direita | área m² | explica | veredito |"
    linhas = [f"# Varredura {pedido['sessao']} · posição {pedido['pose']['id']}", "",
              f"Velocidade do som {pedido['c_m_s']} m/s ({pedido.get('temperatura_c')} °C, "
              f"{pedido.get('temperatura_de')}); volume {pedido.get('volume')} do máximo; sinal {pedido.get('modo')}.",
              ""]
    for titulo, lista in (("Individual (só aquele disparo)", estados["individuais"]),
                          ("Acumulada (disparos 1…k, mediana dos ecos associados)", estados["acumulados"]),
                          ("Acumulada pela média simples (comparativo B)", estados["acumulados_media"])):
        if not lista:
            continue
        linhas += [f"## {titulo}", "", cab, "|" + "---|" * 10]
        for k, out in enumerate(lista, 1):
            s = resumo(out)
            linhas.append(f"| {k} | {estados['ids'][k - 1]} | {_fmt(s['teto_m'])} | " +
                          " | ".join(_fmt(s[v]) for v in LADOS) +
                          f" | {_fmt(s['area_m2'], 1)} | {_fmt(s['explica'])} | {_fmt(s['veredito'])} |")
        linhas.append("")
    linhas += ["Frente = parede para onde o topo do celular aponta. Numa posição só, esquerda e direita podem estar "
               "trocadas (o eco não separa o espelho); a convenção é a mesma em todos os disparos.", ""]
    ruins = [r for r in regs if not r.get("valido")]
    if ruins:
        linhas += ["## Disparos inválidos", ""] + [f"- {r['id']}: {'; '.join(r.get('motivos') or [])}" for r in ruins]
    return "\n".join(linhas) + "\n"


def trabalhar(P, caminho):
    """Ponto de entrada do processo destacado: um só processo toca e grava até o fim; a trava sai no fim."""
    pedido = ler_json(caminho)
    pasta = os.path.dirname(caminho)

    def _termino(*_):
        raise SystemExit(143)

    signal.signal(signal.SIGTERM, _termino)
    est = None
    try:
        if pedido.get("tipo") == "calibracao":
            est = calibrar(P, pedido, pasta)
        else:
            est = executar(P, pedido, pasta)
    except BaseException as e:  # noqa: BLE001 — o estado precisa dizer por que parou
        atual = ler_json(os.path.join(pasta, "estado.json"), {})
        _estado(pasta, atual, fase="parado" if isinstance(e, SystemExit) else "erro", erro=str(e)[:300] or repr(e))
        if not isinstance(e, (SystemExit, KeyboardInterrupt)):
            raise
    finally:
        try:
            os.remove(_arq_parar(P))
        except OSError:
            pass
        soltar_trava(P)
    return est


# --------------------------------------------------------------------------- pedidos (o que a capacidade expõe)
def _pose(a):
    p = a.get("pose") or {}
    if isinstance(p, str):
        p = {"id": p}
    pid = "".join(ch for ch in str(p.get("id") or "P1") if ch.isalnum() or ch in "-_")[:16] or "P1"
    out = {"id": pid, "x": float(p.get("x", 0.0)), "y": float(p.get("y", 0.0)), "z": float(p.get("z", 0.0)),
           "giro_graus": float(p.get("giro_graus", 0.0)),
           "incerteza": p.get("incerteza") or {"xy_m": 0.01, "z_m": 0.01, "giro_graus": 3.0},
           "fonte": p.get("fonte") or "marca manual"}
    return out


def preparar(P, a, tipo):
    """Pedido completo (condições medidas agora) para o trabalhador. O volume é fração do máximo, até 0,7."""
    pedido_vol = float(a.get("volume", VOLUME_PADRAO))
    vol = max(0.1, min(pedido_vol, VOLUME_MAX))
    temp, fonte_t = P.temperatura(a.get("temperatura"))
    if temp is None and a.get("termometro", True):
        t = P.ler_termometro()
        if t and t.get("confianca") in ("alta", "media"):
            temp, fonte_t = float(t["ar_estimado_c"]), "termômetro da bateria (agora)"
    if temp is None:
        temp, fonte_t = P.TEMP_PADRAO, f"padrão {P.TEMP_PADRAO:.0f} °C (sem leitura confiável do termômetro)"
    antes, maximo = P.volume()
    pose = _pose(a)
    sessao = "".join(ch for ch in str(a.get("sessao") or "") if ch.isalnum() or ch in "-_")[:32]
    if not sessao:
        sessao = sessao_padrao(P, pose["id"]) if tipo == "varredura" else time.strftime("%Y%m%d-%H%M%S")
    pedido = {"tipo": tipo, "sessao": sessao, "pose": pose, "t": round(time.time()),
              "quando": time.strftime("%Y-%m-%d %H:%M:%S"),
              "disparos": max(1, min(int(a.get("disparos", DISPAROS_PADRAO)), DISPAROS_MAX)),
              "extras": max(0, min(int(a.get("extras", EXTRAS_PADRAO)), 5)),
              "modo": "completo" if a.get("modo") == "completo" else "rapido",
              "volume": vol, "volume_pedido": pedido_vol, "volume_maximo": maximo, "volume_antes": antes,
              "volume_usado": max(1, int(round((maximo or 15) * vol))) if antes is not None else None,
              "altura_mesa": float(a.get("altura_mesa", 0.75)), "temperatura_c": temp, "temperatura_de": fonte_t,
              "c_m_s": round(P.E.velocidade_som(temp), 2), "l_mic": float(a.get("l_mic", P.E.L_MIC)),
              "delta_mic": float(a.get("delta_mic", 0.0)), "nulo": max(0, min(int(a.get("nulo", 24)), 48)),
              "bluetooth": P.resumo_bluetooth(), "orientacao": P.orientacao(),
              "sinal": {"taxa": P.E.TAXA, "blocos": [b["nome"] for b in blocos(P.E, a.get("modo"))]}}
    if tipo == "calibracao" and a.get("parede_m") is not None:
        pedido["parede_m"] = float(a["parede_m"])
    if pedido_vol > VOLUME_MAX:
        pedido["aviso_volume"] = f"volume limitado a {VOLUME_MAX:.0%} do máximo (pedido {pedido_vol:.0%})"
    return pedido


def sessao_padrao(P, pose_id, horas=2.0):
    """Sem sessão dada: a mais recente, se for de até `horas` atrás e ainda não tiver esta pose; senão uma nova."""
    sessoes = [d for d in glob.glob(os.path.join(raiz(P), "*")) if os.path.isdir(d)]
    if sessoes:
        ult = max(sessoes, key=os.path.getmtime)
        if time.time() - os.path.getmtime(ult) <= horas * 3600 and \
                not os.path.exists(os.path.join(ult, pose_id, "estados.json")):
            return os.path.basename(ult)
    return time.strftime("%Y%m%d-%H%M%S")


def iniciar(P, a, tipo="varredura"):
    """Abre o trabalhador destacado e espera até `esperar_s` (padrão 120, máx. 140) pelo resultado."""
    if not pegar_trava(P, tipo, a.get("sessao")):
        t = trava_ocupada(P) or {}
        return {"erro": f"o sonar já está em uso ({t.get('tipo', '?')}, sessão {t.get('sessao') or '?'}): "
                        "espere terminar ou use acao=parar"}
    try:
        pedido = preparar(P, a, tipo)
        pasta = (pasta_pose(P, pedido["sessao"], pedido["pose"]["id"]) if tipo == "varredura" else
                 os.path.join(P.MEDICOES, "calibracao", pedido["sessao"]))
        if tipo == "varredura" and os.path.exists(os.path.join(pasta, "estados.json")):
            soltar_trava(P)
            return {"erro": f"a posição {pedido['pose']['id']} da sessão {pedido['sessao']} já foi medida: "
                            "use outra pose (id) ou outra sessão"}
        os.makedirs(pasta, exist_ok=True)
        caminho = os.path.join(pasta, "pedido.json")
        gravar_json(caminho, pedido)
        _estado(pasta, {"tipo": tipo, "sessao": pedido["sessao"], "pose": pedido["pose"]["id"],
                        "fase": "iniciando", "feitos": 0, "previstos": pedido["disparos"], "invalidos": []})
        try:
            os.remove(_arq_parar(P))
        except OSError:
            pass
        with open(os.path.join(pasta, "trabalho.log"), "a", encoding="utf-8") as log:
            proc = subprocess.Popen([sys.executable, os.path.join(AQUI, "principal.py"), "--trabalho", caminho],
                                    cwd=AQUI, start_new_session=True, stdin=subprocess.DEVNULL, stdout=log,
                                    stderr=log)
        passar_trava(P, proc.pid)
    except BaseException:
        soltar_trava(P)
        raise
    return aguardar(P, pasta, min(float(a.get("esperar_s", 120)), ESPERA_MAX_S), pedido, proc)


def aguardar(P, pasta, segundos, pedido=None, proc=None):
    fim = time.time() + max(0.0, segundos)
    while True:
        est = ler_json(os.path.join(pasta, "estado.json"), {})
        if est.get("fase") in ("fim", "parado", "erro"):
            if proc is not None:  # o trabalhador ainda solta a trava e sai: espera um instante por ele
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
            break
        if time.time() >= fim:
            break
        if proc is not None and proc.poll() is not None:
            time.sleep(0.2)
            est = ler_json(os.path.join(pasta, "estado.json"), {})
            if est.get("fase") not in ("fim", "parado", "erro"):
                _estado(pasta, est, fase="erro", erro=f"o trabalhador saiu (código {proc.returncode}) sem terminar: "
                                                     "veja trabalho.log na pasta")
            break
        time.sleep(1.0)
    return relatorio(P, pasta, pedido)


def _ultima_pasta(P, tipo="varredura"):
    base = raiz(P) if tipo == "varredura" else os.path.join(P.MEDICOES, "calibracao")
    cands = glob.glob(os.path.join(base, "*", "*", "pedido.json") if tipo == "varredura" else
                      os.path.join(base, "*", "pedido.json"))
    if not cands:
        return None
    return os.path.dirname(max(cands, key=os.path.getmtime))


def achar_pasta(P, a):
    """A pasta de uma varredura: sessao + pose, só sessao (a pose mais recente dela) ou a mais recente de todas."""
    if a.get("sessao"):
        sessao = "".join(ch for ch in str(a["sessao"]) if ch.isalnum() or ch in "-_")
        if a.get("pose"):
            return pasta_pose(P, sessao, _pose(a)["id"])
        cands = glob.glob(os.path.join(raiz(P), sessao, "*", "pedido.json"))
        return os.path.dirname(max(cands, key=os.path.getmtime)) if cands else None
    return _ultima_pasta(P)


def relatorio(P, pasta, pedido=None):
    """O andamento e, quando há, a tabela das previsões, a comparação A/B/C e o modelo 3D (resposta curta)."""
    if not pasta or not os.path.isdir(pasta):
        return {"erro": "nenhuma varredura encontrada"}
    pedido = pedido or ler_json(os.path.join(pasta, "pedido.json"), {})
    est = ler_json(os.path.join(pasta, "estado.json"), {})
    out = {k: est.get(k) for k in ("tipo", "sessao", "pose", "fase", "feitos", "previstos", "invalidos", "erro",
                                   "motivo") if est.get(k) not in (None, [])}
    if pedido.get("tipo") == "calibracao":
        cal = ler_json(os.path.join(pasta, "calibracao.json"))
        if cal:
            out["calibracao"] = cal
        out["pasta"] = pasta
        return out
    estados = ler_json(os.path.join(pasta, "estados.json"), {})
    regs = {r["id"]: r for r in ler_disparos(pasta)}
    if estados.get("ids"):
        acus, linhas = estados.get("acumulados") or [], []
        for k, i in enumerate(estados["ids"]):
            linhas.append({"k": k + 1, "id": i, "t_disparo_ms": (regs.get(i) or {}).get("t_disparo_ms"),
                           "individual": resumo(estados["individuais"][k]),
                           "acumulado": resumo(acus[k]) if k < len(acus) else None})
        out["tabela"] = linhas
    final = ler_json(os.path.join(pasta, "final.json"))
    if final:
        out.update({k: final[k] for k in ("comparacao", "efeito_ultimo", "avisos") if final.get(k)})
        if final.get("modelo3d"):
            out["modelo3d"] = final["modelo3d"]
        mv = ((estados.get("acumulados") or [{}])[-1] or {}).get("movimento")
        if mv:
            out["movimento"] = mv
    out["condicoes"] = {k: pedido.get(k) for k in ("modo", "volume", "c_m_s", "temperatura_c", "temperatura_de",
                                                   "altura_mesa", "aviso_volume") if pedido.get(k) is not None}
    if out.get("fase") not in ("fim", "parado", "erro"):
        out["dica"] = "ainda medindo: chame acao=estado (mesma sessão) em ~30 s"
    out["pasta"] = pasta
    return out


def estado(P, a):
    if a.get("tipo") == "calibracao" or a.get("acao") == "calibrar":
        return relatorio(P, _ultima_pasta(P, "calibracao"))
    return relatorio(P, achar_pasta(P, a))


def parar(P):
    """Pede parada (o trabalhador confere antes de cada disparo) e encerra o processo; o volume é restaurado."""
    os.makedirs(P.TMP, exist_ok=True)
    open(_arq_parar(P), "w").close()
    t = trava_ocupada(P)
    if not t or not t.get("pid"):
        return {"parado": True, "havia_medicao": False}
    try:
        os.killpg(int(t["pid"]), signal.SIGTERM)
    except (OSError, ValueError, TypeError):
        try:
            os.kill(int(t["pid"]), signal.SIGTERM)
        except (OSError, ValueError, TypeError):
            pass
    return {"parado": True, "havia_medicao": True, "tipo": t.get("tipo"), "sessao": t.get("sessao")}


def refazer(P, a):
    """Recalcula os estados 1…k só com os disparos guardados e confere com o que foi gravado na hora."""
    pasta = achar_pasta(P, a)
    if not pasta:
        return {"erro": "nenhuma varredura encontrada"}
    pedido = ler_json(os.path.join(pasta, "pedido.json"))
    guardado = ler_json(os.path.join(pasta, "estados.json"))
    if not pedido or not guardado:
        return {"erro": "varredura sem pedido ou sem estados guardados", "pasta": pasta}
    regs = {r["id"]: r for r in ler_disparos(pasta)}
    validos = [regs[i] for i in guardado["ids"] if i in regs]
    k = max(1, min(int(a.get("ate", len(validos))), len(validos)))
    novos = calcular_estados(P, pedido, validos[:k], pasta)
    out = {"pasta": pasta, "conferidos": k, "iguais": [], "diferentes": []}
    for chave in ("individuais", "acumulados", "acumulados_media"):
        for j, novo in enumerate(novos[chave]):
            velho = (guardado.get(chave) or [None] * k)[j] if j < len(guardado.get(chave) or []) else None
            igual = json.dumps(novo, sort_keys=True) == json.dumps(velho, sort_keys=True)
            (out["iguais"] if igual else out["diferentes"]).append(f"{chave}[{j + 1}]")
    out["reproduz"] = not out["diferentes"]
    return out


# --------------------------------------------------------------------------- avaliação com gabarito (depois)
def _erros(linha, gab):
    """Erro (m) do teto e de cada parede contra o gabarito medido à trena. Frente e fundo pelo lado físico (a linha
    de `resumo`, regressão S17); as laterais, sem espelho numa medição só, pela atribuição de menor erro (dito no
    resultado)."""
    out = {}
    gab = dict(gab, paredes={k: v for k, v in (gab.get("paredes") or {}).items() if v and v > 0})  # 0 = sem trena
    if linha.get("teto_m") is not None and (gab.get("teto_acima_do_celular_m") or 0) > 0:
        out["teto"] = round(linha["teto_m"] - gab["teto_acima_do_celular_m"], 3)
    par = gab.get("paredes") or {}
    for lado in ("frente", "fundo"):
        if linha.get(lado) is not None and par.get(lado) is not None:
            out[lado] = round(linha[lado] - par[lado], 3)
    lados = [linha[v] for v in ("esquerda", "direita") if linha.get(v) is not None]
    reais = [par[x] for x in ("esquerda", "direita") if par.get(x) is not None]
    if lados and reais:
        if len(lados) == 2 and len(reais) == 2:
            a = sorted(lados)
            b = sorted(reais)
            nomes = ["esquerda", "direita"] if par["esquerda"] <= par["direita"] else ["direita", "esquerda"]
            for x, y, nome in zip(a, b, nomes):
                out[nome] = round(x - y, 3)
        else:
            x = lados[0]
            nome = min((n for n in ("esquerda", "direita") if par.get(n) is not None), key=lambda n: abs(x - par[n]))
            out[nome] = round(x - par[nome], 3)
    return out


def avaliar(P, a):
    """Compara as previsões JÁ GRAVADAS com o gabarito (trena), por estado e variante. Grava avaliacao.json."""
    pasta = achar_pasta(P, a)
    gab = a.get("gabarito")
    if not pasta or not gab:
        return {"erro": "preciso de uma varredura gravada e do gabarito (teto_acima_do_celular_m, paredes{frente, "
                        "fundo, esquerda, direita} em m, a partir do centro do celular)"}
    estados = ler_json(os.path.join(pasta, "estados.json"))
    if not estados or not estados.get("individuais"):
        return {"erro": "a varredura ainda não tem previsões gravadas", "pasta": pasta}
    ind = [_erros(resumo(o), gab) for o in estados["individuais"]]
    acu = [_erros(resumo(o), gab) for o in estados.get("acumulados") or []]
    med = [_erros(resumo(o), gab) for o in estados.get("acumulados_media") or []]
    out = {"pasta": pasta, "gabarito": gab, "erros_m": {"individual": ind, "acumulado": acu, "media": med},
           "nota_lados": "numa posição só, esquerda e direita são atribuídas pela menor diferença"}
    if ind:
        out["comparacao_cm"] = {"A_primeiro_disparo": _cm(ind[0]), "B_media_simples": _cm(med[-1]) if med else None,
                                "C_mediana_associada": _cm(acu[-1]) if acu else None}
    if len(acu) >= 2:
        out["ultimo_disparo"] = _efeito_com_gabarito(ind, acu)
        out["concordaram_e_erraram"] = _concordaram_e_erraram(estados, gab)
    gravar_json(os.path.join(pasta, "avaliacao.json"), out)
    return out


def _cm(erros):
    return {k: round(v * 100, 1) for k, v in erros.items()}


def _efeito_com_gabarito(ind, acu, tol=TOL_M):
    """Com o gabarito: a última captura corrigiu, reforçou o mesmo erro ou não acrescentou informação?"""
    out = {}
    for ch in set().union(*[set(e) for e in acu[-2:]]):
        e1, ea, ef = ind[0].get(ch), acu[-2].get(ch), acu[-1].get(ch)
        if ea is None or ef is None:
            out[ch] = "sem estimativa"
        elif abs(ef - ea) < tol:
            out[ch] = "não acrescentou informação"
        elif abs(ef) < abs(ea):
            out[ch] = f"corrigiu ({ea * 100:+.1f} → {ef * 100:+.1f} cm)"
        elif e1 is not None and (ef > 0) == (e1 > 0):
            out[ch] = f"reforçou o mesmo erro do 1º disparo ({ea * 100:+.1f} → {ef * 100:+.1f} cm)"
        else:
            out[ch] = f"piorou ({ea * 100:+.1f} → {ef * 100:+.1f} cm)"
    return out


def _concordaram_e_erraram(estados, gab, tol_concordam=0.02, tol_erro=0.05):
    """Grandezas em que os disparos individuais concordaram entre si (±2 cm) e ainda assim erraram (>5 cm)."""
    out = []
    linhas = [_erros(resumo(o), gab) for o in estados["individuais"]]
    for ch in set().union(*[set(e) for e in linhas]):
        vals = [e[ch] for e in linhas if ch in e]
        if len(vals) >= 2 and max(vals) - min(vals) <= tol_concordam and abs(statistics.median(vals)) > tol_erro:
            out.append({"grandeza": ch, "erro_cm": round(statistics.median(vals) * 100, 1), "disparos": len(vals)})
    return out


# --------------------------------------------------------------------------- calibração
def calibrar(P, pedido, pasta):
    """Fundo sem som, N disparos iguais (repetibilidade do atraso e do som direto, faixas úteis, saturação) e um a
    meia amplitude (se o nível cai 6 dB, não há ganho automático no caminho). Grava calibracao.json."""
    E = P.E
    ctx = _ctx(P, pedido)
    n = pedido["disparos"]
    est = {"tipo": "calibracao", "sessao": pedido["sessao"], "pose": ctx["pose"], "pid": os.getpid(),
           "inicio": round(time.time()), "fase": "preparando", "feitos": 0, "previstos": n + 1, "invalidos": []}
    _estado(pasta, est)
    regs = []
    motivo = deve_parar(P)
    if motivo:
        _estado(pasta, est, fase="parado", motivo=motivo)
        return est
    try:
        _volume(P, pedido.get("volume_usado"))
        _estado(pasta, est, fase="ruído de fundo")
        ruido = _ruido(P, ctx, pasta)
        for i in range(n + 1):
            motivo = deve_parar(P)
            if motivo:
                _estado(pasta, est, fase="parado", motivo=motivo)
                break
            meia = i == n
            time.sleep(1.0)
            _estado(pasta, est, fase=f"disparo {i + 1} de {n + 1}" + (" (meia amplitude)" if meia else ""))
            reg = disparo(P, ctx, pasta, ctx["x"] * (0.5 if meia else 1.0), i + 1, "-meia" if meia else "")
            reg["amplitude"] = 0.5 if meia else 1.0
            if reg["valido"] and not meia:
                ctx["latencias"].append(reg["atraso_s"])
                if ctx["config"] is None:
                    ctx["config"] = {k: reg["gravador"].get(k) for k in ("fonte", "canais", "taxa")}
            gravar_json(os.path.join(pasta, f"disparo-{reg['id']}.json"), reg)
            regs.append(reg)
            est["feitos"] = len(regs)
            _estado(pasta, est)
    finally:
        _volume(P, pedido.get("volume_antes"))
    cal = resumir_calibracao(P, pedido, ruido, regs)
    gravar_json(os.path.join(pasta, "calibracao.json"), cal)
    gravar_json(os.path.join(P.MEDICOES, "calibracao.json"), dict(cal, pasta=pasta))
    _estado(pasta, est, fase="fim" if est.get("fase") not in ("parado", "erro") else est["fase"])
    return est


def _faixa_util(snr):
    if snr is None:
        return None
    return "útil" if snr >= 20 else "fraca" if snr >= 10 else "insuficiente"


def resumir_calibracao(P, pedido, ruido, regs):
    """Os números da calibração, com o que eles valem e o que não provam."""
    cheios = [r for r in regs if r.get("amplitude", 1.0) == 1.0 and r.get("atraso_s") is not None]
    bons = [r for r in cheios if r.get("valido")]
    meia = next((r for r in regs if r.get("amplitude") == 0.5 and r.get("pico_dbfs")), None)
    g = (regs[0].get("gravador") if regs else None) or (ruido or {}).get("gravador") or {}
    out = {"quando": pedido.get("quando"), "c_m_s": pedido["c_m_s"], "temperatura_c": pedido.get("temperatura_c"),
           "temperatura_de": pedido.get("temperatura_de"), "volume": pedido.get("volume"),
           "gravador": {"fonte": g.get("fonte"), "canais": g.get("canais"), "taxa": g.get("taxa"),
                        "formato": "PCM 16 bits", "efeitos": g.get("efeitos"), "mics": g.get("mics"),
                        "rota_mic": g.get("rota_mic"), "rota_alto": g.get("rota_alto")},
           "ruido": {k: (ruido or {}).get(k) for k in ("por_canal", "correlacao_canais", "canais_independentes")},
           "disparos": [{"id": r["id"], "valido": r.get("valido"), "motivos": r.get("motivos"),
                         "atraso_ms": round(r["atraso_s"] * 1000, 2) if r.get("atraso_s") is not None else None,
                         "pico_dbfs": r.get("pico_dbfs"), "amplitude": r.get("amplitude")} for r in regs]}
    if bons:
        lat = [r["atraso_s"] * 1000 for r in bons]
        out["atraso"] = {"mediana_ms": round(statistics.median(lat), 2),
                         "desvio_ms": round(statistics.pstdev(lat), 3) if len(lat) > 1 else None,
                         "amplitude_ms": round(max(lat) - min(lat), 3),
                         "nota": "atraso entre o pedido de tocar e o som na gravação; cada disparo é alinhado pelo "
                                 "próprio som direto, então a variação não entra nas distâncias"}
        bandas = {}
        for r in bons:
            for nome, q in (r.get("qualidade") or {}).items():
                bandas.setdefault(nome, {"snr": [], "l_mic": [], "rt60": []})
                bandas[nome]["snr"].append(q.get("ref_snr_db"))
                bandas[nome]["l_mic"].append(q.get("l_mic_amostras"))
                bandas[nome]["rt60"].append(q.get("rt60_s"))
        out["bandas"] = {}
        for nome, v in bandas.items():
            snr = [x for x in v["snr"] if x is not None]
            lm = [x for x in v["l_mic"] if x is not None]
            rt = [x for x in v["rt60"] if x is not None]
            out["bandas"][nome] = {
                "snr_direto_db": round(statistics.median(snr), 1) if snr else None,
                "snr_desvio_db": round(statistics.pstdev(snr), 2) if len(snr) > 1 else None,
                "faixa": _faixa_util(statistics.median(snr) if snr else None),
                "atraso_entre_mics_amostras": round(statistics.median(lm), 2) if lm else None,
                "mics_diferentes": (statistics.median(lm) > 5) if lm else None,
                "rt60_s": round(statistics.median(rt), 3) if rt else None}
        faixas = [r.get("faixas") for r in bons if isinstance(r.get("faixas"), dict) and "erro" not in r["faixas"]]
        if faixas:
            out["faixas"] = faixas[-1]
        picos = [max(r["pico_dbfs"]) for r in bons if r.get("pico_dbfs")]
        if picos:
            out["folga_ate_saturar_db"] = round(-max(picos), 1)
        tetos = []
        for r in bons:
            t = P.G.achar_teto(copia((r.get("bandas") or {}).get(r.get("principal") or "au") or []))
            if t:
                tetos.append(t["r"])
        if tetos:
            out["teto_repetibilidade"] = {"r_m": [round(t, 3) for t in tetos],
                                          "amplitude_mm": round((max(tetos) - min(tetos)) * 1000, 1)}
    if meia and bons:
        cheio = [statistics.median([max(r["pico_dbfs"]) for r in bons])]
        delta = round(max(meia["pico_dbfs"]) - cheio[0], 2)
        out["linearidade"] = {"queda_db": delta, "esperado_db": -6.02,
                              "leitura": ("linear: sem ganho automático aparente" if abs(delta + 6.02) <= 1.5 else
                                          "o nível não caiu 6 dB: há ganho automático ou compressão no caminho")}
    if pedido.get("parede_m") and bons:
        out["parede"] = teste_parede(P, pedido, bons)
    out["limites"] = ["o volume não sobe sozinho: um eco fraco fica fraco e é dito",
                      "a meia amplitude é um disparo separado: ganho automático lento pode passar despercebido",
                      "sem trena, a calibração mede repetibilidade, não exatidão"]
    return copia(out)


def teste_parede(P, pedido, bons):
    """Parede à frente do topo, à distância medida com trena: o eco direto mais forte por perto vs a trena.
    d = c·Δt/2 já descontado o caminho do alto-falante ao microfone (o r do eco é a distância ao centro)."""
    D = modulo(P, "disparos")
    alvo = pedido["parede_m"]
    if D is not None and len(bons) >= 2:
        bandas, _ = _fundir_bandas(D, bons, "mediana")
        ecos = bandas.get(bons[-1].get("principal") or "au") or []
    else:
        ecos = (bons[-1].get("bandas") or {}).get(bons[-1].get("principal") or "au") or []
    perto = [e for e in ecos if abs(e["r"] - alvo) <= 0.3 and (e.get("kappa") is None or e["kappa"] >= 0.3)]
    if not perto:
        return {"trena_m": alvo, "achado": None, "nota": "nenhum eco à frente a ±30 cm da distância da trena"}
    e = max(perto, key=lambda e: e.get("nivel", 0))
    return {"trena_m": alvo, "eco_m": e["r"], "erro_cm": round((e["r"] - alvo) * 100, 1), "kappa": e.get("kappa"),
            "apoio": e.get("apoio"), "c_m_s": pedido["c_m_s"],
            "nota": "erro positivo = o sonar vê a parede mais longe que a trena"}
