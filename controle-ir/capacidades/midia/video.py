"""Olhar o vídeo com ffmpeg + numpy: cortes de cena, quadros-chave sem repetição, mosaicos com carimbo de tempo e
OCR opcional (tesseract). O Claude lê imagens, não vídeo: aqui o vídeo vira poucas imagens bem escolhidas.

Padrões (pesquisa de 16/12/2026): `scdet` a 4 fps em 320 px; limiar 11 (rede social) ou 6 (fala/tela); quadros a
≥ 0,5 s um do outro; quadro forçado a cada 4 s (8 s em fala) sem corte; dHash ≤ 6/64 = repetido; teto de 60
quadros; quadros individuais a 1280 px; mosaico 3x3 por volta de 1536 px.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess

FONTES = ["/system/fonts/Roboto-Regular.ttf", "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
          "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf"]


def sondar(caminho):
    """Duração, resolução, fps e se há áudio/vídeo (ffprobe)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height,avg_frame_rate", "-of", "json", str(caminho)],
                       capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout or "{}")
    info = {"duracao_s": round(float(d.get("format", {}).get("duration") or 0), 2), "tem_video": False,
            "tem_audio": False}
    for s in d.get("streams", []):
        if s.get("codec_type") == "video" and not info["tem_video"]:
            info.update(tem_video=True, largura=s.get("width"), altura=s.get("height"))
            try:
                n, q = s.get("avg_frame_rate", "0/1").split("/")
                info["fps"] = round(float(n) / float(q), 2) if float(q) else None
            except ValueError:
                pass
        elif s.get("codec_type") == "audio":
            info["tem_audio"] = True
    return info


def fonte():
    for f in [os.environ.get("MIDIA_FONTE")] + FONTES:
        if f and os.path.exists(f):
            return f
    if shutil.which("fc-match"):
        r = subprocess.run(["fc-match", "-f", "%{file}", "sans"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and os.path.exists(r.stdout.strip()):
            return r.stdout.strip()
    return None


def _decodificadores():
    """Opções de decodificação, da mais barata para a CPU à mais simples. Com NVIDIA, o NVDEC decodifica na placa
    (a CPU fica livre para as outras análises do lote); sem GPU, -skip_frame nonref pula os quadros B, que ninguém
    usa a 4 quadros/s (~3x menos trabalho)."""
    opcoes = []
    if shutil.which("nvidia-smi"):
        opcoes.append(["-hwaccel", "cuda"])
    opcoes += [["-skip_frame", "nonref"], []]
    return opcoes


LONGO_S = 180


def pontuar_cortes(caminho, fps=4, duracao=None):
    """[(tempo_s, score 0–100)] de mudança de cena, analisando em baixa resolução. Decodificar o vídeo inteiro
    era o maior custo do lote no PC (4 vídeos ao mesmo tempo saturavam a CPU, 17/12).
    Vídeo longo (> 3 min): só os quadros-chave (o codificador põe um em cada corte e a cada ~4 s). Medido num
    vídeo de 32 min no PC: 4,2 s contra 31,5 s, com 45 cortes fortes, mais que os 60 quadros finais aproveitam.
    Vídeo curto (reels, anúncio): todos os quadros a 4/s, onde cada corte conta."""
    tentativas = []
    if duracao and duracao > LONGO_S:
        tentativas.append((["-skip_frame", "nokey"], "scale=320:-2"))
    tentativas += [(dec, f"fps={fps},scale=320:-2") for dec in _decodificadores()]
    for dec, filtro in tentativas:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "info", *dec, "-i", str(caminho), "-an",
                            "-vf", f"{filtro},scdet=threshold=0,metadata=print", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=1800, errors="replace")
        out = _ler_scdet(r.stderr)
        if r.returncode == 0 and len(out) >= 2:
            return out
    return []


def _ler_scdet(texto):
    out, t = [], None
    for linha in (texto or "").splitlines():
        m = re.search(r"lavfi\.scd\.(score|time)=([\d.]+)", linha)
        if not m:
            continue
        if m.group(1) == "score":
            score = float(m.group(2))
            if t is not None:
                out.append((t, score))
                t = None
            else:
                out.append((None, score))
        else:
            tt = float(m.group(2))
            if out and out[-1][0] is None:
                out[-1] = (tt, out[-1][1])
            else:
                t = tt
    return sorted(x for x in out if x[0] is not None)


def _esc_movie(p):
    return str(p).replace("\\", "/").replace(":", "\\\\:").replace("'", "\\\\'").replace(",", "\\\\,")


def escolher_tempos(duracao, cortes, perfil="rede", maximo=60):
    """Tempos dos quadros-chave: início, cortes acima do limiar (≥ 0,5 s entre si), um quadro forçado quando
    passa o intervalo sem corte e o fim. Corta para `maximo` mantendo os cortes mais fortes."""
    limiar, intervalo = (10.0, 4.0) if perfil == "rede" else (6.0, 8.0)
    if duracao > 600:
        intervalo = max(intervalo, duracao / 60)
    marcados = [(0.0, "inicio", 100.0)]
    for t, s in cortes:
        if s >= limiar and t - marcados[-1][0] >= 0.5:
            marcados.append((t + 0.15, "corte", s))  # um instante depois do corte: imagem já estabilizada
    completos = []
    for i, m in enumerate(marcados):
        completos.append(m)
        prox = marcados[i + 1][0] if i + 1 < len(marcados) else duracao
        t = m[0] + intervalo
        while t < prox - intervalo / 2:
            completos.append((t, "intervalo", 0.0))
            t += intervalo
    if duracao - completos[-1][0] > 1.0:
        completos.append((max(duracao - 0.3, 0), "fim", 50.0))
    if len(completos) > maximo:
        fortes = sorted(completos, key=lambda m: -m[2])[:maximo]
        completos = sorted(fortes)
    return [(round(t, 2), motivo) for t, motivo, _ in completos]


def filtro_carimbo(arquivo_fonte, t):
    """drawtext com o tempo. No Windows a fonte é C:/Windows/...: o ':' separa opções do filtro e precisa de
    escape (C\\:/Windows/...), senão o drawtext falha e o quadro sai sem carimbo (achado no PC em 16/12)."""
    f = arquivo_fonte.replace("\\", "/").replace(":", "\\:")
    return (f"drawtext=fontfile='{f}':text='{_hms(t)}':x=10:y=10:fontsize=h/22:fontcolor=white:box=1:"
            f"boxcolor=black@0.6:boxborderw=6")


# OCR: amplia até 2x, mas o lado maior não passa de 2560 px (L3: 1080x1920 do TikTok virava 2160x3840, 4 s por quadro)
ESCALA_OCR = "scale='iw*max(1,min(2,2560/max(iw,ih)))':-2"


def _fps(caminho):
    """(quadros por segundo, duração da IMAGEM) do primeiro vídeo; a imagem pode acabar antes do áudio."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate,duration,nb_frames", "-of", "json", str(caminho)],
                       capture_output=True, text=True, timeout=60)
    try:
        s = (json.loads(r.stdout).get("streams") or [{}])[0]
        a, _, b = str(s.get("r_frame_rate", "")).partition("/")
        f = float(a) / float(b or 1)
        if not 1 <= f <= 240:
            return None, None
        dur = float(s["duration"]) if s.get("duration") not in (None, "N/A") else None
        if s.get("nb_frames") not in (None, "N/A"):
            dur = min(dur or 1e9, int(s["nb_frames"]) / f)
        return f, dur
    except (ValueError, KeyError, TypeError):
        return None, None


def extrair_quadros_juntos(caminho, tempos, pasta, largura=1280, carimbo=True, para_ocr=False):
    """Vídeo curto: todos os quadros numa passada só, decodificando o vídeo inteiro uma vez (L3: no PC, com o lote
    cheio, cada ffmpeg por quadro levava 2,3 s num HEVC 1080x1920). Cada tempo vai para o quadro mais próximo,
    sem passar do último quadro da imagem (no TikTok o áudio às vezes dura mais que o vídeo)."""
    fps, dur = _fps(caminho)
    if not fps or not tempos:
        return None
    ultimo = max(0.0, (dur - 1.0 / fps) if dur else 1e9)
    tempos = [(min(t, ultimo), m) for t, m in tempos]
    grade = sorted({round(round(t * fps) / fps, 3) for t, _ in tempos})
    return extrair_quadros_chave(caminho, tempos, grade, pasta, largura, carimbo, para_ocr, tol=0.45 / fps,
                                 so_chave=False)


def extrair_quadros_chave(caminho, tempos, chaves, pasta, largura=1280, carimbo=True, para_ocr=False, tol=0.02,
                          so_chave=True):
    """Vídeo longo: todos os quadros numa passada só, decodificando apenas os quadros-chave (o mesmo atalho dos
    cortes). Cada tempo pedido vai para o quadro-chave mais próximo. No PC, 60 processos ffmpeg (um por quadro)
    levavam 50–80 s com o lote cheio; aqui é um processo. Devolve [{"t", "motivo", "arquivo"}] ou None (e quem
    chamou faz quadro a quadro)."""
    if not tempos or not chaves:
        return None
    alvo = {}
    for t, motivo in tempos:
        k = min(chaves, key=lambda c: abs(c - t))
        alvo.setdefault(round(k, 3), motivo)
    ks = sorted(alvo)
    expr = "+".join(f"lt(abs(t-{k:.3f})\\,{tol:.4f})" for k in ks)
    base = f"scale='min({largura},iw)':-2"
    f = fonte() if carimbo else None
    rotulo = ""
    if f:
        ff = f.replace("\\", "/").replace(":", "\\:")
        rotulo = (f",drawtext=fontfile='{ff}':text='%{{pts\\:hms}}':x=10:y=10:fontsize=h/22:fontcolor=white:"
                  "box=1:boxcolor=black@0.6:boxborderw=6")
    grafo = f"[0:v]select='{expr}',{base}"
    if para_ocr:
        grafo += f",split=2[a][b];[a]null{rotulo}[q];[b]{ESCALA_OCR},format=gray[o]"
    else:
        grafo += f"{rotulo}[q]"
    prefixo = os.path.join(pasta, "k")
    cmd = ["ffmpeg", "-v", "error", "-y", *(["-skip_frame", "nokey"] if so_chave else []), "-i", str(caminho),
           "-filter_complex", grafo,
           "-map", "[q]", "-fps_mode", "passthrough", "-q:v", "4", prefixo + "%03d.jpg"]
    if para_ocr:
        cmd += ["-map", "[o]", "-fps_mode", "passthrough", prefixo + "%03d.ocr.png"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800, errors="replace")
    feitos = sorted(x for x in os.listdir(pasta) if x.startswith("k") and x.endswith(".jpg"))
    if r.returncode != 0 or len(feitos) != len(ks):
        for x in os.listdir(pasta):
            if x.startswith("k"):
                os.remove(os.path.join(pasta, x))
        return None
    out = []
    for k, nome in zip(ks, feitos):
        destino = os.path.join(pasta, f"q{int(k * 10):06d}.jpg")
        os.replace(os.path.join(pasta, nome), destino)
        if para_ocr and os.path.exists(os.path.join(pasta, nome[:-4] + ".ocr.png")):
            os.replace(os.path.join(pasta, nome[:-4] + ".ocr.png"), destino + ".ocr.png")
        out.append({"t": k, "motivo": alvo[k], "arquivo": destino})
    return out


def extrair_quadro(caminho, t, destino, largura=1280, carimbo=True, para_ocr=False):
    """Um quadro em `destino` (com carimbo de tempo). Com para_ocr, o MESMO ffmpeg grava também a versão ampliada
    em cinza para o tesseract (`destino.ocr.png`): um processo a menos por quadro, que no Windows pesa."""
    base = f"scale='min({largura},iw)':-2"
    f = fonte() if carimbo else None
    for vf in ([base + "," + filtro_carimbo(f, t)] if f else []) + [base]:  # drawtext indisponível: sem carimbo
        if para_ocr:
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(caminho), "-filter_complex",
                   f"[0:v]{base},split=2[a][b];[a]{vf[len(base) + 1:] or 'null'}[q];[b]{ESCALA_OCR},format=gray[o]",
                   "-map", "[q]", "-frames:v", "1", "-q:v", "4", destino,
                   "-map", "[o]", "-frames:v", "1", destino + ".ocr.png"]
        else:
            cmd = ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(caminho), "-frames:v", "1", "-vf", vf,
                   "-q:v", "4", destino]
        r = subprocess.run(cmd, capture_output=True, timeout=120)
        if r.returncode == 0 and os.path.exists(destino):
            return True
    return False


def _hms(t):
    t = max(0.0, float(t))
    m, s = divmod(t, 60)
    return f"{int(m):02d}\\:{s:04.1f}"


def dhash(caminho_img):
    """dHash 64 bits pelo ffmpeg (cinza 9x8) + numpy."""
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", caminho_img, "-vf", "scale=9:8,format=gray", "-f", "rawvideo",
                        "-"], capture_output=True, timeout=30)
    px = np.frombuffer(r.stdout, dtype=np.uint8)
    if px.size != 72:
        return None
    px = px.reshape(8, 9).astype(int)
    return (px[:, 1:] > px[:, :-1]).flatten()


def sem_repetidos(quadros, distancia=6):
    """Remove quadros quase iguais ao último mantido (menos os de início/fim). Apaga os arquivos descartados."""
    mantidos, ultimo = [], None
    for q in quadros:
        h = dhash(q["arquivo"])
        if h is not None and ultimo is not None and q["motivo"] not in ("inicio", "fim") \
                and int((h != ultimo).sum()) <= distancia:
            os.remove(q["arquivo"])
            continue
        mantidos.append(q)
        ultimo = h if h is not None else ultimo
    return mantidos


def mosaicos(quadros, pasta, por_folha=9, largura_celula=512):
    """Folhas 3x3 com os quadros escolhidos (os quadros já trazem o carimbo de tempo)."""
    folhas = []
    for i in range(0, len(quadros), por_folha):
        grupo = quadros[i:i + por_folha]
        entradas, filtros = [], []
        for j, q in enumerate(grupo):
            entradas += ["-i", q["arquivo"]]
            filtros.append(f"[{j}]scale={largura_celula}:{largura_celula * 9 // 16}:force_original_aspect_ratio="
                           f"decrease,pad={largura_celula}:{largura_celula * 9 // 16}:(ow-iw)/2:(oh-ih)/2:color=black[c{j}]")
        lado = int(por_folha ** 0.5)
        celulas = -(-len(grupo) // lado) * lado  # só as linhas usadas: sem faixa preta no fim da última folha
        while len(filtros) < celulas:  # completa a última linha com células pretas
            j = len(filtros)
            filtros.append(f"color=c=black:s={largura_celula}x{largura_celula * 9 // 16}:d=1[c{j}]")
        cel = "".join(f"[c{j}]" for j in range(celulas))
        pos = "|".join(f"{(j % lado) * largura_celula}_{(j // lado) * (largura_celula * 9 // 16)}"
                       for j in range(celulas))
        destino = os.path.join(pasta, f"mosaico-{i // por_folha + 1:02d}.jpg")
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", *entradas, "-filter_complex",
                            ";".join(filtros) + f";{cel}xstack=inputs={celulas}:layout={pos}[s]", "-map", "[s]",
                            "-frames:v", "1", "-q:v", "4", destino], capture_output=True, timeout=120)
        if r.returncode == 0:
            folhas.append({"arquivo": destino, "de_s": grupo[0]["t"], "ate_s": grupo[-1]["t"],
                           "quadros": [q["t"] for q in grupo]})
    return folhas


_IDIOMAS = None


def _idiomas_tesseract():
    global _IDIOMAS
    if _IDIOMAS is None:
        r0 = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True, timeout=20)
        _IDIOMAS = set(r0.stdout.split())
    return _IDIOMAS


def ocr(caminho_img, idioma="por+eng"):
    """Texto na tela pelo tesseract (índice barato; o modelo de visão lê melhor legenda estilizada)."""
    if not shutil.which("tesseract"):
        return None
    ampliado = caminho_img + ".ocr.png"
    if not os.path.exists(ampliado):  # o extrair_quadro(para_ocr=True) já costuma ter gerado
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", caminho_img, "-vf", ESCALA_OCR + ",format=gray",
                        ampliado], capture_output=True, timeout=60)
    langs = "+".join(lg for lg in idioma.split("+") if lg in _idiomas_tesseract()) or "eng"
    # 1 thread por tesseract: os quadros rodam em paralelo e o OpenMP de cada um brigava pela CPU (2 s → 12 s)
    r = subprocess.run(["tesseract", ampliado, "-", "-l", langs, "--psm", "11"], capture_output=True, text=True,
                       timeout=60, env=dict(os.environ, OMP_THREAD_LIMIT="1"))
    if os.path.exists(ampliado):
        os.remove(ampliado)
    linhas = [re.sub(r"\s+", " ", l).strip() for l in r.stdout.splitlines()]
    # descarta lixo: linhas curtas sem letra/dígito suficiente
    def parece_texto(l):  # foto sem texto gera pedaços soltos: exige palavras de verdade (≥ 3 letras)
        tokens = l.split()
        palavras = [t for t in tokens if sum(c.isalpha() for c in t) >= 3 or (t.isdigit() and len(t) >= 2)]
        return len(l) >= 3 and palavras and len(palavras) >= 0.6 * len(tokens) and \
            sum(c.isalnum() for c in l) >= 0.7 * len(l.replace(" ", ""))
    boas = [l for l in linhas if parece_texto(l)]
    return " | ".join(boas)[:400] or None
