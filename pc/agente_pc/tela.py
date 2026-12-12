"""Tela, mouse e teclado do Windows, sem instalar nada: captura pelo GDI (ctypes), entrada pelo PowerShell (.NET).

O agente roda na sessão do usuário (tarefa agendada no logon), por isso enxerga e controla a área de trabalho.
As coordenadas do pc_entrada são, por padrão, as da última imagem do pc_tela: o agente converte para a tela real.
"""
from __future__ import annotations

import base64
import json
import os
import struct
import subprocess
import tempfile
import time

WINDOWS = os.name == "nt"

# A foto da tela é tirada pelo próprio agente (Python + GDI do Windows), e não por um script de PowerShell. O Defender
# analisa (AMSI) o texto de todo script de PowerShell, e um script com CopyFromScreen bate com a assinatura
# "HackTool:PowerShell/EmpireGetScreenshot" (falso positivo, regressão A7): o pc_tela era bloqueado desde que o
# Defender substituiu o Avast. O PowerShell continua só convertendo o BMP já capturado em JPEG e escrevendo os rótulos.
_CODIFICAR = r"""
Add-Type -AssemblyName System.Drawing
$img = New-Object System.Drawing.Bitmap $D.arquivo
if ($D.rotulos) {
  $g = [System.Drawing.Graphics]::FromImage($img)
  $fonte = New-Object System.Drawing.Font 'Segoe UI', 14, ([System.Drawing.FontStyle]::Bold), ([System.Drawing.GraphicsUnit]::Pixel)
  $fundo = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(200, 0, 0, 0))
  foreach ($r in $D.rotulos) {
    $g.FillRectangle($fundo, [int]$r.x, [int]$r.y, 64, 24)
    $g.DrawString([string]$r.texto, $fonte, [System.Drawing.Brushes]::White, ([int]$r.x + 4), ([int]$r.y + 3))
  }
  $g.Dispose()
}
$cod = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$ep = New-Object System.Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), ([long]$D.qualidade)
$ms = New-Object System.IO.MemoryStream
$img.Save($ms, $cod, $ep)
$w = $img.Width; $h = $img.Height
$img.Dispose()
@{ w = $w; h = $h; jpeg = [Convert]::ToBase64String($ms.ToArray()) } | ConvertTo-Json -Compress
"""


def bmp_24(largura: int, altura: int, linhas_de_baixo_para_cima: bytes) -> bytes:
    """Arquivo BMP de 24 bits a partir das linhas já alinhadas em 4 bytes (formato que o GetDIBits devolve)."""
    passo = (largura * 3 + 3) // 4 * 4
    if len(linhas_de_baixo_para_cima) != passo * altura:
        raise ValueError(f"esperava {passo * altura} bytes de imagem, vieram {len(linhas_de_baixo_para_cima)}")
    cabecalho_info = struct.pack("<IiiHHIIiiII", 40, largura, altura, 1, 24, 0, passo * altura, 2835, 2835, 0, 0)
    cabecalho = struct.pack("<2sIHHI", b"BM", 14 + 40 + passo * altura, 0, 0, 14 + 40)
    return cabecalho + cabecalho_info + linhas_de_baixo_para_cima


class _Gdi:
    """GDI do Windows pelo ctypes: monitores e cópia da tela, sem dependência nova."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes as wt
        self.ct, self.wt = ctypes, wt
        u = ctypes.WinDLL("user32", use_last_error=True)
        g = ctypes.WinDLL("gdi32", use_last_error=True)
        H = wt.HANDLE
        u.SetProcessDPIAware.restype = wt.BOOL
        u.GetDC.argtypes, u.GetDC.restype = [wt.HWND], H
        u.ReleaseDC.argtypes, u.ReleaseDC.restype = [wt.HWND, H], ctypes.c_int
        u.GetSystemMetrics.argtypes, u.GetSystemMetrics.restype = [ctypes.c_int], ctypes.c_int
        self.ProcMonitor = ctypes.WINFUNCTYPE(wt.BOOL, H, H, ctypes.POINTER(wt.RECT), wt.LPARAM)
        u.EnumDisplayMonitors.argtypes = [H, ctypes.c_void_p, self.ProcMonitor, wt.LPARAM]
        u.EnumDisplayMonitors.restype = wt.BOOL
        g.CreateCompatibleDC.argtypes, g.CreateCompatibleDC.restype = [H], H
        g.CreateCompatibleBitmap.argtypes, g.CreateCompatibleBitmap.restype = [H, ctypes.c_int, ctypes.c_int], H
        g.SelectObject.argtypes, g.SelectObject.restype = [H, H], H
        g.SetStretchBltMode.argtypes, g.SetStretchBltMode.restype = [H, ctypes.c_int], ctypes.c_int
        g.SetBrushOrgEx.argtypes, g.SetBrushOrgEx.restype = [H, ctypes.c_int, ctypes.c_int, ctypes.c_void_p], wt.BOOL
        g.StretchBlt.argtypes = [H] + [ctypes.c_int] * 4 + [H] + [ctypes.c_int] * 4 + [wt.DWORD]
        g.StretchBlt.restype = wt.BOOL
        g.GetDIBits.argtypes = [H, H, wt.UINT, wt.UINT, ctypes.c_void_p, ctypes.c_void_p, wt.UINT]
        g.GetDIBits.restype = ctypes.c_int
        g.DeleteObject.argtypes, g.DeleteObject.restype = [H], wt.BOOL
        g.DeleteDC.argtypes, g.DeleteDC.restype = [H], wt.BOOL
        self.u, self.g = u, g
        u.SetProcessDPIAware()  # pixels reais, como o SetProcessDPIAware dos scripts de entrada

    def monitores(self) -> list[tuple[int, int, int, int]]:
        """Retângulos (x, y, largura, altura) na ordem do EnumDisplayMonitors (a mesma do Screen.AllScreens)."""
        achados = []

        def cada(_h, _dc, r, _p):
            achados.append((r.contents.left, r.contents.top, r.contents.right - r.contents.left,
                            r.contents.bottom - r.contents.top))
            return True

        self.u.EnumDisplayMonitors(None, None, self.ProcMonitor(cada), 0)
        return achados

    def tela_virtual(self) -> tuple[int, int, int, int]:
        m = self.u.GetSystemMetrics
        return m(76), m(77), m(78), m(79)  # SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN, SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN

    def folha(self, area, colunas: int, linhas: int, cw: int, ch: int, quadros: int, intervalo_ms: int):
        """Copia a área da tela `quadros` vezes para uma grade de células cw x ch. Devolve (bmp, tempos em s)."""
        ct = self.ct
        x, y, w, h = area
        W, H = cw * colunas, ch * linhas
        tela = self.u.GetDC(None)
        if not tela:
            raise RuntimeError("GetDC da tela falhou (sem área de trabalho nesta sessão?)")
        mem = self.g.CreateCompatibleDC(tela)
        bmp = self.g.CreateCompatibleBitmap(tela, W, H)
        tempos = []
        try:
            velho = self.g.SelectObject(mem, bmp)
            self.g.SetStretchBltMode(mem, 4)  # HALFTONE: reduz com média, sem serrilhado
            self.g.SetBrushOrgEx(mem, 0, 0, None)
            inicio = time.monotonic()
            for i in range(quadros):
                falta = inicio + i * intervalo_ms / 1000 - time.monotonic()
                if falta > 0:
                    time.sleep(falta)
                t = time.monotonic() - inicio
                cx, cy = (i % colunas) * cw, (i // colunas) * ch
                if not self.g.StretchBlt(mem, cx, cy, cw, ch, tela, x, y, w, h, 0x00CC0020):  # SRCCOPY
                    raise RuntimeError(f"StretchBlt falhou (erro {ct.get_last_error()})")
                tempos.append(round(t, 2))
            self.g.SelectObject(mem, velho)
            passo = (W * 3 + 3) // 4 * 4
            info = ct.create_string_buffer(struct.pack("<IiiHHIIiiII", 40, W, H, 1, 24, 0, 0, 0, 0, 0, 0), 40 + 16)
            dados = ct.create_string_buffer(passo * H)
            if self.g.GetDIBits(mem, bmp, 0, H, dados, info, 0) != H:  # DIB_RGB_COLORS
                raise RuntimeError(f"GetDIBits falhou (erro {ct.get_last_error()})")
            return bmp_24(W, H, dados.raw), tempos
        finally:
            self.g.DeleteObject(bmp)
            self.g.DeleteDC(mem)
            self.u.ReleaseDC(None, tela)


_gdi: _Gdi | None = None


def gdi() -> _Gdi:
    global _gdi
    if not WINDOWS:
        raise RuntimeError("tela e entrada só no Windows")
    if _gdi is None:
        _gdi = _Gdi()
    return _gdi


def area_da_captura(monitor: int, regiao) -> tuple[tuple[int, int, int, int], int]:
    """Área real a capturar (região, um monitor ou todos) e quantos monitores existem."""
    g = gdi()
    mons = g.monitores()
    if regiao:
        area = tuple(int(v) for v in regiao)
    elif 1 <= monitor <= len(mons):
        area = mons[monitor - 1]
    else:
        area = g.tela_virtual()
    return area, max(1, len(mons))


def tirar_folha(area, colunas: int, linhas: int, cw: int, ch: int, quadros: int, intervalo_ms: int):
    return gdi().folha(area, colunas, linhas, cw, ch, quadros, intervalo_ms)


def codificar(bmp: bytes, qualidade: int, rotulos=None, timeout: float = 60) -> dict:
    """BMP -> JPEG (base64) pelo System.Drawing, com rótulos opcionais. O arquivo temporário é apagado sempre."""
    fd, caminho = tempfile.mkstemp(prefix="pc_tela_", suffix=".bmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(bmp)
        return json.loads(rodar_ps(_CODIFICAR, {"arquivo": caminho, "qualidade": qualidade,
                                                "rotulos": rotulos or []}, timeout=timeout))
    finally:
        try:
            os.unlink(caminho)
        except OSError:
            pass


_ENTRADA = r"""
Add-Type -AssemblyName System.Windows.Forms
Add-Type -Namespace AgPc -Name In -MemberDefinition @'
[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
[DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
[DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, int d, System.UIntPtr e);
'@
[void][AgPc.In]::SetProcessDPIAware()
function Ev($f, $d = 0) { [AgPc.In]::mouse_event([uint32]$f, 0, 0, [int]$d, [UIntPtr]::Zero) }
function Pos($x, $y) { [void][AgPc.In]::SetCursorPos([int]$x, [int]$y); Start-Sleep -Milliseconds 40 }
function Clique($baixo, $cima) { Ev $baixo; Start-Sleep -Milliseconds 30; Ev $cima }
switch ($D.acao) {
  'mover'    { Pos $D.x $D.y }
  'clicar'   { Pos $D.x $D.y; Clique 2 4 }
  'duplo'    { Pos $D.x $D.y; Clique 2 4; Start-Sleep -Milliseconds 70; Clique 2 4 }
  'direito'  { Pos $D.x $D.y; Clique 8 16 }
  'meio'     { Pos $D.x $D.y; Clique 32 64 }
  'arrastar' {
    Pos $D.x $D.y; Ev 2
    for ($i = 1; $i -le 20; $i++) { Pos ($D.x + ($D.x2 - $D.x) * $i / 20) ($D.y + ($D.y2 - $D.y) * $i / 20) }
    Ev 4
  }
  'rolar'    { if ($null -ne $D.x) { Pos $D.x $D.y }; Ev 0x800 (120 * $D.quantidade) }
  'digitar'  { [System.Windows.Forms.SendKeys]::SendWait($D.texto) }
  'teclas'   { [System.Windows.Forms.SendKeys]::SendWait($D.teclas) }
}
$p = [System.Windows.Forms.Cursor]::Position
"$($p.X) $($p.Y)"
"""


def rodar_ps(script: str, dados: dict, timeout: float = 60) -> str:
    """Roda um script curto do PowerShell com $D = dados (JSON). Devolve a saída; lança RuntimeError se falhar."""
    if not WINDOWS:
        raise RuntimeError("tela e entrada só no Windows")
    b64 = base64.b64encode(json.dumps(dados).encode()).decode()
    completo = ("$ErrorActionPreference = 'Stop'\n"
                f"$D = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{b64}')) | ConvertFrom-Json\n"
                + script)
    cod = base64.b64encode(completo.encode("utf-16-le")).decode()
    r = subprocess.run(["powershell", "-NoLogo", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                        "-EncodedCommand", cod], capture_output=True, timeout=timeout,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", errors="replace").strip()[-600:] or f"PowerShell saiu com {r.returncode}")
    return r.stdout.decode("utf-8", errors="replace").strip()


LIMITE_QUADROS = 12
LIMITE_TOTAL_MS = 20_000  # tempo máximo de uma montagem: a chamada inteira precisa caber na espera do conector


def plano_montagem(quadros: int, colunas: int | None, largura: int) -> dict:
    """Grade da montagem: quantas colunas e linhas, e a largura de cada quadro (a largura total é o teto)."""
    n = int(quadros)
    if not 2 <= n <= LIMITE_QUADROS:
        raise ValueError(f"quadros deve ficar entre 2 e {LIMITE_QUADROS} (1 é uma captura normal)")
    cols = max(1, min(int(colunas), n)) if colunas else (2 if n <= 4 else 3 if n <= 9 else 4)
    return {"quadros": n, "colunas": cols, "linhas": -(-n // cols), "largura_celula": max(160, int(largura) // cols)}


def escapar_sendkeys(texto: str) -> str:
    especiais = set("+^%~(){}[]")
    saida = []
    for c in texto:
        if c in especiais:
            saida.append("{" + c + "}")
        elif c == "\n":
            saida.append("{ENTER}")
        elif c == "\t":
            saida.append("{TAB}")
        elif c != "\r":
            saida.append(c)
    return "".join(saida)


class Tela:
    def __init__(self):
        self.ultima: dict | None = None  # mapeamento da última captura (imagem -> tela)

    def regiao_real(self, regiao, coordenadas: str = "imagem"):
        """[x, y, largura, altura] nas coordenadas da última imagem (ou da tela) -> pixels reais da tela."""
        if regiao is None:
            return None
        try:
            x, y, w, h = (float(v) for v in regiao)
        except (TypeError, ValueError):
            raise ValueError("regiao deve ser [x, y, largura, altura]") from None
        if w < 8 or h < 8:
            raise ValueError("regiao pequena demais (mínimo 8 x 8)")
        u = self.ultima
        if coordenadas != "tela" and u:
            x, y, w, h = u["x"] + x / u["escala"], u["y"] + y / u["escala"], w / u["escala"], h / u["escala"]
        return [int(round(x)), int(round(y)), max(1, int(round(w))), max(1, int(round(h)))]

    def capturar(self, monitor: int = 0, largura: int = 1600, qualidade: int = 70, regiao=None, quadros: int = 1,
                 intervalo: int = 500, colunas: int | None = None, coordenadas: str = "imagem") -> dict:
        largura = max(320, min(int(largura or 1600), 3840))
        qualidade = max(20, min(int(qualidade or 70), 95))
        quadros = int(quadros or 1)
        reg = self.regiao_real(regiao, coordenadas)
        base = {"monitor": int(monitor or 0), "largura": largura, "qualidade": qualidade, "regiao": reg}
        if quadros > 1:
            return self._montagem(base, quadros, int(intervalo or 500), colunas)
        (x, y, w, h), telas = area_da_captura(base["monitor"], reg)
        esc = min(1.0, largura / w)
        cw, ch = max(1, int(w * esc)), max(1, int(h * esc))
        bmp, _ = tirar_folha((x, y, w, h), 1, 1, cw, ch, 1, 0)
        c = codificar(bmp, qualidade)
        jpeg = c["jpeg"]
        r = {"x": x, "y": y, "largura": w, "altura": h, "w": c["w"], "h": c["h"], "telas": telas,
             "escala": round(c["w"] / w, 5)}
        self.ultima = r  # com região, o mapa passa a ser o da região: clicar na imagem cai no lugar certo
        return {"tela": {"origem": [r["x"], r["y"]], "tamanho_real": [r["largura"], r["altura"]],
                         "tamanho_imagem": [r["w"], r["h"]], "monitores": r["telas"]},
                "dica": "pc_entrada usa as coordenadas desta imagem (o agente converte para a tela real)",
                "_imagem": {"base64": jpeg, "mime": "image/jpeg"}}

    def _montagem(self, base: dict, quadros: int, intervalo: int, colunas) -> dict:
        intervalo = max(100, min(intervalo, 5000))
        total = (quadros - 1) * intervalo
        if total > LIMITE_TOTAL_MS:
            raise ValueError(f"montagem longa demais ({total / 1000:.0f} s): use no máximo {LIMITE_TOTAL_MS // 1000} s "
                             "(menos quadros ou intervalo menor)")
        plano = plano_montagem(quadros, colunas, base["largura"])
        (x, y, w, h), telas = area_da_captura(base["monitor"], base["regiao"])
        cols = plano["colunas"]
        cw = max(1, min(plano["largura_celula"], w))
        ch = max(1, round(cw * h / w))
        bmp, tempos = tirar_folha((x, y, w, h), cols, plano["linhas"], cw, ch, plano["quadros"], intervalo)
        rotulos = [{"x": (i % cols) * cw, "y": (i // cols) * ch, "texto": f"{t:.1f}s"} for i, t in enumerate(tempos)]
        c = codificar(bmp, base["qualidade"], rotulos, timeout=60 + total / 1000)
        jpeg = c["jpeg"]
        r = {"x": x, "y": y, "largura": w, "altura": h, "w": c["w"], "h": c["h"], "telas": telas, "tempos": tempos}
        # a montagem não muda o mapa de cliques (self.ultima): as coordenadas de uma grade não valem para o pc_entrada
        return {"montagem": {"quadros": plano["quadros"], "colunas": plano["colunas"], "linhas": plano["linhas"],
                             "intervalo_ms": intervalo, "tempos_s": r["tempos"],
                             "area": [r["x"], r["y"], r["largura"], r["altura"]]},
                "tela": {"tamanho_imagem": [r["w"], r["h"]], "monitores": r["telas"]},
                "dica": "grade da esquerda para a direita e de cima para baixo; o rótulo de cada quadro é o tempo em "
                        "segundos. Não use estas coordenadas no pc_entrada: faça um pc_tela normal antes de clicar.",
                "_imagem": {"base64": jpeg, "mime": "image/jpeg"}}

    def para_tela(self, x, y, coordenadas: str = "imagem"):
        if x is None or y is None:
            return None, None
        if coordenadas == "tela" or not self.ultima:
            return int(x), int(y)
        u = self.ultima
        return int(round(u["x"] + float(x) / u["escala"])), int(round(u["y"] + float(y) / u["escala"]))

    def entrada(self, acao: str, x=None, y=None, x2=None, y2=None, texto=None, teclas=None, quantidade=None,
                coordenadas: str = "imagem") -> dict:
        acoes = {"mover", "clicar", "duplo", "direito", "meio", "arrastar", "rolar", "digitar", "teclas"}
        if acao not in acoes:
            raise ValueError(f"acao deve ser uma de: {', '.join(sorted(acoes))}")
        d = {"acao": acao}
        if acao in ("mover", "clicar", "duplo", "direito", "meio", "arrastar") and (x is None or y is None):
            raise ValueError("informe x e y")
        d["x"], d["y"] = self.para_tela(x, y, coordenadas)
        if acao == "arrastar":
            if x2 is None or y2 is None:
                raise ValueError("arrastar precisa de x2 e y2")
            d["x2"], d["y2"] = self.para_tela(x2, y2, coordenadas)
        if acao == "rolar":
            d["quantidade"] = int(quantidade or -3)  # negativo = para baixo
        if acao == "digitar":
            if not texto:
                raise ValueError("informe o texto")
            d["texto"] = escapar_sendkeys(str(texto))
        if acao == "teclas":
            if not teclas:
                raise ValueError("informe as teclas no formato do SendKeys, ex.: ^s, {ENTER}, %{F4}")
            d["teclas"] = str(teclas)
        cursor = rodar_ps(_ENTRADA, d)
        return {"feito": acao, "na_tela": [d.get("x"), d.get("y")], "cursor_agora": cursor}
