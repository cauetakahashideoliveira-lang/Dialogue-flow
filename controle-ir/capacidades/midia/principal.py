"""midia — assistir e ouvir vídeo/áudio de verdade e devolver um DOSSIÊ que o Claude lê: transcrição com tempos,
como cada trecho foi dito (tom, volume, ritmo, pausas, final subindo/descendo, comparado com o próprio falante),
sons que não são fala (música, silêncio, ruído/aplauso), quadros-chave nos cortes (sem repetidos), mosaicos com
carimbo de tempo, texto na tela (OCR) e, opcional, um segundo olhar/ouvido do Gemini sobre o vídeo inteiro.

Fontes: link (YouTube, Instagram, TikTok, X, Facebook… pelo yt-dlp; legendas do próprio vídeo dispensam o Whisper),
arquivo local, ou a TELA do celular (gravação pelo Shizuku + microfone, para o que só existe dentro de um app).

Uso pelo conector (JSON na entrada padrão):
  {"acao": "assistir", "url": "..."}             → começa em segundo plano e devolve o id
  {"acao": "estado", "id": "..."}                 → etapa / pronto + resumo
  {"acao": "ver", "id": "...", "parte": "resumo|transcricao|quadros|mosaico|quadro", "indice": 1}
  {"acao": "listar"} | {"acao": "apagar", "id": "..."} | {"acao": "diagnostico"}
Uso direto (PC, nuvem do Claude Code):  python3 principal.py <url|arquivo> [--saida PASTA] [--modelo small]
  [--segundo-olhar] [--sem-ocr] [--perfil fala] [--manter]   → imprime o caminho do dossie.md
"""
from __future__ import annotations

import base64
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

import audio  # noqa: E402
import transcrever as tr  # noqa: E402
import video  # noqa: E402

BASE = os.environ.get("CONTROLE_IR_DIR") or os.path.expanduser("~/.controle-ir")
PASTA = os.path.join(BASE, "midia")
RISH = os.path.join(BASE, "rish", "rish")
COMPARTILHADA = os.environ.get("CONTROLE_IR_COMPARTILHADA") or "/storage/emulated/0/Download/.controle-ir-tela"
LIMITE_IMAGEM = 110_000  # bytes do JPEG devolvido pelo conector (o base64 precisa caber na resposta)
SUB_LANGS = "pt-orig,pt,pt-BR,en-orig,en"  # sem curingas: as faixas traduzidas automáticas dão HTTP 429
EXT_MIDIA = (".mp4", ".mkv", ".webm", ".mov", ".m4a", ".mp3", ".opus", ".ogg", ".wav", ".flac", ".aac", ".3gp")


def emitir(d):
    print(json.dumps(d, ensure_ascii=False))


def ler_json(c, padrao=None):
    try:
        with open(c, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def gravar_json(c, d):
    os.makedirs(os.path.dirname(c), exist_ok=True)
    tmp = c + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, c)


def hms(t):
    t = max(0.0, float(t or 0))
    m, s = divmod(int(t), 60)
    return f"{m:02d}:{s:02d}"


# ============================================================================================== obter a mídia
def _ytdlp():
    if shutil.which("yt-dlp"):
        return ["yt-dlp"]
    try:
        import yt_dlp  # noqa: F401
        return [sys.executable, "-m", "yt_dlp"]
    except ImportError:
        return None


def baixar(url, pasta, somente_audio=False, max_altura=720, cookies=False):
    cmd = _ytdlp()
    if not cmd:
        raise RuntimeError("yt-dlp ausente: pip install -U \"yt-dlp[default]\"")
    # H.264 primeiro: AV1/VP9 (o padrão do YouTube) custa várias vezes mais CPU para decodificar; com 4 vídeos ao
    # mesmo tempo, os cortes de cena levaram 124 s (17/12). Áudio m4a junto (o par mais comum de mp4)
    h = max_altura
    fmt = "ba/b" if somente_audio else (f"bv*[height<={h}][vcodec^=avc1]+ba[ext=m4a]/bv*[height<={h}][vcodec^=avc1]+ba/"
                                        f"bv*[height<={h}]+ba/b[height<={h}]/b")
    cmd = cmd + ["--no-playlist", "--no-write-playlist-metafiles", "--max-filesize", "400M", "-f", fmt, "--write-info-json", "--write-subs",
                 "--write-auto-subs", "--sub-langs", SUB_LANGS, "--sub-format", "json3/vtt/best", "--ignore-errors",
                 "--no-progress", "--restrict-filenames", "--concurrent-fragments", "8",
                 "--http-chunk-size", "10M", "-o", os.path.join(pasta, "origem.%(ext)s")]
    if shutil.which("node") and not shutil.which("deno"):
        cmd += ["--js-runtimes", "node"]  # YouTube exige um runtime JS desde 2025.11 (no Termux: nodejs-lts)
    arq_cookies = os.path.join(BASE, "cookies.txt")
    if cookies and os.path.exists(arq_cookies):  # só cookies da conta do próprio dono, nunca de terceiros
        cmd += ["--cookies", arq_cookies]
    r = subprocess.run(cmd + [url], capture_output=True, text=True, timeout=1800)
    midias = [f for f in glob.glob(os.path.join(pasta, "origem.*")) if f.lower().endswith(EXT_MIDIA)]
    if not midias:
        erro = (r.stderr or r.stdout or "")[-600:]
        dica = ""
        if re.search(r"not a bot", erro, re.I):
            dica = (" O YouTube barrou este IP como robô (acontece na nuvem): rode pelo PC, que tem IP de casa, "
                    "ou use o Gemini assistindo pelo link.")
        elif re.search(r"login|cookies|sign in|private", erro, re.I):
            dica = (" Conteúdo pede login: com o ok do dono, exporte os cookies da conta DELE para "
                    "~/.controle-ir/cookies.txt e repita com cookies=true; ou use origem=tela.")
        elif re.search(r"403|blocked|IP address", erro, re.I):
            dica = (" O site bloqueou este IP (comum em servidores na nuvem): rode pelo PC (pc_executar) ou pelo "
                    "celular, ou use o Gemini assistindo pelo link (chave em ~/.controle-ir/gemini.key).")
        raise RuntimeError("o download falhou: " + erro.strip() + dica)
    meta, legendas = _meta_e_legendas(pasta)
    return midias[0], meta, legendas


def sem_download(url, pasta, cookies=False):
    """Quando a mídia não baixa (site bloqueia o IP da nuvem, login): metadados + legendas + miniatura. A fala vem
    da legenda; a imagem, da miniatura e (com chave) do Gemini assistindo o link direto."""
    cmd = _ytdlp()
    if not cmd:
        return None, {}, [], None
    cmd = cmd + ["--skip-download", "--no-playlist", "--no-write-playlist-metafiles", "--write-info-json", "--write-subs", "--write-auto-subs",
                 "--sub-langs", SUB_LANGS, "--sub-format", "json3/vtt/best", "--write-thumbnail",
                 "--convert-thumbnails", "jpg", "--ignore-errors", "--no-progress", "-o",
                 os.path.join(pasta, "origem.%(ext)s")]
    if shutil.which("node") and not shutil.which("deno"):
        cmd += ["--js-runtimes", "node"]
    arq_cookies = os.path.join(BASE, "cookies.txt")
    if cookies and os.path.exists(arq_cookies):
        cmd += ["--cookies", arq_cookies]
    subprocess.run(cmd + [url], capture_output=True, text=True, timeout=600)
    meta, legendas = _meta_e_legendas(pasta)
    capa = (glob.glob(os.path.join(pasta, "origem*.jpg")) + glob.glob(os.path.join(pasta, "origem*.webp")) or [None])[0]
    return None, meta, legendas, capa


def _duracao_pelo_link(url):
    """Duração (s) pelos metadados do yt-dlp, sem baixar; None se não der."""
    cmd = _ytdlp()
    if not cmd:
        return None
    r = subprocess.run(cmd + ["--skip-download", "--no-playlist", "--print", "duration", url], capture_output=True,
                       text=True, timeout=120)
    try:
        return int(float(r.stdout.strip().splitlines()[-1])) + 5
    except (ValueError, IndexError):
        return None


def oembed(url, pasta):
    """Título, autor e miniatura pelo oEmbed público (YouTube, Vimeo, TikTok) — funciona mesmo quando o site
    barra o download. Devolve (meta, caminho_da_miniatura)."""
    import urllib.parse
    import urllib.request
    pontos = {r"youtube\.com|youtu\.be": "https://www.youtube.com/oembed?format=json&url=",
              r"vimeo\.com": "https://vimeo.com/api/oembed.json?url=",
              r"tiktok\.com": "https://www.tiktok.com/oembed?url="}
    for padrao, base in pontos.items():
        if re.search(padrao, url):
            try:
                req = urllib.request.Request(base + urllib.parse.quote(url, safe=""),
                                             headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    o = json.loads(r.read().decode())
            except Exception:  # noqa: BLE001
                return {}, None
            meta = {"title": o.get("title"), "uploader": o.get("author_name"), "webpage_url": url,
                    "extractor": o.get("provider_name")}
            capa = None
            if o.get("thumbnail_url"):
                capa = os.path.join(pasta, "origem-capa.jpg")
                try:
                    urllib.request.urlretrieve(o["thumbnail_url"], capa)
                except Exception:  # noqa: BLE001
                    capa = None
            return {k: v for k, v in meta.items() if v}, capa
    return {}, None


def _meta_e_legendas(pasta):
    infos = [ler_json(f, {}) or {} for f in glob.glob(os.path.join(pasta, "origem*.info.json"))]
    # numa busca (ytsearch) há o info da lista e o do vídeo: vale o que tem duração
    info = next((i for i in infos if i.get("duration")), infos[0] if infos else {})
    legendas = sorted(glob.glob(os.path.join(pasta, "origem*.json3")) + glob.glob(os.path.join(pasta, "origem*.vtt")))
    legendas.sort(key=lambda p: (0 if re.search(r"\.pt(-orig|-BR)?\.", p) else 1 if ".en" in p else 2))
    meta = {k: info.get(k) for k in ("title", "uploader", "channel", "upload_date", "duration", "view_count",
                                      "like_count", "comment_count", "webpage_url", "extractor", "description",
                                      "chapters")}
    if meta.get("description"):
        meta["description"] = meta["description"][:1500]
    if meta.get("chapters"):
        meta["chapters"] = [{"t": c.get("start_time"), "titulo": c.get("title")} for c in meta["chapters"]][:60]
    for f in glob.glob(os.path.join(pasta, "origem*.info.json")):
        os.remove(f)  # o info.json traz formatos e URLs assinadas: guardamos só o resumo
    return {k: v for k, v in meta.items() if v}, legendas


def gravar_tela(pasta, segundos=30, microfone=True):
    """Grava a tela do celular pelo Shizuku (screenrecord, até 180 s, sem som interno) e, junto, o microfone
    (pega o som que sai do alto-falante). Para o que só existe dentro de um app."""
    segundos = max(3, min(int(segundos), 180))
    if not os.path.exists(RISH):
        raise RuntimeError("Shizuku/rish não instalado: a gravação de tela precisa dele (veja a capacidade tela)")
    os.makedirs(COMPARTILHADA, exist_ok=True)
    tela = os.path.join(COMPARTILHADA, "midia-tela.mp4")
    if os.path.exists(tela):
        os.remove(tela)
    mic = os.path.join(pasta, "microfone.m4a")
    env = dict(os.environ, RISH_APPLICATION_ID="com.termux")
    if microfone and shutil.which("termux-microphone-record"):
        subprocess.run(["termux-microphone-record", "-q"], capture_output=True, timeout=10)
        subprocess.run(["termux-microphone-record", "-f", mic, "-l", str(segundos), "-e", "aac", "-r", "44100"],
                       capture_output=True, timeout=15)
    subprocess.run(["sh", RISH, "-c", f"screenrecord --time-limit {segundos} --bit-rate 4000000 {tela}"],
                   capture_output=True, timeout=segundos + 30, env=env)
    time.sleep(1.5)
    if not os.path.exists(tela) or os.path.getsize(tela) < 1000:
        raise RuntimeError("a gravação de tela não gerou arquivo (Shizuku ativo?)")
    destino = os.path.join(pasta, "origem.mp4")
    if os.path.exists(mic) and os.path.getsize(mic) > 1000:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tela, "-i", mic, "-map", "0:v", "-map", "1:a", "-c:v",
                        "copy", "-c:a", "aac", "-shortest", destino], capture_output=True, timeout=300)
    if not os.path.exists(destino):
        shutil.copy(tela, destino)
    for f in (tela, mic):
        if os.path.exists(f):
            os.remove(f)
    return destino, {"title": f"gravação da tela ({segundos} s)", "extractor": "tela"}, []


# ================================================================================================ análise
def _trabalhadores():
    """Threads para quadros/OCR. No lote, cada processo recebe a sua parte da CPU (MIDIA_TRABALHADORES), em vez de
    4 processos x 8 threads brigando pelos mesmos núcleos."""
    try:
        return max(1, int(os.environ.get("MIDIA_TRABALHADORES") or 0)) if os.environ.get("MIDIA_TRABALHADORES") \
            else min(8, os.cpu_count() or 2)
    except ValueError:
        return min(8, os.cpu_count() or 2)


def _etapa(pasta, etapa, **extra):
    e = ler_json(os.path.join(pasta, "estado.json"), {}) or {}
    agora = time.time()
    if e.get("etapa") and e.get("etapa_desde"):  # quanto cada etapa levou (para achar o gargalo)
        tempos = e.setdefault("tempos", {})
        tempos[e["etapa"]] = round(tempos.get(e["etapa"], 0) + agora - e["etapa_desde"], 2)
    e.update(etapa=etapa, atualizado=agora, etapa_desde=agora, **extra)
    gravar_json(os.path.join(pasta, "estado.json"), e)


def analisar(pasta, args):
    os.makedirs(pasta, exist_ok=True)
    t0 = time.time()
    _etapa(pasta, "obtendo a mídia", status="rodando", inicio=t0)
    capa, falha_download = None, None
    if os.name == "nt" and (args.get("origem") == "tela" or (args.get("url") and args.get("navegador"))):
        # PC Windows: assiste de verdade — abre o link (opcional) e grava tela + som do sistema
        import captura_pc
        url = args.get("url") if args.get("navegador") else None
        segundos = args.get("segundos")
        meta = {"title": f"gravação da tela do PC", "extractor": "tela_pc"}
        if url:
            m2, _ = oembed(url, pasta)
            meta = dict(m2 or {}, webpage_url=url, extractor="navegador_pc")
            if not segundos:
                segundos = _duracao_pelo_link(url) or 300
        midia = os.path.join(pasta, "origem.mp4")
        _etapa(pasta, f"assistindo no PC ({int(segundos or 30)} s)")
        cap = captura_pc.gravar(midia, segundos or 30, url=url)
        if not cap["som_do_sistema"]:
            meta["aviso_som"] = cap["erro_som"]
        legendas = []
    elif args.get("url"):
        try:
            midia, meta, legendas = baixar(args["url"], pasta, bool(args.get("somente_audio")),
                                           int(args.get("max_altura", 720)), bool(args.get("cookies")))
        except RuntimeError as e:
            falha_download = str(e)[:400]
            _etapa(pasta, "sem download: legendas, metadados e miniatura")
            midia, meta, legendas, capa = sem_download(args["url"], pasta, bool(args.get("cookies")))
            if not (meta or legendas):
                meta, capa = oembed(args["url"], pasta)
            import gemini
            if not (meta or legendas) and not (gemini.disponivel() and gemini.aceita_url(args["url"])):
                raise
        if not meta.get("webpage_url"):
            meta["webpage_url"] = args["url"]
    elif args.get("arquivo"):
        orig = os.path.expanduser(args["arquivo"])
        if not os.path.isfile(orig):
            raise RuntimeError(f"arquivo não encontrado: {orig}")
        midia, meta, legendas = orig, {"title": os.path.basename(orig), "arquivo": orig}, []
    elif args.get("origem") == "tela" and os.name != "nt":
        midia, meta, legendas = gravar_tela(pasta, args.get("segundos", 30), args.get("microfone", True))
    else:
        raise RuntimeError("diga o que assistir: url=, arquivo= ou origem='tela'")

    if midia is None:
        return _analisar_sem_midia(pasta, args, meta, legendas, capa, falha_download, t0)
    info = video.sondar(midia)
    if not info["duracao_s"]:
        raise RuntimeError("não consegui ler a mídia (formato ou arquivo corrompido)")
    d = {"id": os.path.basename(pasta), "fonte": meta, "midia": info, "avisos": []}

    # a parte visual inteira (cortes, quadros, OCR) roda numa thread enquanto o áudio é analisado: são
    # processos ffmpeg/tesseract de um lado e numpy do outro (no PC, ~40 s a menos por vídeo longo)
    from concurrent.futures import ThreadPoolExecutor
    tempos_visao = {}

    def _olhar():
        t = time.time()
        cortes = video.pontuar_cortes(midia, 4, info.get("duracao_s"))
        tempos_visao["cortes de cena"] = round(time.time() - t, 2)
        escolhidos = video.escolher_tempos(info["duracao_s"], cortes, args.get("perfil", "rede"),
                                           int(args.get("max_quadros", 60)))
        pq = os.path.join(pasta, "quadros")
        os.makedirs(pq, exist_ok=True)
        usar_ocr = bool(args.get("ocr", True) and shutil.which("tesseract"))

        def _um(tm):  # cada quadro é um ffmpeg com busca direta: em paralelo
            tq, motivo = tm
            arq = os.path.join(pq, f"q{int(tq * 10):06d}.jpg")
            ok = video.extrair_quadro(midia, tq, arq, int(args.get("largura", 1280)), para_ocr=usar_ocr)
            return {"t": tq, "motivo": motivo, "arquivo": arq} if ok else None

        t = time.time()
        qs = None
        if (info.get("duracao_s") or 0) > video.LONGO_S:  # cortes vieram dos quadros-chave: uma passada só
            qs = video.extrair_quadros_chave(midia, escolhidos, [c[0] for c in cortes], pq,
                                             int(args.get("largura", 1280)), para_ocr=usar_ocr)
        else:  # vídeo curto: uma passada pelo vídeo inteiro (L3)
            qs = video.extrair_quadros_juntos(midia, escolhidos, pq, int(args.get("largura", 1280)),
                                              para_ocr=usar_ocr)
        if qs is None:
            with ThreadPoolExecutor(max_workers=_trabalhadores()) as ex:
                qs = [q for q in ex.map(_um, escolhidos) if q]
        qs = video.sem_repetidos(qs)
        tempos_visao[f"{len(escolhidos)} quadros"] = round(time.time() - t, 2)
        if usar_ocr:
            t = time.time()
            with ThreadPoolExecutor(max_workers=_trabalhadores()) as ex:
                for q, texto in zip(qs, ex.map(lambda q: video.ocr(q["arquivo"]), qs)):
                    q["texto_na_tela"] = texto
            tempos_visao["OCR"] = round(time.time() - t, 2)
        for f in glob.glob(os.path.join(pq, "*.ocr.png")):  # inclusive dos quadros repetidos descartados
            os.remove(f)
        return qs

    _fundo = ThreadPoolExecutor(max_workers=1)
    olhar_futuro = _fundo.submit(_olhar) if info["tem_video"] and args.get("quadros", True) else None
    # ---- áudio: transcrição + prosódia + eventos
    trechos, eventos, base = [], [], {}
    if info["tem_audio"]:
        _etapa(pasta, "ouvindo (transcrição)")
        wav = os.path.join(pasta, "audio.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", midia, "-vn", "-ac", "1", "-ar", "16000", wav],
                       check=True, timeout=1800)
        legenda_usada = None
        if legendas and args.get("legendas", True):
            try:
                segs = tr.ler_legenda(legendas[0])
                if segs:
                    legenda_usada = os.path.basename(legendas[0])
                    trans = {"motor": f"legenda do próprio vídeo ({legenda_usada})", "segmentos": segs}
            except (OSError, ValueError):
                segs = None
        if not legenda_usada:
            if args.get("transcrever", True):
                trans = tr.transcrever(wav, args.get("motor", "auto"), args.get("modelo"), args.get("idioma"),
                                       bool(args.get("nuvem", True)))
            else:
                trans = {"motor": None, "segmentos": []}
        d["transcricao"] = {k: v for k, v in trans.items() if k != "segmentos"}
        for f in trans.get("falhas") or []:
            d["avisos"].append("transcrição: " + f)
        _etapa(pasta, "ouvindo (tom e sons)")
        x = audio.carregar(wav)
        f0 = audio.f0_yin(x)
        db = audio.energia_db(x)
        segs = trans.get("segmentos") or []
        if not segs:  # sem transcrição: trechos pelos blocos de fala
            segs = [{"ini": a, "fim": b, "texto": ""} for c, a, b in audio.resumir_eventos(audio.eventos(x, f0=f0, db=db))
                    if c == "fala"]
        for s in segs:
            palavras = s.get("palavras") or (s["texto"].split() if s.get("texto") else None)
            c = audio.caracteristicas(x, s["ini"], s["fim"], f0, db, palavras=palavras)
            c["texto"] = s.get("texto", "")
            trechos.append(c)
        trechos, base = audio.rotular(trechos)
        eventos = audio.resumir_eventos(audio.com_fala(audio.eventos(x, f0=f0, db=db), segs))
        # pausa ANTES de cada trecho (silêncio dramático, hesitação)
        for a, b in zip(trechos, trechos[1:]):
            b["pausa_antes_s"] = round(max(0.0, b["ini"] - a["fim"]), 2)
        if not args.get("manter"):
            os.remove(wav)
    else:
        d["avisos"].append("a mídia não tem áudio")
    d["fala"] = trechos
    d["voz_base"] = base
    d["sons"] = [{"tipo": c, "ini": a, "fim": b} for c, a, b in eventos]

    # ---- vídeo: cortes, quadros, OCR, mosaicos
    quadros, folhas = [], []
    if olhar_futuro:
        _etapa(pasta, "olhando (quadros e texto na tela)")
        quadros = olhar_futuro.result()
        d["tempos_visao"] = tempos_visao
        for i, q in enumerate(quadros, 1):
            q["n"] = i
            q["fala_perto"] = " ".join(t["texto"] for t in trechos
                                       if t["fim"] >= q["t"] - 1.5 and t["ini"] <= q["t"] + 1.5)[:300]
        folhas = video.mosaicos(quadros, pasta)
    d["quadros"] = quadros
    d["mosaicos"] = folhas
    d["cortes_de_cena"] = sum(1 for q in quadros if q["motivo"] == "corte")

    # ---- segundo olhar (opcional, sai do aparelho)
    if args.get("segundo_olhar"):
        _etapa(pasta, "segundo olhar (Gemini)")
        ext = os.path.splitext(midia)[1].lower()
        mime = {".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime", ".mkv": "video/x-matroska",
                ".mp3": "audio/mp3", ".m4a": "audio/mp4", ".wav": "audio/wav", ".ogg": "audio/ogg",
                ".opus": "audio/ogg"}.get(ext, "video/mp4")
        _segundo_olhar(d, midia, mime)

    if args.get("manter"):
        d["midia_salva"] = midia
    elif args.get("url") or args.get("origem") == "tela":
        for f in glob.glob(os.path.join(pasta, "origem*")):
            os.remove(f)  # uso privado: fica só o dossiê e os quadros, nunca a cópia do vídeo (o arquivo do dono fica)
    d["segundos_de_analise"] = round(time.time() - t0, 1)
    gravar_json(os.path.join(pasta, "dossie.json"), d)
    with open(os.path.join(pasta, "dossie.md"), "w", encoding="utf-8") as f:
        f.write(dossie_md(d, pasta))
    _etapa(pasta, "pronto", status="pronto", fim=time.time())
    return d


def _segundo_olhar(d, origem, mime=None):
    import gemini
    try:
        if mime is None:
            d["segundo_olhar"] = gemini.analisar_url(origem)
        else:
            d["segundo_olhar"] = gemini.analisar(origem, mime)
    except Exception as e:  # noqa: BLE001
        d["segundo_olhar"] = {"erro": str(e)[:300]}


def _analisar_sem_midia(pasta, args, meta, legendas, capa, falha, t0):
    """Assistir sem o arquivo: fala pela legenda, imagem pela miniatura e, se houver chave do Gemini, o vídeo
    inteiro assistido pelo link (YouTube) — tom, cenas e sons sem baixar nada."""
    import gemini
    d = {"id": os.path.basename(pasta), "fonte": meta, "avisos": [],
         "midia": {"duracao_s": float(meta.get("duration") or 0), "tem_video": False, "tem_audio": False},
         "modo": "sem_download"}
    d["avisos"].append("vídeo não baixado aqui (" + (falha or "sem arquivo")[:160] + "); análise por legendas, "
                       "metadados e miniatura")
    trechos = []
    if legendas:
        segs = tr.ler_legenda(legendas[0])
        d["transcricao"] = {"motor": f"legenda do próprio vídeo ({os.path.basename(legendas[0])})"}
        for s in segs:
            trechos.append({"ini": s["ini"], "fim": s["fim"], "texto": s["texto"],
                            "leitura": "tom não medido (sem áudio)"})
    else:
        d["avisos"].append("sem legenda: não há fala transcrita")
    d["fala"], d["voz_base"], d["sons"] = trechos, {}, []
    quadros = []
    if capa:
        pq = os.path.join(pasta, "quadros")
        os.makedirs(pq, exist_ok=True)
        destino = os.path.join(pq, "capa.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", capa, "-vf", "scale='min(1280,iw)':-2", destino],
                       capture_output=True, timeout=60)
        if os.path.exists(destino):
            q = {"t": 0.0, "motivo": "miniatura", "arquivo": destino, "n": 1}
            if args.get("ocr", True) and shutil.which("tesseract"):
                q["texto_na_tela"] = video.ocr(destino)
            quadros.append(q)
    d["quadros"], d["mosaicos"], d["cortes_de_cena"] = quadros, [], 0
    url = meta.get("webpage_url") or args.get("url") or ""
    if args.get("segundo_olhar", True) and gemini.disponivel() and gemini.aceita_url(url):
        _etapa(pasta, "Gemini assistindo pelo link")
        _segundo_olhar(d, url)
    elif not gemini.disponivel():
        d["avisos"].append("para ver as cenas e ouvir o tom sem baixar: chave do Gemini (~/.controle-ir/gemini.key "
                           "ou GEMINI_API_KEY), ou rode pelo PC/celular, que baixam o vídeo")
    for f in glob.glob(os.path.join(pasta, "origem*")):
        os.remove(f)
    d["segundos_de_analise"] = round(time.time() - t0, 1)
    gravar_json(os.path.join(pasta, "dossie.json"), d)
    with open(os.path.join(pasta, "dossie.md"), "w", encoding="utf-8") as f:
        f.write(dossie_md(d, pasta))
    _etapa(pasta, "pronto", status="pronto", fim=time.time())
    return d


# ================================================================================================ dossiê
def dossie_md(d, pasta):
    m, info = d.get("fonte", {}), d.get("midia", {})
    L = [f"# Dossiê de mídia — {m.get('title') or d['id']}", ""]
    for k, rot in (("uploader", "Autor"), ("upload_date", "Publicado"), ("webpage_url", "Link"),
                   ("view_count", "Visualizações"), ("like_count", "Curtidas"), ("comment_count", "Comentários")):
        if m.get(k) is not None:
            v = m[k]
            if k == "upload_date" and re.fullmatch(r"\d{8}", str(v)):
                v = f"{str(v)[6:]}/{str(v)[4:6]}/{str(v)[:4]}"
            elif k.endswith("_count") and isinstance(v, int):
                v = f"{v:,}".replace(",", ".")
            L.append(f"- **{rot}:** {v}")
    if info.get("tem_video") or info.get("tem_audio"):
        L.append(f"- **Duração:** {hms(info.get('duracao_s'))} · vídeo "
                 f"{str(info.get('largura')) + 'x' + str(info.get('altura')) if info.get('tem_video') else 'não'} "
                 f"· áudio {'sim' if info.get('tem_audio') else 'não'}")
    elif info.get("duracao_s"):
        L.append(f"- **Duração:** {hms(info.get('duracao_s'))}")
    if d.get("transcricao"):
        L.append(f"- **Transcrição:** {d['transcricao'].get('motor') or 'nenhuma'}")
    L.append(f"- **Quadros-chave:** {len(d.get('quadros', []))} ({d.get('cortes_de_cena', 0)} cortes de cena) · "
             f"mosaicos: {len(d.get('mosaicos', []))}")
    for a in d.get("avisos", []):
        L.append(f"- ⚠ {a}")
    if d.get("modo") == "sem_download":
        L.append("- **Modo:** sem download — fala pela legenda; imagem pela miniatura e pelo segundo olhar")
    if m.get("description"):
        L += ["", "## Descrição do post", "", m["description"].strip()]
    if m.get("chapters"):
        L += ["", "## Capítulos", ""] + [f"- `[{hms(c['t'])}]` {c['titulo']}" for c in m["chapters"]]
    if d.get("sons"):
        tot = {}
        for x in d["sons"]:
            tot[x["tipo"]] = tot.get(x["tipo"], 0) + x["fim"] - x["ini"]
        L += ["", "## Paisagem sonora (janelas de 1 s)", "",
              "Total: " + ", ".join(f"{k} {int(v)} s" for k, v in sorted(tot.items(), key=lambda kv: -kv[1])) +
              " (fundo = trilha ou ambiente sem voz; ruido = espectro plano, como aplauso ou multidão)", "",
              " · ".join(f"{hms(s['ini'])}–{hms(s['fim'])} {s['tipo']}" for s in d["sons"] if s["fim"] - s["ini"] >= 2
                         or s["tipo"] in ("musica", "silencio"))]
    if d.get("voz_base"):
        b = d["voz_base"]
        L += ["", "## Voz de referência (mediana do arquivo)", "",
              f"tom {b.get('tom_hz')} Hz · volume {b.get('volume_db')} dBFS · {b.get('silabas_s')} sílabas/s · "
              f"faixa {b.get('faixa_st')} semitons. As leituras abaixo comparam cada trecho com ESTA base."]
    if d.get("fala"):
        L += ["", "## Fala, com o jeito que foi dita", "",
              "Formato: `[tempo] \"texto\"` → leitura da voz (números: z = desvios do normal do falante; "
              "final em semitons/s; + sobe, − desce).", ""]
        for t in d["fala"]:
            z = t.get("z", {})
            nums = ", ".join(f"{k.split('_')[0]} {v:+}" for k, v in z.items()) or "sem áudio medido"
            extra = []
            if t.get("final_st_s") is not None:
                extra.append(f"final {t['final_st_s']:+}")
            if t.get("pausa_antes_s", 0) >= 0.6:
                extra.append(f"pausa de {t['pausa_antes_s']} s antes")
            L.append(f"- `[{hms(t['ini'])}–{hms(t['fim'])}]` \"{t.get('texto') or '…'}\"  \n"
                     f"  → **{t['leitura']}** ({nums}{'; ' + ', '.join(extra) if extra else ''})")
    if d.get("quadros"):
        L += ["", "## O que aparece (quadros-chave)", ""]
        for q in d["quadros"]:
            linha = f"- **Q{q['n']}** `[{hms(q['t'])}]` ({q['motivo']}) `{os.path.relpath(q['arquivo'], pasta)}`"
            if q.get("texto_na_tela"):
                linha += f"  \n  texto na tela (OCR): {q['texto_na_tela']}"
            if q.get("fala_perto"):
                linha += f"  \n  falando: \"{q['fala_perto']}\""
            L.append(linha)
    if d.get("mosaicos"):
        L += ["", "## Mosaicos (visão geral, 3x3, carimbo de tempo em cada quadro)", ""]
        for i, f in enumerate(d["mosaicos"], 1):
            L.append(f"- mosaico {i}: {hms(f['de_s'])}–{hms(f['ate_s'])} `{os.path.relpath(f['arquivo'], pasta)}`")
    so = d.get("segundo_olhar")
    if so:
        L += ["", f"## Segundo olhar e ouvido ({so.get('modelo', 'Gemini')})", "", so.get("texto") or
              f"(falhou: {so.get('erro')})"]
    L += ["", "## Como ler este dossiê", "",
          "1. Leia a fala junto com a leitura da voz: ironia, dúvida e ênfase aparecem quando o tom contradiz ou "
          "reforça o texto.",
          "2. Abra os mosaicos para a sequência e os quadros individuais para detalhe (texto, rosto, produto).",
          "3. Para olhar mais de perto um trecho, rode de novo com max_quadros maior ou perfil=fala.", ""]
    return "\n".join(L)


# ================================================================================================ conector
def imagem_b64(caminho, limite=LIMITE_IMAGEM):
    """JPEG que cabe na resposta do conector (piora a qualidade/largura aos poucos)."""
    with open(caminho, "rb") as f:
        dados = f.read()
    if len(dados) <= limite:
        return base64.b64encode(dados).decode()
    tmp = caminho + ".envio.jpg"
    try:
        for w, q in ((1280, 6), (1280, 10), (1024, 10), (800, 12), (640, 15)):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", caminho, "-vf", f"scale='min({w},iw)':-2", "-q:v",
                            str(q), tmp], capture_output=True, timeout=60)
            if os.path.exists(tmp) and os.path.getsize(tmp) <= limite:
                break
        with open(tmp, "rb") as f:
            return base64.b64encode(f.read()).decode()
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _pasta(id_):
    if not id_ or not re.fullmatch(r"[A-Za-z0-9_-]{4,60}", str(id_)):
        raise ValueError("id inválido")
    p = os.path.join(PASTA, id_)
    if not os.path.isdir(p):
        raise ValueError(f"análise {id_} não encontrada (veja acao=listar)")
    return p


def resumo_curto(d, limite=3500):
    partes = [f"{d.get('fonte', {}).get('title', '')} · {hms(d['midia']['duracao_s'])} · "
              f"{len(d.get('fala', []))} trechos de fala · {len(d.get('quadros', []))} quadros"]
    for t in d.get("fala", [])[:40]:
        partes.append(f"[{hms(t['ini'])}] {t.get('texto', '')} ⟶ {t['leitura']}")
    s = "\n".join(partes)
    return s[:limite] + ("…" if len(s) > limite else "")


def ver(args):
    pasta = _pasta(args.get("id"))
    d = ler_json(os.path.join(pasta, "dossie.json"))
    if not d:
        return {"erro": "ainda não está pronto", **(ler_json(os.path.join(pasta, "estado.json"), {}) or {})}
    parte = args.get("parte", "resumo")
    if parte == "resumo":
        with open(os.path.join(pasta, "dossie.md"), encoding="utf-8") as f:
            md = f.read()
        # o conector corta a saída em 200 mil caracteres: 40 mil de texto + a imagem (≤ 147 mil em base64) cabem
        teto = 40000 if d.get("mosaicos") else 150000
        out = {"id": d["id"], "dossie": md[:teto], "cortado": len(md) > teto}
        if out["cortado"]:
            out["resto"] = f"dossiê completo em {os.path.join(pasta, 'dossie.md')}; use parte=transcricao/quadros"
        if d.get("mosaicos"):  # visão geral junto: o primeiro mosaico
            out["_imagem"] = {"mime": "image/jpeg", "base64": imagem_b64(d["mosaicos"][0]["arquivo"])}
            out["imagem"] = "mosaico 1 de " + str(len(d["mosaicos"]))
        return out
    if parte == "transcricao":
        ini = int(args.get("indice", 1)) - 1
        return {"id": d["id"], "trechos": d.get("fala", [])[max(ini, 0):max(ini, 0) + 80],
                "total": len(d.get("fala", []))}
    if parte == "quadros":
        return {"id": d["id"], "quadros": [{k: v for k, v in q.items() if k != "arquivo"} for q in d["quadros"]],
                "mosaicos": len(d.get("mosaicos", []))}
    if parte in ("mosaico", "quadro"):
        lista = d.get("mosaicos" if parte == "mosaico" else "quadros", [])
        i = int(args.get("indice", 1))
        if not 1 <= i <= len(lista):
            return {"erro": f"{parte} {i} não existe (há {len(lista)})"}
        item = lista[i - 1]
        return {"id": d["id"], parte: i, "de": len(lista), **{k: v for k, v in item.items() if k != "arquivo"},
                "_imagem": {"mime": "image/jpeg", "base64": imagem_b64(item["arquivo"])}}
    return {"erro": "parte deve ser resumo, transcricao, quadros, mosaico ou quadro"}


def diagnostico():
    yt = _ytdlp()
    versao = None
    if yt:
        r = subprocess.run(yt + ["--version"], capture_output=True, text=True, timeout=30)
        versao = r.stdout.strip()
    try:
        import numpy  # noqa: F401
        tem_numpy = True
    except ImportError:
        tem_numpy = False
    try:
        import gemini
        tem_gemini = gemini.disponivel()
    except Exception:  # noqa: BLE001
        tem_gemini = False
    out = {"ffmpeg": bool(shutil.which("ffmpeg")), "numpy": tem_numpy, "yt_dlp": versao,
           "runtime_js_youtube": shutil.which("deno") or shutil.which("node"),
           "transcricao": tr.motores_disponiveis(), "ocr_tesseract": bool(shutil.which("tesseract")),
           "fonte_carimbo": video.fonte(), "gemini_segundo_olhar": tem_gemini,
           "gravar_tela_shizuku": os.path.exists(RISH), "cookies_do_dono": os.path.exists(os.path.join(BASE, "cookies.txt"))}
    falta = []
    if not out["yt_dlp"]:
        falta.append("yt-dlp: pip install -U \"yt-dlp[default]\"")
    if not out["runtime_js_youtube"]:
        falta.append("YouTube: pkg install nodejs-lts (Termux) — yt-dlp precisa de um runtime JS")
    if not out["transcricao"]:
        falta.append("transcrição: " + "; ".join(tr.COMO_INSTALAR.values()))
    if not out["ocr_tesseract"]:
        falta.append("OCR (opcional): pkg install tesseract + por.traineddata")
    out["falta"] = falta
    out["instalar_no_celular"] = "sh " + os.path.join(AQUI, "instalar_celular.sh")
    return out


def iniciar(args):
    id_ = time.strftime("%Y%m%d-%H%M%S") + "-" + os.urandom(2).hex()
    pasta = os.path.join(PASTA, id_)
    os.makedirs(pasta, exist_ok=True)
    gravar_json(os.path.join(pasta, "pedido.json"), args)
    gravar_json(os.path.join(pasta, "estado.json"), {"status": "rodando", "etapa": "na fila", "inicio": time.time()})
    if args.get("esperar"):
        trabalhar(pasta)
        return estado({"id": id_})
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--trabalhar", pasta], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=AQUI)
    return {"id": id_, "status": "rodando", "acompanhe": f"midia acao=estado id={id_}",
            "dica": "vídeo curto: ~30–90 s no celular; depois acao=ver id=… parte=resumo"}


def trabalhar(pasta):
    pedido = ler_json(os.path.join(pasta, "pedido.json"), {}) or {}
    try:
        if pedido.get("tipo") == "estudo":
            estudar_pasta(pasta, pedido)
        else:
            analisar(pasta, pedido)
    except Exception as e:  # noqa: BLE001
        _etapa(pasta, "falhou", status="falhou", erro=str(e)[:1200])


def estudar_pasta(pasta, a):
    """Estudo de página/site em segundo plano; o INDICE.md vira o dossiê (acao=ver parte=resumo)."""
    import estudar
    _etapa(pasta, "estudando a página", status="rodando")
    c = estudar.estudar(a["url"], pasta, int(a.get("paginas", 25)), int(a.get("profundidade", 2)),
                        not a.get("site_todo"), int(a.get("documentos", 20)), int(a.get("max_midia", 5)),
                        int(a.get("max_midia", 5)) > 0, a.get("navegador_estudo", True), int(a.get("capturas", 5)),
                        log=lambda m: _etapa(pasta, "estudando: " + m[:120]))
    with open(os.path.join(pasta, "INDICE.md"), encoding="utf-8") as f:
        md = f.read()
    with open(os.path.join(pasta, "dossie.md"), "w", encoding="utf-8") as f:
        f.write(md)
    gravar_json(os.path.join(pasta, "dossie.json"),
                {"id": os.path.basename(pasta), "estudo": True, "fonte": {"title": "estudo de " + a["url"]},
                 "midia": {"duracao_s": 0}, "fala": [], "quadros": [], "mosaicos": [],
                 "paginas": len(c["paginas"]), "documentos": len(c["documentos"]), "midias": len(c["midias"])})
    _etapa(pasta, "pronto", status="pronto", fim=time.time())


def estado(args):
    pasta = _pasta(args.get("id"))
    e = ler_json(os.path.join(pasta, "estado.json"), {}) or {}
    out = {"id": os.path.basename(pasta), **{k: e.get(k) for k in ("status", "etapa", "erro")}}
    out["segundos"] = round((e.get("fim") or time.time()) - e.get("inicio", time.time()), 1)
    if e.get("status") == "pronto":
        d = ler_json(os.path.join(pasta, "dossie.json"), {})
        out["resumo"] = resumo_curto(d)
        out["proximo"] = f"midia acao=ver id={out['id']} parte=resumo (dossiê completo + mosaico)"
    return out


def listar():
    out = []
    for p in sorted(glob.glob(os.path.join(PASTA, "*/")), reverse=True)[:30]:
        e = ler_json(os.path.join(p, "estado.json"), {}) or {}
        pedido = ler_json(os.path.join(p, "pedido.json"), {}) or {}
        d = ler_json(os.path.join(p, "dossie.json"), {}) or {}
        out.append({"id": os.path.basename(p.rstrip("/")), "status": e.get("status"),
                    "titulo": d.get("fonte", {}).get("title"),
                    "fonte": pedido.get("url") or pedido.get("arquivo") or pedido.get("origem")})
    return {"analises": out}


def main_conector():
    a = json.loads(sys.stdin.read() or "{}")
    acao = a.pop("acao", "assistir")
    try:
        if acao == "assistir":
            out = iniciar(a)
        elif acao == "estudar":
            if not a.get("url"):
                raise ValueError("estudar precisa de url=")
            out = iniciar(dict(a, tipo="estudo"))
        elif acao == "estado":
            out = estado(a)
        elif acao == "ver":
            out = ver(a)
        elif acao == "listar":
            out = listar()
        elif acao == "apagar":
            shutil.rmtree(_pasta(a.get("id")))
            out = {"apagado": a.get("id")}
        elif acao == "diagnostico":
            out = diagnostico()
        else:
            out = {"erro": "acao deve ser assistir, estudar, estado, ver, listar, apagar ou diagnostico"}
    except (ValueError, RuntimeError, OSError) as e:
        out = {"erro": str(e)[:1000]}
    emitir(out)


def main_cli(argv):
    import argparse
    if argv and argv[0] == "lote":  # python3 principal.py lote <links/busca/playlist…> --paralelo N
        import lote
        return lote.main(argv[1:])
    if argv and argv[0] == "estudar":  # python3 principal.py estudar <url> … (mesmas opções do estudar.py)
        import estudar
        estudar.main(argv[1:])
        return 0
    p = argparse.ArgumentParser(description="Assistir/ouvir um vídeo ou áudio e gerar um dossiê para o Claude ler. "
                                            "Para estudar uma página/site: principal.py estudar <url>.")
    p.add_argument("fonte", nargs="?", help="link ou arquivo; 'tela' grava a tela do celular")
    p.add_argument("--saida", help="pasta do dossiê (padrão ~/.controle-ir/midia/<id>)")
    p.add_argument("--modelo", help="modelo do Whisper (tiny, base, small, medium, large-v3-turbo)")
    p.add_argument("--motor", default="auto", help="faster_whisper | whisper_cpp | groq | openai")
    p.add_argument("--idioma", help="pt, en… (padrão: detecta)")
    p.add_argument("--perfil", default="rede", choices=["rede", "fala"], help="rede: cortes rápidos; fala: aula/reunião")
    p.add_argument("--max-quadros", type=int, default=60)
    p.add_argument("--segundo-olhar", action="store_true", help="manda o vídeo ao Gemini (sai do aparelho)")
    p.add_argument("--sem-ocr", action="store_true")
    p.add_argument("--sem-nuvem", action="store_true", help="nunca usar transcrição na nuvem")
    p.add_argument("--sem-legendas", action="store_true", help="ignora a legenda do vídeo e transcreve")
    p.add_argument("--somente-audio", action="store_true")
    p.add_argument("--sem-transcricao", action="store_true", help="só legenda do vídeo; sem Whisper (mais rápido)")
    p.add_argument("--cookies", action="store_true", help="usa ~/.controle-ir/cookies.txt (conta do próprio dono)")
    p.add_argument("--manter", action="store_true", help="guarda o vídeo/áudio baixado")
    p.add_argument("--navegador", action="store_true",
                   help="PC Windows: abre o link no navegador e assiste gravando tela + som do sistema")
    p.add_argument("--segundos", type=int, help="duração da gravação (tela/navegador)")
    p.add_argument("--diagnostico", action="store_true")
    o = p.parse_args(argv)
    if o.diagnostico or not o.fonte:
        print(json.dumps(diagnostico(), ensure_ascii=False, indent=1))
        return 0
    args = {"perfil": o.perfil, "max_quadros": o.max_quadros, "segundo_olhar": o.segundo_olhar, "ocr": not o.sem_ocr,
            "nuvem": not o.sem_nuvem, "legendas": not o.sem_legendas, "somente_audio": o.somente_audio,
            "cookies": o.cookies, "manter": o.manter, "motor": o.motor, "modelo": o.modelo, "idioma": o.idioma,
            "navegador": o.navegador, "segundos": o.segundos, "transcrever": not o.sem_transcricao}
    if o.fonte == "tela":
        args["origem"] = "tela"
    elif re.match(r"(https?://|ytsearch\d*:|ytsearchdate\d*:)", o.fonte):
        args["url"] = o.fonte  # link ou busca do yt-dlp ("ytsearch3:tema" = 3 primeiros vídeos)
    else:
        args["arquivo"] = o.fonte
    pasta = os.path.abspath(o.saida) if o.saida else os.path.join(PASTA, time.strftime("%Y%m%d-%H%M%S"))
    gravar_json(os.path.join(pasta, "pedido.json"), args)
    print(f"analisando… (dossiê em {pasta})", file=sys.stderr)
    try:
        d = analisar(pasta, args)
    except (RuntimeError, OSError, subprocess.CalledProcessError) as e:
        print(f"falhou: {e}", file=sys.stderr)
        return 1
    print(os.path.join(pasta, "dossie.md"))
    print(f"{len(d.get('fala', []))} trechos de fala · {len(d.get('quadros', []))} quadros · "
          f"{len(d.get('mosaicos', []))} mosaicos · {d['segundos_de_analise']} s", file=sys.stderr)
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--trabalhar":
        trabalhar(sys.argv[2])
    elif len(sys.argv) > 1:
        sys.exit(main_cli(sys.argv[1:]))
    else:
        main_conector()
