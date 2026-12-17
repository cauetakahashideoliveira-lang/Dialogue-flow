"""Fala → texto com tempos. Motores, na ordem: legendas do próprio vídeo (YouTube etc.), faster-whisper (PC e
nuvem), whisper.cpp (`whisper-cli`, bom no Termux) e, só se houver chave e `nuvem` permitido, Groq ou OpenAI.

Todos devolvem {"motor", "idioma", "segmentos": [{"ini", "fim", "texto", "palavras": [{"p","ini","fim"}]?}]}.
Chaves: variável de ambiente ou ~/.controle-ir/<nome>.key (groq.key, openai.key). Nunca vão para o resultado.
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid

PASTA = os.environ.get("CONTROLE_IR_DIR") or os.path.expanduser("~/.controle-ir")
ESPERADOS = ("pt", "en", "es")
DICA_PT = "Transcrição em português do Brasil, com pontuação. Vídeo de rede social ou conversa."


def chave(nome, var):
    k = os.environ.get(var)
    if k:
        return k.strip()
    try:
        with open(os.path.join(PASTA, f"{nome}.key")) as f:
            return f.read().strip() or None
    except OSError:
        return None


# ------------------------------------------------------------------------------------------------ legendas
def _limpar(t):
    t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", t).strip()


def ler_legenda(caminho):
    """json3 (YouTube) ou VTT/SRT → segmentos; remove as linhas repetidas das legendas automáticas."""
    segs = []
    if caminho.endswith(".json3"):
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
        for ev in d.get("events", []):
            txt = _limpar("".join(s.get("utf8", "") for s in ev.get("segs") or []))
            if txt:
                ini = ev.get("tStartMs", 0) / 1000
                segs.append({"ini": round(ini, 2), "fim": round(ini + ev.get("dDurationMs", 0) / 1000, 2),
                             "texto": txt})
    else:
        with open(caminho, encoding="utf-8", errors="ignore") as f:
            blocos = re.split(r"\n\s*\n", f.read())
        tempo = re.compile(r"(\d+:)?(\d+):(\d+)[.,](\d+)\s*-->\s*(\d+:)?(\d+):(\d+)[.,](\d+)")

        def seg(h, m, s, ms):
            return int((h or "0:")[:-1]) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
        for b in blocos:
            linhas = b.strip().splitlines()
            for i, l in enumerate(linhas):
                m = tempo.search(l)
                if m:
                    txt = _limpar(" ".join(linhas[i + 1:]))
                    if txt:
                        segs.append({"ini": round(seg(*m.group(1, 2, 3, 4)), 2),
                                     "fim": round(seg(*m.group(5, 6, 7, 8)), 2), "texto": txt})
                    break
    out = []  # legendas automáticas repetem a linha anterior ("rolagem")
    for s in segs:
        if out and (s["texto"] == out[-1]["texto"] or out[-1]["texto"].endswith(s["texto"])):
            out[-1]["fim"] = max(out[-1]["fim"], s["fim"])
            continue
        if out and s["texto"].startswith(out[-1]["texto"]):
            s["texto"] = s["texto"][len(out[-1]["texto"]):].strip() or s["texto"]
        out.append(s)
    return out


# ------------------------------------------------------------------------------------------- motores locais
def motores_disponiveis():
    m = []
    try:
        import faster_whisper  # noqa: F401
        m.append("faster_whisper")
    except Exception:  # noqa: BLE001
        pass
    if _whisper_cpp():
        m.append("whisper_cpp")
    if chave("groq", "GROQ_API_KEY"):
        m.append("groq")
    if chave("openai", "OPENAI_API_KEY"):
        m.append("openai")
    return m


def _whisper_cpp():
    """(binário, modelo) do whisper.cpp, se houver: binário no PATH e modelo ggml em ~/.controle-ir/modelos."""
    binario = shutil.which("whisper-cli") or shutil.which("whisper-cpp") or shutil.which("whisper.cpp")
    pasta = os.path.join(PASTA, "modelos")
    if not binario or not os.path.isdir(pasta):
        return None
    preferidos = ["ggml-large-v3-turbo-q5_0.bin", "ggml-small-q5_1.bin", "ggml-small.bin", "ggml-base-q5_1.bin",
                  "ggml-base.bin", "ggml-tiny.bin"]
    existentes = os.listdir(pasta)
    for p in preferidos + sorted(e for e in existentes if e.startswith("ggml-") and e.endswith(".bin")):
        if p in existentes:
            return binario, os.path.join(pasta, p)
    return None


def _dlls_cuda_windows():
    """No Windows, o ctranslate2 acha o cuBLAS/cuDNN das rodas pip `nvidia-*` só com as pastas registradas."""
    if os.name != "nt":
        return
    import glob
    import site
    for raiz in site.getsitepackages() + [site.getusersitepackages()]:
        for d in glob.glob(os.path.join(raiz, "nvidia", "*", "bin")):
            try:
                os.add_dll_directory(d)
            except OSError:
                pass
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")


def tem_cuda():
    try:
        _dlls_cuda_windows()
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:  # noqa: BLE001
        return False


PASTA_MODELOS = os.path.join(PASTA, "modelos", "faster-whisper")
REPOS = {"large-v3-turbo": "mobiuslabsgmbh/faster-whisper-large-v3-turbo", "turbo": "mobiuslabsgmbh/faster-whisper-large-v3-turbo",
         "small": "Systran/faster-whisper-small", "base": "Systran/faster-whisper-base",
         "medium": "Systran/faster-whisper-medium", "large-v3": "Systran/faster-whisper-large-v3"}
ARQUIVOS = ("config.json", "preprocessor_config.json", "tokenizer.json", "vocabulary.json", "vocabulary.txt",
            "model.bin")  # model.bin por último: a pasta só vale com ele inteiro


def _sem_xet():
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")


def modelo_padrao(cuda=None):
    return "large-v3-turbo" if (tem_cuda() if cuda is None else cuda) else "small"  # GPU: turbo é rápido e acerta mais


def pasta_do_modelo(modelo):
    return os.path.join(PASTA_MODELOS, modelo.replace("/", "--"))


def _baixar_arquivo(url, destino, tentativas=6, abrir=None):
    """HTTP simples com retomada (Range): o que já veio não se perde entre tentativas."""
    import time
    import urllib.error
    import urllib.request
    abrir = abrir or urllib.request.urlopen
    parcial = destino + ".parcial"
    for n in range(tentativas):
        ja = os.path.getsize(parcial) if os.path.exists(parcial) else 0
        pedido = urllib.request.Request(url, headers={"User-Agent": "controle-ir-midia",
                                                      **({"Range": f"bytes={ja}-"} if ja else {})})
        try:
            with abrir(pedido, timeout=60) as r:
                if ja and getattr(r, "status", 200) != 206:
                    ja = 0  # o servidor ignorou o Range: recomeça
                with open(parcial, "ab" if ja else "wb") as f:
                    while True:
                        bloco = r.read(1 << 20)
                        if not bloco:
                            break
                        f.write(bloco)
            os.replace(parcial, destino)
            return True
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False
            if e.code == 416:  # já estava completo
                os.replace(parcial, destino)
                return True
        except (OSError, TimeoutError):
            pass
        time.sleep(min(30, 2 ** n))
    raise RuntimeError(f"não consegui baixar {url} ({tentativas} tentativas)")


def baixar_modelo(modelo=None, abrir=None):
    """Baixa o modelo do faster-whisper para uma pasta comum, com retomada, e devolve (modelo, pasta).
    Não usa o huggingface_hub: no PC (16/12) tanto o hf_xet quanto o download dele travaram sem erro e sem
    progresso, enquanto um HTTP simples baixava a 4,7 MB/s."""
    modelo = modelo or modelo_padrao()
    if os.path.isdir(modelo):
        return modelo, modelo
    repo = REPOS.get(modelo, modelo if "/" in modelo else None)
    if not repo:
        raise RuntimeError(f"modelo desconhecido: {modelo}")
    pasta = pasta_do_modelo(modelo)
    os.makedirs(pasta, exist_ok=True)
    if os.path.exists(os.path.join(pasta, "model.bin")):
        return modelo, pasta
    for nome in ARQUIVOS:
        alvo = os.path.join(pasta, nome)
        if not os.path.exists(alvo):
            achou = _baixar_arquivo(f"https://huggingface.co/{repo}/resolve/main/{nome}", alvo, abrir=abrir)
            if not achou and nome in ("config.json", "model.bin"):
                raise RuntimeError(f"{repo} não tem {nome}")
    return modelo, pasta


def _vagas_gpu():
    """Quantos Whisper cabem na placa ao mesmo tempo: ~3 GB cada (large-v3-turbo em float16 + lote)."""
    v = os.environ.get("MIDIA_GPU_VAGAS")
    if v:
        return max(1, int(v))
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
        return max(1, int(r.stdout.split()[0]) // 3000)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return 1


def _travar(f):
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _soltar(f):
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass


@contextlib.contextmanager
def vaga_gpu(vagas=None, pasta=None, espera=0.3):
    """Só N processos usam a GPU ao mesmo tempo, entre processos (L2: 6 Whisper juntos numa placa de 8 GB
    ficaram parados sem erro). A trava é de arquivo: se o processo morrer, o sistema solta a vaga."""
    vagas = vagas or _vagas_gpu()
    pasta = pasta or os.path.join(PASTA, "gpu")
    os.makedirs(pasta, exist_ok=True)
    while True:
        for i in range(vagas):
            f = open(os.path.join(pasta, f"vaga-{i}.lock"), "a+")
            if _travar(f):
                try:
                    yield i
                finally:
                    _soltar(f)
                    f.close()
                return
            f.close()
        time.sleep(espera)


def faster_whisper(wav, modelo=None, idioma=None, dica=DICA_PT):
    _sem_xet()
    _dlls_cuda_windows()
    cuda = tem_cuda()
    if not cuda:
        return _faster_whisper(wav, modelo, idioma, dica, False)
    with vaga_gpu():
        return _faster_whisper(wav, modelo, idioma, dica, True)


def _faster_whisper(wav, modelo, idioma, dica, cuda):
    from faster_whisper import WhisperModel
    modelo = modelo or modelo_padrao(cuda)
    pasta_modelos = PASTA_MODELOS
    os.makedirs(pasta_modelos, exist_ok=True)
    _, local = baixar_modelo(modelo)  # pasta local já baixada (sem o huggingface_hub)
    m = WhisperModel(local, device="cuda" if cuda else "cpu", compute_type="float16" if cuda else "int8",
                     download_root=pasta_modelos,
                     cpu_threads=max(1, (os.cpu_count() or 2)))
    import audio  # decodifica pelo ffmpeg: o PyAV recente quebra o transcribe("arquivo") (av 19.1, dez/2026)
    x = audio.carregar(wav)
    motor = m
    extra = {}
    if cuda:  # na GPU, o pipeline em lote transcreve vários pedaços de uma vez (3–4x mais rápido)
        try:
            from faster_whisper import BatchedInferencePipeline
            motor, extra = BatchedInferencePipeline(model=m), {"batch_size": 16}
        except ImportError:
            pass

    def _rodar(lingua):
        return motor.transcribe(x, language=lingua, initial_prompt=dica, word_timestamps=True, vad_filter=True,
                                beam_size=5, **extra)

    segs, info = _rodar(idioma)
    if not idioma and (info.language not in ESPERADOS or info.language_probability < 0.6):
        # detecção fraca (modelo pequeno, voz ruim): o público aqui é brasileiro — força português
        segs, info = _rodar("pt")
    out = []
    for s in segs:
        out.append({"ini": round(s.start, 2), "fim": round(s.end, 2), "texto": s.text.strip(),
                    "palavras": [{"p": w.word.strip(), "ini": round(w.start, 2), "fim": round(w.end, 2)}
                                 for w in (s.words or [])]})
    return {"motor": f"faster-whisper/{modelo}", "idioma": info.language, "segmentos": out}


def whisper_cpp(wav, idioma=None, dica=DICA_PT):
    binario, modelo = _whisper_cpp()
    base = os.path.join(tempfile.mkdtemp(prefix="wcpp"), "saida")
    cmd = [binario, "-m", modelo, "-f", wav, "-l", idioma or "pt", "-oj", "-of", base, "--prompt", dica,
           "-t", str(max(1, (os.cpu_count() or 4) - 1))]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
    if r.returncode != 0 or not os.path.exists(base + ".json"):
        raise RuntimeError("whisper.cpp falhou: " + (r.stderr or "")[-300:])
    with open(base + ".json", encoding="utf-8", errors="ignore") as f:
        d = json.load(f)
    out = [{"ini": round(s["offsets"]["from"] / 1000, 2), "fim": round(s["offsets"]["to"] / 1000, 2),
            "texto": s["text"].strip()} for s in d.get("transcription", []) if s.get("text", "").strip()]
    return {"motor": "whisper.cpp/" + os.path.basename(modelo), "idioma": d.get("result", {}).get("language"),
            "segmentos": out}


# --------------------------------------------------------------------------------------------- motores na nuvem
def _multipart(campos, arquivo):
    limite = uuid.uuid4().hex
    partes = []
    for k, v in campos:
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    with open(arquivo, "rb") as f:
        dados = f.read()
    partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="file"; filename="audio.mp3"\r\n'
                  f"Content-Type: audio/mpeg\r\n\r\n".encode() + dados + b"\r\n")
    partes.append(f"--{limite}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={limite}"


def _api_whisper(url, k, modelo, mp3, idioma, dica):
    import urllib.request
    campos = [("model", modelo), ("response_format", "verbose_json"), ("timestamp_granularities[]", "segment"),
              ("timestamp_granularities[]", "word"), ("prompt", dica)]
    if idioma:
        campos.append(("language", idioma))
    corpo, tipo = _multipart(campos, mp3)
    req = urllib.request.Request(url, data=corpo, method="POST",
                                 headers={"Authorization": f"Bearer {k}", "Content-Type": tipo})
    with urllib.request.urlopen(req, timeout=600) as r:
        d = json.loads(r.read().decode())
    palavras = d.get("words") or []
    out = []
    for s in d.get("segments") or []:
        ws = [{"p": w["word"].strip(), "ini": round(w["start"], 2), "fim": round(w["end"], 2)} for w in palavras
              if s["start"] - 0.05 <= w["start"] < s["end"]]
        out.append({"ini": round(s["start"], 2), "fim": round(s["end"], 2), "texto": s["text"].strip(),
                    "palavras": ws})
    if not out and d.get("text"):
        out = [{"ini": 0.0, "fim": float(d.get("duration") or 0), "texto": d["text"].strip()}]
    return {"idioma": d.get("language"), "segmentos": out}


def _mp3(wav):
    """Áudio compacto para enviar (mono 16 kHz, 48 kbps: 1 h ≈ 21 MB, abaixo do limite de 25 MB)."""
    mp3 = os.path.splitext(wav)[0] + "-envio.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-ac", "1", "-ar", "16000", "-b:a", "48k", mp3],
                   check=True, timeout=600)
    return mp3


def groq(wav, idioma=None, dica=DICA_PT):
    d = _api_whisper("https://api.groq.com/openai/v1/audio/transcriptions", chave("groq", "GROQ_API_KEY"),
                     "whisper-large-v3-turbo", _mp3(wav), idioma, dica)
    d["motor"] = "groq/whisper-large-v3-turbo"
    return d


def openai(wav, idioma=None, dica=DICA_PT):
    d = _api_whisper("https://api.openai.com/v1/audio/transcriptions", chave("openai", "OPENAI_API_KEY"),
                     "whisper-1", _mp3(wav), idioma, dica)
    d["motor"] = "openai/whisper-1"
    return d


def _norm(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in t if not unicodedata.combining(c))).split())


def sem_eco_da_dica(segmentos, dica=DICA_PT):
    """Sem fala (silêncio, só música), o Whisper às vezes "transcreve" a própria dica ("Transcrição em
    português do Brasil"); trecho que é só um pedaço da dica sai (teste ao vivo no PC, 17/12)."""
    d = _norm(dica)
    return [s for s in segmentos if not (_norm(s.get("texto")) and _norm(s.get("texto")) in d)]


def transcrever(wav, motor="auto", modelo=None, idioma=None, nuvem=True, dica=DICA_PT):
    """Escolhe o motor e devolve o resultado + as tentativas que falharam (para o diagnóstico)."""
    disp = motores_disponiveis()
    if motor != "auto":
        ordem = [motor]
    else:
        ordem = [m for m in ("faster_whisper", "whisper_cpp") if m in disp]
        if nuvem:
            ordem += [m for m in ("groq", "openai") if m in disp]
    falhas = []
    for m in ordem:
        try:
            if m == "faster_whisper":
                d = faster_whisper(wav, modelo or os.environ.get("MIDIA_WHISPER_MODELO"), idioma, dica)
            elif m == "whisper_cpp":
                d = whisper_cpp(wav, idioma, dica)
            elif m == "groq":
                d = groq(wav, idioma, dica)
            elif m == "openai":
                d = openai(wav, idioma, dica)
            else:
                raise RuntimeError(f"motor desconhecido: {m}")
            d["segmentos"] = sem_eco_da_dica(d.get("segmentos") or [], dica)
            d["falhas"] = falhas
            return d
        except Exception as e:  # noqa: BLE001 — tenta o próximo motor
            falhas.append(f"{m}: {str(e)[:200]}")
    return {"motor": None, "segmentos": [], "falhas": falhas or ["nenhum motor de transcrição instalado"],
            "como_instalar": COMO_INSTALAR}


COMO_INSTALAR = {
    "pc_ou_nuvem": "pip install faster-whisper",
    "celular_termux": "controle-ir exec midia-instalar (whisper.cpp + modelo base/small em ~/.controle-ir/modelos)",
    "nuvem_opcional": "chave da Groq em ~/.controle-ir/groq.key (whisper-large-v3-turbo, rápido e barato)",
}


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["baixar"]:  # python transcrever.py baixar [modelo]
        print(json.dumps(dict(zip(("modelo", "pasta"), baixar_modelo((sys.argv[2:3] or [None])[0])))))
