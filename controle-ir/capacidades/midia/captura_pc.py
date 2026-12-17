"""Assistir no PC Windows quando o vídeo não baixa: abre o link num navegador com perfil próprio, grava a tela
(ffmpeg ddagrab na GPU; reserva gdigrab) e o SOM DO SISTEMA (WASAPI loopback pelo PyAudioWPatch, sem driver
virtual) ao mesmo tempo e junta os dois num mp4 que a análise normal lê.

Regras: só o PC do dono, com a tela desbloqueada e numa sessão de usuário (não roda na sessão 0 de serviço).
O perfil do navegador é dedicado (~/.controle-ir/navegador): o dono entra nas contas DELE uma vez, à mão, se
quiser; nunca usamos o perfil principal nem cookies de terceiros.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import threading
import time
import wave

BASE = os.environ.get("CONTROLE_IR_DIR") or os.path.expanduser("~/.controle-ir")
PERFIL = os.path.join(BASE, "navegador")


def sessao_de_usuario():
    """(ok, motivo). Na sessão 0 (serviço) a captura sai preta e o áudio não é o do usuário."""
    if os.name != "nt":
        return False, "captura de tela com som só no PC Windows"
    import ctypes
    sid = ctypes.c_ulong()
    if ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(), ctypes.byref(sid)) and sid.value == 0:
        return False, "o agente roda na sessão 0 (serviço): rode como tarefa do usuário logado (schtasks /IT)"
    return True, "ok"


def navegador():
    candidatos = [os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
                  os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
                  os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
                  os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
                  os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe")]
    return next((c for c in candidatos if os.path.exists(c)), None)


def url_para_assistir(url, embutivel=None):
    """YouTube: o player embutido ocupa a janela inteira (a página normal deixa o vídeo num canto, com barra
    lateral e anúncios em volta). Só quando o vídeo aceita ser embutido (o oEmbed responde); senão, a página."""
    import re
    import urllib.parse
    m = re.search(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|live/)|youtu\.be/)([\w-]{11})", url or "")
    if not m:
        return url
    if embutivel is None:
        import urllib.request
        try:
            req = urllib.request.Request("https://www.youtube.com/oembed?format=json&url=" +
                                         urllib.parse.quote(f"https://www.youtube.com/watch?v={m.group(1)}", safe=""),
                                         headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                embutivel = r.status == 200
        except Exception:  # noqa: BLE001  (401 = o dono do vídeo não deixa embutir)
            embutivel = False
    if not embutivel:
        return url
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    inicio = re.match(r"(?:(\d+)h)?(?:(\d+)m)?(\d+)s?$", (q.get("t") or q.get("start") or [""])[0])
    seg = sum(int(v or 0) * k for v, k in zip(inicio.groups(), (3600, 60, 1))) if inicio else 0
    return (f"https://www.youtube.com/embed/{m.group(1)}?autoplay=1&rel=0&modestbranding=1"
            + (f"&start={seg}" if seg else ""))


def abrir(url):
    url = url_para_assistir(url)
    nav = navegador()
    if not nav:
        raise RuntimeError("Chrome/Edge não encontrado")
    os.makedirs(PERFIL, exist_ok=True)
    return subprocess.Popen([nav, f"--user-data-dir={PERFIL}", f"--app={url}", "--start-maximized",
                             "--autoplay-policy=no-user-gesture-required", "--no-first-run",
                             "--no-default-browser-check"])


class SomDoSistema(threading.Thread):
    """Grava o que sai nos alto-falantes (WASAPI loopback) num WAV."""

    def __init__(self, destino, segundos):
        super().__init__(daemon=True)
        self.destino, self.segundos, self.erro, self.inicio = destino, segundos, None, None

    def run(self):
        try:
            import pyaudiowpatch as pyaudio
        except ImportError:
            self.erro = "PyAudioWPatch ausente: pip install PyAudioWPatch"
            return
        p = pyaudio.PyAudio()
        try:
            disp = p.get_default_wasapi_loopback()
            canais, taxa = int(disp["maxInputChannels"]), int(disp["defaultSampleRate"])
            fluxo = p.open(format=pyaudio.paInt16, channels=canais, rate=taxa, input=True, frames_per_buffer=1024,
                           input_device_index=disp["index"])
            with wave.open(self.destino, "wb") as w:
                w.setnchannels(canais)
                w.setsampwidth(2)
                w.setframerate(taxa)
                self.inicio = time.perf_counter()
                fim = self.inicio + self.segundos
                while time.perf_counter() < fim:
                    w.writeframes(fluxo.read(1024, exception_on_overflow=False))
            fluxo.stop_stream()
            fluxo.close()
        except Exception as e:  # noqa: BLE001
            self.erro = str(e)[:300]
        finally:
            p.terminate()


def gravar(destino_mp4, segundos, url=None, fps=4, espera_abrir=6):
    """Abre `url` (opcional), grava tela + som do sistema por `segundos` e junta em `destino_mp4`."""
    ok, motivo = sessao_de_usuario()
    if not ok:
        raise RuntimeError(motivo)
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg ausente (winget install Gyan.FFmpeg)")
    segundos = max(3, min(int(segundos), 4 * 3600))
    pasta = os.path.dirname(os.path.abspath(destino_mp4))
    tela, som = os.path.join(pasta, "tela.mp4"), os.path.join(pasta, "som.wav")
    proc_nav = abrir(url) if url else None
    if proc_nav:
        time.sleep(espera_abrir)
    gravador = SomDoSistema(som, segundos)
    variantes = [
        ["-init_hw_device", "d3d11va", "-filter_complex", f"ddagrab=output_idx=0:framerate={fps},hwdownload,"
         "format=bgra,scale='min(1920,iw)':-2,format=yuv420p", "-c:v", "libx264", "-preset", "ultrafast",
         "-crf", "28"],
        ["-f", "gdigrab", "-framerate", str(fps), "-i", "desktop", "-vf", "scale='min(1920,iw)':-2,format=yuv420p",
         "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28"],
    ]
    erro, t_video = None, time.perf_counter()
    gravador.start()
    for v in variantes:  # ddagrab (GPU); se o PC não tiver, gdigrab
        t_video = time.perf_counter()
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", *v, "-t", str(segundos), tela], capture_output=True,
                           text=True, timeout=segundos + 120)
        if r.returncode == 0 and os.path.exists(tela) and os.path.getsize(tela) > 1000:
            erro = None
            break
        erro = (r.stderr or "")[-300:]
    gravador.join(timeout=30)
    if proc_nav:
        proc_nav.terminate()
    if erro:
        raise RuntimeError("a gravação da tela falhou (tela bloqueada? sessão sem desktop?): " + erro)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", tela]
    if os.path.exists(som) and os.path.getsize(som) > 1000:
        atraso = (gravador.inicio or t_video) - t_video  # alinha o som com o vídeo
        cmd += ["-itsoffset", f"{atraso:.3f}", "-i", som, "-map", "0:v", "-map", "1:a", "-c:a", "aac"]
    cmd += ["-c:v", "copy", "-shortest", destino_mp4]
    subprocess.run(cmd, capture_output=True, timeout=600, check=True)
    for f in (tela, som):
        if os.path.exists(f):
            os.remove(f)
    return {"segundos": segundos, "som_do_sistema": gravador.erro is None, "erro_som": gravador.erro}
