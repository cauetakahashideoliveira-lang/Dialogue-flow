"""Sonar da sala: mede o cômodo com o som do próprio celular, sem câmera. Entrada/saída: JSON.

O celular, deitado na mesa, toca varreduras (16–20,5 kHz e 1,5–21,5 kHz) alternando o alto-falante de cima e o de
baixo, e um trem de chirps curtos; um leitor em Java (java/controleir/Eco.java) toca e grava os dois microfones
SEM compressão no mesmo processo, como usuário shell (Shizuku). eco.py tira os ecos (distância e direção ao longo
do celular), geometria.py monta teto, paredes, medidas e o que se mexe. Junta outras capacidades: o termômetro
(velocidade do som), o Bluetooth (quantos celulares e relógios por perto, só contagem) e os sensores de giro
(duas medições com o celular girado no mesmo lugar resolvem esquerda/direita).
O áudio é apagado no fim; só os números ficam em ~/.controle-ir/medicoes/sala/.

Ações: medir (o teste original, uma captura), varredura (N disparos por posição, previsão individual e acumulada;
varredura.py), calibrar, estado, parar, refazer, avaliar (gabarito só depois da previsão gravada), modelo3d
(modelo3d.py: página HTML que gira com o dedo e arquivo OBJ), testar, ultima, combinar e analisar.
"""
import hashlib
import importlib.util
import json
import math
import os
import shlex
import shutil
import subprocess
import sys
import time
import types

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("CONTROLE_IR_DIR") or os.path.expanduser("~/.controle-ir")
TMP = os.path.join(BASE, "sala")
MEDICOES = os.path.join(BASE, "medicoes", "sala")
ULTIMA = os.path.join(MEDICOES, "ultima.json")
TEMPERATURA = os.path.join(BASE, "medicoes", "temperatura.jsonl")
BLUETOOTH = os.path.join(BASE, "medicoes", "bluetooth.json")
JAVA_FONTE = os.path.join(AQUI, "java", "controleir", "Eco.java")
FONTES = "6,9,5,1"  # 6 = VOICE_RECOGNITION: no POCO é a que entrega os 2 microfones de verdade (9 duplica um)
TEMP_PADRAO = 25.0
DICA_GIRO = ("para separar esquerda de direita e firmar as paredes incertas: sem tirar o celular do lugar, gire-o "
             "uns 90° e meça de novo em até 20 min (as duas medições se juntam sozinhas)")


def _mod(nome):
    spec = importlib.util.spec_from_file_location(f"cap_sala_{nome}", os.path.join(AQUI, f"{nome}.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E = _mod("eco")
G = _mod("geometria")
M3 = _mod("modelo3d")
V = _mod("varredura")


def _eu():
    """Este módulo, para a varredura usar gravar, interpretar e os sensores daqui (os testes trocam por simulados)."""
    m = sys.modules.get(__name__)
    return m if m is not None and getattr(m, "gravar", None) is not None else types.SimpleNamespace(**globals())


# --------------------------------------------------------------------------- outras capacidades e sensores
def temperatura(valor=None, horas=3.0, agora=None):
    """°C do ar para a velocidade do som: a informada, a do termômetro (bateria) recente, ou o padrão."""
    if valor is not None:
        return float(valor), "informada"
    agora = time.time() if agora is None else agora
    try:
        with open(TEMPERATURA) as f:
            linhas = f.readlines()[-50:]
    except OSError:
        linhas = []
    for linha in reversed(linhas):
        try:
            h = json.loads(linha)
        except ValueError:
            continue
        if h.get("confianca") in ("alta", "media") and agora - h.get("t", 0) <= horas * 3600 \
                and h.get("ar_estimado_c") is not None:
            return float(h["ar_estimado_c"]), f"termômetro da bateria ({h.get('quando', '?')})"
    return None, None


def ler_termometro(segundos=10):
    try:
        r = subprocess.run([sys.executable, os.path.join(os.path.dirname(AQUI), "termometro", "principal.py")],
                           input=json.dumps({"acao": "ler", "segundos": segundos}), capture_output=True, text=True,
                           timeout=segundos + 30, cwd=os.path.join(os.path.dirname(AQUI), "termometro"))
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None


def resumo_bluetooth(minutos=30, agora=None):
    """Só contagem por tipo e faixa de distância da última busca Bluetooth (nada de nome nem endereço)."""
    try:
        with open(BLUETOOTH) as f:
            b = json.load(f)
    except (OSError, ValueError):
        return None
    try:
        t = time.mktime(time.strptime(b.get("quando", ""), "%Y-%m-%d %H:%M:%S"))
    except ValueError:
        return None
    agora = time.time() if agora is None else agora
    if agora - t > minutos * 60:
        return None
    grupos = {}
    for a in b.get("aparelhos") or []:
        tipo = a.get("tipo") or "desconhecido"
        if tipo not in ("celular", "relógio ou pulseira", "fone ou caixa de som", "computador",
                        "celular ou computador"):
            continue
        faixa = (a.get("distancia") or "?").split(" (")[0]
        grupos.setdefault(tipo, {})
        grupos[tipo][faixa] = grupos[tipo].get(faixa, 0) + 1
    return {"quando": b.get("quando"), "por_tipo": grupos, "total_vistos": b.get("total_vistos"),
            "nota": "aparelhos que costumam estar com alguém; um mesmo aparelho pode aparecer duas vezes"}


def buscar_bluetooth(segundos=8):
    pasta = os.path.join(os.path.dirname(AQUI), "bluetooth")
    try:
        subprocess.run([sys.executable, os.path.join(pasta, "principal.py")], cwd=pasta, capture_output=True, text=True,
                       input=json.dumps({"acao": "buscar", "segundos": segundos}), timeout=segundos + 90)
    except (OSError, subprocess.TimeoutExpired):
        pass


def _jsons(texto):
    dec, i, out = json.JSONDecoder(), 0, []
    while True:
        j = texto.find("{", i)
        if j < 0:
            return out
        try:
            obj, i = dec.raw_decode(texto, j)
            out.append(obj)
        except ValueError:
            i = j + 1


def quaternio_para_giro(v):
    """values do sensor de rotação → (giro em graus, anti-horário visto de cima; inclinação da tela em graus)."""
    x, y, z = (float(c) for c in v[:3])
    w = float(v[3]) if len(v) > 3 and abs(float(v[3])) <= 1.0 else math.sqrt(max(0.0, 1 - x * x - y * y - z * z))
    giro = math.degrees(math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))
    incl = math.degrees(math.acos(max(-1.0, min(1.0, 1 - 2 * (x * x + y * y)))))
    return giro, incl


def orientacao():
    """Giro e inclinação pelo sensor de rotação (termux-sensor). O vetor de rotação com bússola guarda a referência
    entre uma chamada e outra; o "game" (sem bússola) pode zerar o giro a cada ativação."""
    if not shutil.which("termux-sensor"):
        return {"erro": "termux-sensor não instalado"}
    try:
        lista = json.loads(subprocess.run(["termux-sensor", "-l"], capture_output=True, text=True,
                                          timeout=10).stdout or "{}").get("sensors", [])
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {"erro": "termux-sensor não respondeu"}
    baixo = [(n, n.lower()) for n in lista]
    nome = next((n for n, b in baixo if "rotation vector" in b and "game" not in b and "geomag" not in b), None)
    tipo = "bussola"
    if not nome:
        nome, tipo = next((n for n, b in baixo if "game rotation" in b), None), "game"
    if not nome:
        return {"erro": "o celular não tem sensor de rotação no termux-sensor"}
    try:
        r = subprocess.run(["termux-sensor", "-s", nome, "-n", "3", "-d", "120"], capture_output=True, text=True,
                           timeout=12)
        vals = [o[k]["values"] for o in _jsons(r.stdout) for k in o if isinstance(o[k], dict) and o[k].get("values")]
    except (OSError, subprocess.TimeoutExpired):
        vals = []
    finally:
        subprocess.run(["termux-sensor", "-c"], capture_output=True, timeout=10, check=False)
    if not vals:
        return {"erro": "o sensor de rotação não mandou leitura", "sensor": nome}
    giro, incl = quaternio_para_giro(vals[-1])
    return {"giro_graus": round(giro, 1), "inclinacao_graus": round(incl, 1), "sensor": tipo,
            "deitado": incl <= 12.0}


def volume():
    try:
        v = json.loads(subprocess.run(["termux-volume"], capture_output=True, text=True, timeout=10).stdout)
        m = next(x for x in v if x.get("stream") == "music")
        return int(m["volume"]), int(m["max_volume"])
    except (OSError, ValueError, StopIteration, KeyError, subprocess.TimeoutExpired):
        return None, None


def _tela():
    caminho = os.path.join(os.path.dirname(AQUI), "tela", "principal.py")
    spec = importlib.util.spec_from_file_location("cap_tela_para_sala", caminho)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def compilar():
    """Eco.java → jar dex (ecj + dx do Termux), refeito só quando o fonte muda. Devolve (caminho, erro)."""
    with open(JAVA_FONTE, "rb") as f:
        fonte = f.read()
    os.makedirs(TMP, exist_ok=True)
    jar = os.path.join(TMP, f"controle-eco-{hashlib.sha256(fonte).hexdigest()[:12]}.jar")
    if os.path.exists(jar):
        return jar, None
    if not (shutil.which("ecj") and shutil.which("dx")) and shutil.which("pkg"):
        subprocess.run(["pkg", "install", "-y", "ecj", "dx"], capture_output=True, timeout=300, check=False)
    if not (shutil.which("ecj") and shutil.which("dx")):
        return None, "faltam ecj e dx (pkg install ecj dx)"
    trab = os.path.join(TMP, f"compilar-{os.getpid()}")
    shutil.rmtree(trab, ignore_errors=True)
    try:
        src = os.path.join(trab, "src", "controleir")
        os.makedirs(src)
        shutil.copy(JAVA_FONTE, src)
        c = subprocess.run(["ecj", "-d", os.path.join(trab, "cls"), os.path.join(src, "Eco.java")],
                           capture_output=True, text=True, timeout=180, check=False)
        cls = os.path.join(trab, "cls", "controleir")
        if not os.path.isdir(cls) or not any(n.endswith(".class") for n in os.listdir(cls)):
            return None, "não compilou: " + (c.stderr or c.stdout)[-600:]
        parcial = jar[:-4] + ".parcial.jar"
        d = subprocess.run(["dx", "--dex", f"--output={parcial}", os.path.join(trab, "cls")],
                           capture_output=True, text=True, timeout=180, check=False)
        if not os.path.exists(parcial):
            return None, "dx falhou: " + (d.stderr or d.stdout)[-600:]
        for velho in os.listdir(TMP):
            if velho.startswith("controle-eco-") and velho.endswith(".jar") and velho != os.path.basename(parcial):
                os.remove(os.path.join(TMP, velho))
        os.replace(parcial, jar)
        return jar, None
    finally:
        shutil.rmtree(trab, ignore_errors=True)


def gravar(x, tela, wav, canais="2,1", margem_ms=1200):
    """Toca x (estéreo) e grava os microfones como shell. O sinal e o WAV passam pela pasta de troca e saem dela
    no fim; o WAV fica só na pasta do Termux até a análise."""
    jar, erro = compilar()
    if not jar:
        return {"erro": erro}
    pasta = tela._pasta_troca()
    marca = f"sala-{os.getpid()}-{int(time.time())}"
    raw, jcopia, wtroca = (os.path.join(pasta, marca + s) for s in (".raw", ".jar", ".wav"))
    T = tela.TMP_SHELL
    try:
        E.salvar_raw(x, raw)
        shutil.copy(jar, jcopia)
        cmd = (f"cp {shlex.quote(jcopia)} {T}/{marca}.jar && CLASSPATH={T}/{marca}.jar app_process /system/bin "
               f"controleir.Eco {shlex.quote(raw)} {T}/{marca}.wav {FONTES} {canais} {E.TAXA} {margem_ms}; "
               f"cp {T}/{marca}.wav {shlex.quote(wtroca)} 2>/dev/null; rm -f {T}/{marca}.wav {T}/{marca}.jar")
        out, err, cod = tela.rish(cmd, timeout=len(x) / E.TAXA + 45)
        info = next((o for o in reversed(_jsons(out or "")) if "erro" in o or "fonte" in o), None)
        if info is None:
            return {"erro": "o gravador não respondeu", "codigo": cod, "detalhe": (err or out or "")[-600:]}
        if "erro" not in info:
            if not os.path.exists(wtroca):
                return {"erro": "o gravador não devolveu o áudio", **info}
            shutil.move(wtroca, wav)
        return info
    finally:
        for p in (raw, jcopia, wtroca):
            try:
                os.remove(p)
            except OSError:
                pass


# --------------------------------------------------------------------------- análise e relatório
def _duas_bandas(r):
    """Marca os ecos da banda principal que também aparecem na outra (mesma distância, ±3 cm)."""
    outra = [b for n, b in r["bandas"].items() if n != r.get("principal") and "ecos" in b]
    if not outra:
        return
    rs = [e["r"] for e in outra[0]["ecos"]]
    for e in r["ecos"]:
        e["duas_bandas"] = any(abs(e["r"] - x) <= 0.03 for x in rs)


def interpretar(r, altura_mesa=0.75, bluetooth=None, nulo=24):
    """Resultado do eco.analisar → sala (teto, paredes, medidas), objetos e pessoas, com confiança."""
    ecos = r.get("ecos") or []
    _duas_bandas(r)
    teto = G.achar_teto(ecos)
    sala = G.ajustar(ecos, teto) if teto else None
    lista = G.paredes(sala, ecos) if sala else []
    principal = r["bandas"].get(r.get("principal"), {}).get("qualidade", {})
    out = {"teto": None, "paredes": lista, "medidas": G.medidas(sala, lista, altura_mesa, principal.get("rt60_s")),
           "objetos": G.objetos(ecos, sala, teto), "pessoas": G.pessoas(r.get("mov"), bluetooth)}
    if teto:
        out["teto"] = {k: teto[k] for k in ("r", "confianca", "pistas")}
    if sala and nulo:
        p = G.teste_nulo(ecos, teto, n=nulo)
        out["encaixe"] = {"pontos": sala["pontos"], "apoio": sala["apoio"], "p_acaso": p,
                          "leitura": ("as quinas e ecos cruzados confirmam a sala" if p is not None and p <= 0.1 else
                                      "a sala inteira não passa no teste do acaso: valem o teto e as paredes de "
                                      "confiança alta ou média; as de confiança baixa podem ser acaso")}
    return out, sala


def resumo_ecos(ecos, n=30):
    return [{k: e[k] for k in ("r", "kappa", "nivel", "confiavel") if k in e} for e in
            sorted(ecos, key=lambda e: -e["nivel"])[:n]]


def guardar(registro):
    os.makedirs(MEDICOES, exist_ok=True)
    nome = os.path.join(MEDICOES, time.strftime("%Y%m%d-%H%M%S") + ".json")
    for caminho in (nome, ULTIMA):
        with open(caminho, "w") as f:
            json.dump(registro, f, ensure_ascii=False)
    return nome


def anteriores(n=2):
    try:
        nomes = sorted(x for x in os.listdir(MEDICOES) if x[:8].isdigit() and x.endswith(".json"))
    except OSError:
        return []
    out = []
    for x in nomes[-n:]:
        try:
            with open(os.path.join(MEDICOES, x)) as f:
                out.append(json.load(f))
        except (OSError, ValueError):
            pass
    return out


def fundir(a, b, giro=None):
    """Duas medições guardadas (mesmo lugar, celular girado) → paredes com direção completa."""
    if giro is None:
        ga, gb = (a.get("orientacao") or {}).get("giro_graus"), (b.get("orientacao") or {}).get("giro_graus")
        if ga is None or gb is None:
            return {"erro": "sem o giro das duas medições: informe giro (graus, anti-horário, da 1ª para a 2ª)"}
        giro = ((gb - ga + 180) % 360) - 180
    if not 30 <= abs(giro) <= 150:
        return {"erro": f"giro de {giro:.0f}° entre as medições: precisa ficar entre 30° e 150° (o ideal é 90°)"}
    h = None
    for m in (a, b):
        t = m.get("teto") or {}
        if t.get("confianca") in ("alta", "media"):
            h = t["r"]
            break
    out = G.combinar(a.get("ecos") or [], b.get("ecos") or [], giro, h)
    out["medicoes"] = [a.get("quando"), b.get("quando")]
    altura = a.get("altura_mesa", 0.75)
    if out.get("teto_m"):
        out["pe_direito_m"] = round(out["teto_m"] + altura, 2)
    e1, e2 = out.get("eixo_0_180_m"), out.get("eixo_90_270_m")
    if e1 and e2:
        out["area_m2"] = round(e1 * e2, 1)
        if out.get("pe_direito_m"):
            out["volume_m3"] = round(e1 * e2 * out["pe_direito_m"])
    out["referencial"] = "ângulos a partir do topo do celular na 1ª medição, anti-horário visto de cima"
    return out


def medir(a):
    """O teste original: uma captura (completo ou discreto). Mantido para comparar com a varredura."""
    eu = _eu()
    if not V.pegar_trava(eu, "medir"):
        t = V.trava_ocupada(eu) or {}
        return {"erro": f"o sonar já está em uso ({t.get('tipo', '?')}): espere terminar ou use acao=parar"}
    try:
        return _medir(a)
    finally:
        V.soltar_trava(eu)


def modelo3d(registro, pasta=None, titulo=None):
    """Medição guardada → página HTML (gira com o dedo, funciona sem internet), OBJ e cena JSON."""
    c = M3.cena(registro, titulo=titulo)
    caminhos = M3.salvar(c, pasta or MEDICOES)
    return {"caminhos": caminhos, "resumo": M3.resumo(c)}


def _medir(a):
    import numpy as np  # noqa: F401 — falha cedo e clara se faltar
    modo = a.get("modo", "completo") if a.get("modo") in ("completo", "discreto") else "completo"
    blocos = E.BLOCOS_DISCRETO if modo == "discreto" else E.BLOCOS_COMPLETO
    frac = max(0.2, min(float(a.get("volume", 0.6)), 1.0))
    altura_mesa = float(a.get("altura_mesa", 0.75))
    l_mic, delta = float(a.get("l_mic", E.L_MIC)), float(a.get("delta_mic", 0.0))
    avisos = []
    temp, fonte_t = temperatura(a.get("temperatura"))
    if temp is None and a.get("termometro", True):
        t = ler_termometro()
        if t and t.get("confianca") in ("alta", "media"):
            temp, fonte_t = float(t["ar_estimado_c"]), "termômetro da bateria (agora)"
    if temp is None:
        temp, fonte_t = TEMP_PADRAO, f"padrão {TEMP_PADRAO:.0f} °C (sem leitura confiável do termômetro)"
        avisos.append("sem temperatura: cada 3 °C de erro muda ~0,5 % nas distâncias")
    c = E.velocidade_som(temp)
    if a.get("bluetooth"):
        buscar_bluetooth()
    bt = resumo_bluetooth()
    ori = orientacao()
    if ori.get("deitado") is False:
        avisos.append(f"celular inclinado {ori['inclinacao_graus']:.0f}°: deite-o com a tela para cima")
    x, agenda = E.montar_sinal(blocos)
    os.makedirs(TMP, exist_ok=True)
    wav = os.path.join(TMP, "medicao.wav")
    antes, maximo = volume()
    alvo = max(1, int(round((maximo or 15) * frac)))
    tela = _tela()
    try:
        if antes is not None:
            subprocess.run(["termux-volume", "music", str(alvo)], capture_output=True, timeout=10, check=False)
        info = gravar(x, tela, wav)
    finally:
        if antes is not None:
            subprocess.run(["termux-volume", "music", str(antes)], capture_output=True, timeout=10, check=False)
    if "erro" in info:
        return {"erro": info["erro"], "gravador": info}
    try:
        d, taxa = E.ler_wav(wav)
        if taxa != E.TAXA:
            return {"erro": f"o gravador abriu a {taxa} Hz"}
        r = E.analisar(d, agenda, taxa, blocos, c, l_mic, delta)
    finally:
        if not a.get("guardar_audio"):
            try:
                os.remove(wav)
            except OSError:
                pass
    depois = orientacao()
    if ori.get("giro_graus") is not None and depois.get("giro_graus") is not None:
        if abs(((depois["giro_graus"] - ori["giro_graus"] + 180) % 360) - 180) > 5:
            avisos.append("o celular girou durante a medição: as direções ficam menos confiáveis")
    if info.get("canais", 2) < 2:
        avisos.append("só um microfone abriu: sem direção (kappa)")
    if info.get("saturadas") and max(info["saturadas"]) > 0:
        avisos.append("o microfone saturou: meça com volume menor")
    out, sala = interpretar(r, altura_mesa, bt, int(a.get("nulo", 24)))
    rt60 = (r["bandas"].get(r.get("principal"), {}).get("qualidade") or {}).get("rt60_s")
    registro = {"quando": time.strftime("%Y-%m-%d %H:%M:%S"), "t": round(time.time()), "modo": modo,
                "altura_mesa": altura_mesa, "temperatura_c": temp, "c_m_s": round(c, 1), "orientacao": ori,
                "ecos": r["ecos"], "teto": out["teto"], "paredes": out["paredes"], "medidas": out["medidas"],
                "pessoas": out["pessoas"], "objetos": out["objetos"], "encaixe": out.get("encaixe"),
                "mov": (r.get("mov") or {}).get("picos"), "rt60_s": rt60}
    # junta com a medição anterior (mesmo lugar, celular girado) ANTES de guardar: o 3D e o `ultima` usam a fusão
    prev = [m for m in anteriores(2) if m.get("t") != registro["t"]]
    duas = None
    if prev and registro["t"] - prev[-1].get("t", 0) <= 20 * 60:
        duas = fundir(prev[-1], registro)
        if "erro" not in duas:
            registro["duas_medicoes"] = duas
    caminho = guardar(registro)
    resposta = {**out, "condicoes": {"modo": modo, "temperatura_c": temp, "temperatura_de": fonte_t,
                                     "som_m_s": round(c, 1), "orientacao": ori,
                                     "volume": {"usado": alvo, "maximo": maximo, "restaurado": antes},
                                     "microfones": info.get("canais"), "fonte_audio": info.get("fonte"),
                                     "ambiente_dbfs": r.get("ambiente_dbfs"), "atraso_s": r.get("deslocamento_s")},
                "ecos": resumo_ecos(r["ecos"]), "guardado": caminho}
    if avisos:
        resposta["avisos"] = avisos
    if duas is not None and "erro" not in duas:
        resposta["duas_medicoes"] = duas
    else:
        resposta["dica"] = DICA_GIRO
    if a.get("modelo3d", True):
        try:
            m = modelo3d(registro)
            resposta["modelo3d"] = {"pagina": m["caminhos"]["html"], "obj": m["caminhos"]["obj"], **m["resumo"]}
        except Exception as e:  # noqa: BLE001 — sem teto ou paredes não há 3D; a medição vale do mesmo jeito
            resposta["modelo3d"] = {"erro": str(e)[:200]}
    return resposta


def testar():
    """Confere tudo sem tocar nenhum som."""
    itens = {}
    try:
        import numpy  # noqa: F401
        itens["numpy"] = "ok"
    except ImportError:
        itens["numpy"] = "falta (pkg install python-numpy)"
    try:
        tela = _tela()
        out, err, cod = tela.rish("echo ok", timeout=20)
        itens["shizuku"] = "ok" if (out or "").strip() == "ok" else f"falhou ({(err or out or '')[:120]})"
    except Exception as e:  # noqa: BLE001
        itens["shizuku"] = f"falhou ({str(e)[:160]})"
    jar, erro = compilar()
    itens["gravador_java"] = "ok" if jar else erro
    v, mx = volume()
    itens["volume"] = f"ok ({v}/{mx})" if v is not None else "termux-volume não respondeu"
    itens["orientacao"] = orientacao()
    t, fonte = temperatura()
    itens["temperatura"] = (f"{t} °C ({fonte})" if t is not None else
                            "sem leitura recente (o medir lê o termômetro antes)")
    bt = resumo_bluetooth()
    itens["bluetooth"] = f"busca de {bt['quando']}" if bt else "sem busca recente (bluetooth=true faz uma)"
    t = V.trava_ocupada(_eu())
    itens["sonar_livre"] = "sim" if not t else f"não: {t.get('tipo')} em andamento (sessão {t.get('sessao')})"
    cal = V.ler_json(os.path.join(MEDICOES, "calibracao.json"))
    if cal:
        itens["calibracao"] = {"quando": cal.get("quando"), "atraso_ms": (cal.get("atraso") or {}).get("mediana_ms"),
                               "linearidade": (cal.get("linearidade") or {}).get("leitura"),
                               "efeitos": (cal.get("gravador") or {}).get("efeitos")}
    pronto = itens["numpy"] == "ok" and itens["shizuku"] == "ok" and itens["gravador_java"] == "ok"
    return {"pronto": pronto, "itens": itens,
            "duracao_s": {m: round(len(E.montar_sinal(b)[0]) / E.TAXA, 1)
                          for m, b in (("completo", E.BLOCOS_COMPLETO), ("discreto", E.BLOCOS_DISCRETO),
                                       ("disparo da varredura", V.blocos(E, "rapido")))}}


def acao_modelo3d(a):
    """modelo3d: da última medição (padrão), de um arquivo guardado ou da varredura (sessao/pose)."""
    if a.get("sessao") or a.get("pose"):
        pasta = V.achar_pasta(_eu(), a)
        fim = V.ler_json(os.path.join(pasta or "", "final.json")) if pasta else None
        if not fim or not fim.get("modelo3d"):
            return {"erro": "essa varredura ainda não tem modelo 3D (termine a varredura antes)"}
        return {"varredura": pasta, **fim["modelo3d"]}
    arq = os.path.expanduser(a.get("medicao") or ULTIMA)
    if not os.path.isabs(arq):
        arq = os.path.join(MEDICOES, arq)
    try:
        with open(arq) as f:
            registro = json.load(f)
    except (OSError, ValueError):
        return {"erro": "nenhuma medição guardada ainda" if arq == ULTIMA else f"não li {arq}"}
    m = modelo3d(registro, titulo=a.get("titulo"))
    return {"pagina": m["caminhos"]["html"], "obj": m["caminhos"]["obj"], "cena": m["caminhos"]["cena"],
            **m["resumo"], "dica": "abra a página no navegador do celular (funciona sem internet)"}


def _versao():
    """A versão do controle-ir instalada (para o registro da galeria), ou None."""
    try:
        with open(os.path.join(AQUI, "..", "..", "controle_ir", "__init__.py"), encoding="utf-8") as f:
            for linha in f:
                if linha.startswith("__version__"):
                    return linha.split("=", 1)[1].strip().strip("\"'")
    except OSError:
        pass
    return None


def acao_galeria(a):
    """galeria: o documento da sala para o artefato "Salas em 3D" (banco do artefato, coleção `salas`), da varredura
    (sessao/pose) ou da última medição. Quem chama grava com db_write: op=set, path=salas/<id>, data=registro."""
    ctx = {k: a[k] for k in ("nome", "id", "fonte", "origem") if a.get(k)}
    ctx["versao"] = _versao()
    if a.get("sessao") or a.get("pose"):
        out = V.galeria(_eu(), a, ctx)
    else:
        try:
            with open(ULTIMA) as f:
                registro = json.load(f)
        except (OSError, ValueError):
            return {"erro": "nenhuma medição guardada ainda"}
        duas = bool(registro.get("duas_medicoes"))
        ctx.setdefault("origem", registro.get("origem") or (
            "duas medições no mesmo lugar, com o celular girado" if duas else
            f"uma medição ({registro.get('modo', 'completo')})"))
        ctx.update({k: registro.get(k) for k in ("temperatura_c", "c_m_s", "modo") if registro.get(k) is not None})
        ctx["poses"] = 1
        ecos = registro.get("ecos") or []
        teto = G.achar_teto(ecos) if ecos else None
        if teto and hasattr(G, "candidatos"):
            ctx["veredito"] = G.veredito(G.candidatos(ecos, teto, k=3))
        c = M3.cena(registro, titulo=a.get("nome"))
        out = {"registro": M3.registro_galeria(c, registro, ctx)}
    if out.get("registro"):
        out["dica"] = (f"grave no artefato Salas em 3D: db_write op=set path=salas/{out['registro']['id']} "
                       "data=registro (cada rastreamento vira uma sala nova na galeria)")
    return out


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--trabalho":  # o processo destacado da varredura/calibração
        V.trabalhar(_eu(), sys.argv[2])
        return
    a = json.loads(sys.stdin.read() or "{}")
    acao = a.get("acao", "medir")
    try:
        if acao == "medir":
            out = medir(a)
        elif acao == "varredura":
            out = V.iniciar(_eu(), a, "varredura")
        elif acao == "calibrar":
            out = V.iniciar(_eu(), a, "calibracao")
        elif acao == "estado":
            out = V.estado(_eu(), a)
        elif acao == "parar":
            out = V.parar(_eu())
        elif acao == "refazer":
            out = V.refazer(_eu(), a)
        elif acao == "avaliar":
            out = V.avaliar(_eu(), a)
        elif acao == "modelo3d":
            out = acao_modelo3d(a)
        elif acao == "galeria":
            out = acao_galeria(a)
        elif acao == "testar":
            out = testar()
        elif acao == "ultima":
            try:
                with open(ULTIMA) as f:
                    out = json.load(f)
                out["ecos"] = resumo_ecos(out.get("ecos") or [])
            except (OSError, ValueError):
                out = {"erro": "nenhuma medição guardada ainda"}
        elif acao == "combinar":
            ms = anteriores(2)
            out = fundir(ms[0], ms[1], a.get("giro")) if len(ms) == 2 else {"erro": "preciso de duas medições"}
        elif acao == "analisar":
            modo = a.get("modo", "completo")
            blocos = E.BLOCOS_DISCRETO if modo == "discreto" else E.BLOCOS_COMPLETO
            _, agenda = E.montar_sinal(blocos)
            d, taxa = E.ler_wav(os.path.expanduser(a["arquivo"]))
            temp, _ = temperatura(a.get("temperatura"))
            r = E.analisar(d, agenda, taxa, blocos, E.velocidade_som(temp if temp is not None else TEMP_PADRAO),
                           float(a.get("l_mic", E.L_MIC)), float(a.get("delta_mic", 0.0)))
            out, _ = interpretar(r, float(a.get("altura_mesa", 0.75)), resumo_bluetooth(), int(a.get("nulo", 24)))
            out["ecos"] = resumo_ecos(r["ecos"])
        else:
            out = {"erro": "acao deve ser medir, varredura, calibrar, estado, parar, refazer, avaliar, modelo3d, "
                           "galeria, testar, ultima, combinar ou analisar"}
    except Exception as e:  # noqa: BLE001 — SemShizuku e afins viram resposta clara
        out = {"erro": str(e)[:400]}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
