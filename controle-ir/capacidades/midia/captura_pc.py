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
PERFIL = os.path.normpath(os.path.join(BASE, "navegador"))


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


def e_youtube(url):
    import re
    return bool(re.search(r"(?:youtube\.com/(?:watch|shorts/|live/)|youtu\.be/)", url or ""))


def _norm_caminho(c):
    return (c or "").replace("/", "\\").replace('"', "").lower()


def do_perfil(processos, perfil=None):
    """PIDs de navegador que usam o NOSSO perfil dedicado (nunca o navegador do dono)."""
    alvo = "--user-data-dir=" + _norm_caminho(perfil or PERFIL)
    return [p["pid"] for p in processos if alvo in _norm_caminho(p.get("cmd"))]


def fechar_navegadores_do_perfil():
    """Fecha o que sobrou do perfil dedicado. Chrome fechado só pelo processo inicial deixa os outros vivos
    (21 processos no PC em 17/12, tocando no fundo e travando o perfil para o Playwright)."""
    if os.name != "nt":
        return 0
    import json
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"Name='chrome.exe' or Name='msedge.exe'\" | "
                        "Select-Object @{n='pid';e={$_.ProcessId}},@{n='cmd';e={$_.CommandLine}} | ConvertTo-Json -Compress"],
                       capture_output=True, text=True, timeout=60)
    try:
        lista = json.loads(r.stdout or "[]")
    except ValueError:
        return 0
    pids = do_perfil(lista if isinstance(lista, list) else [lista])
    for pid in pids:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
    return len(pids)


class Janela:
    """Navegador aberto para assistir. Pelo Playwright (perfil dedicado, janela de verdade na tela) dá para pôr
    o vídeo em tela cheia com a tecla do próprio player, mandada DENTRO da página (não mexe no teclado do dono).
    O player embutido do YouTube aberto direto dá "Erro 153" (falta a página de origem), por isso a página
    normal + tela cheia. Sem Playwright, abre o Chrome/Edge em modo app."""

    def __init__(self, url):
        self.pw = self.ctx = self.proc = None
        self.tela_cheia = False
        fechar_navegadores_do_perfil()  # perfil travado por sobra de outra vez
        try:
            from playwright.sync_api import sync_playwright
            self.pw = sync_playwright().start()
            nav = navegador()
            os.makedirs(PERFIL, exist_ok=True)
            opcoes = dict(headless=False, no_viewport=True, ignore_default_args=["--mute-audio", "--enable-automation"],
                          args=["--start-maximized", "--autoplay-policy=no-user-gesture-required", "--no-first-run",
                                "--hide-crash-restore-bubble", "--disable-session-crashed-bubble",
                                "--no-default-browser-check"])
            try:
                self.ctx = self.pw.chromium.launch_persistent_context(PERFIL, executable_path=nav, **opcoes)
            except Exception:  # noqa: BLE001 — Chrome do sistema recusou: Chromium do próprio Playwright
                self.ctx = self.pw.chromium.launch_persistent_context(PERFIL + "-chromium", **opcoes)
            pagina = self.ctx.pages[0] if self.ctx.pages else self.ctx.new_page()
            pagina.goto(url, wait_until="domcontentloaded", timeout=45000)
            pagina.bring_to_front()
            self.pagina = pagina
        except Exception:  # noqa: BLE001 — sem Playwright (ou falhou): Chrome/Edge em modo app
            self.fechar()
            self.proc = abrir(url)

    def preparar(self, url, espera=6):
        """Espera o vídeo começar e põe em tela cheia (YouTube: tecla f; outros: o próprio <video>)."""
        if not self.ctx:
            time.sleep(espera)
            return
        p = self.pagina
        try:
            p.wait_for_selector("video", timeout=espera * 1000)
            p.wait_for_function("() => { const v = document.querySelector('video'); "
                                "return v && v.readyState >= 2 && !v.paused; }", timeout=15000)
        except Exception:  # noqa: BLE001
            pass
        try:
            if e_youtube(url):
                self._passar_anuncio(p)
                p.locator("#movie_player").first.hover(timeout=3000)
                botao = p.locator(".ytp-fullscreen-button").first
                if botao.is_visible():
                    botao.click(timeout=3000)
                else:
                    p.keyboard.press("f")
            else:
                p.locator("video").first.evaluate("v => v.requestFullscreen && v.requestFullscreen()")
            p.wait_for_timeout(1200)
            self.tela_cheia = bool(p.evaluate("() => !!document.fullscreenElement"))
        except Exception:  # noqa: BLE001
            self.tela_cheia = False

    @staticmethod
    def _passar_anuncio(p, limite=75):
        """YouTube sem Premium: espera o anúncio acabar, clicando em "Pular" quando o botão aparece (o mesmo
        clique que a pessoa daria), para a gravação começar no vídeo e não na propaganda."""
        fim = time.time() + limite
        while time.time() < fim:
            try:
                if not p.evaluate("() => !!document.querySelector('#movie_player.ad-showing')"):
                    return True
                for seletor in (".ytp-skip-ad-button", ".ytp-ad-skip-button-modern", ".ytp-ad-skip-button"):
                    b = p.locator(seletor).first
                    if b.count() and b.is_visible():
                        b.click(timeout=2000)
                        break
            except Exception:  # noqa: BLE001
                return False
            p.wait_for_timeout(1000)
        return False

    def fechar(self):
        for f in (lambda: self.ctx and self.ctx.close(), lambda: self.pw and self.pw.stop(),
                  lambda: self.proc and self.proc.terminate()):
            try:
                f()
            except Exception:  # noqa: BLE001
                pass
        self.ctx = self.pw = self.proc = None
        fechar_navegadores_do_perfil()


def abrir(url):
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


def juntar(tela, som, destino_mp4, segundos, atraso=0.0):
    """Junta vídeo da tela e som do sistema. Tela parada não gera quadros novos e o vídeo saía mais curto que o
    som (25 s → 15 s, com o -shortest cortando o som junto; 17/12): o último quadro é repetido até o fim e o
    corte é pelo tempo pedido."""
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", tela]
    if som and os.path.exists(som) and os.path.getsize(som) > 1000:
        cmd += ["-itsoffset", f"{atraso:.3f}", "-i", som, "-map", "0:v", "-map", "1:a", "-c:a", "aac"]
    cmd += ["-vf", f"tpad=stop_mode=clone:stop_duration={segundos}", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "28", "-t", str(segundos), destino_mp4]
    subprocess.run(cmd, capture_output=True, timeout=600, check=True)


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
    janela = Janela(url) if url else None
    if janela:
        janela.preparar(url, espera_abrir)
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
    tela_cheia = bool(janela and janela.tela_cheia)
    if janela:
        janela.fechar()
    if erro:
        raise RuntimeError("a gravação da tela falhou (tela bloqueada? sessão sem desktop?): " + erro)
    atraso = (gravador.inicio or t_video) - t_video  # alinha o som com o vídeo
    juntar(tela, som, destino_mp4, segundos, atraso)
    for f in (tela, som):
        if os.path.exists(f):
            os.remove(f)
    return {"segundos": segundos, "som_do_sistema": gravador.erro is None, "erro_som": gravador.erro,
            "tela_cheia": tela_cheia}
