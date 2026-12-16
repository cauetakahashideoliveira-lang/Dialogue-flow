# Instala no PC Windows o que a capacidade `midia` usa (assistir, ouvir, estudar páginas). Idempotente.
#   powershell -ExecutionPolicy Bypass -File instalar_pc.ps1
# ffmpeg e tesseract pelo winget; pacotes Python pelo pip (Whisper na GPU via rodas nvidia-*); Chromium do Playwright.
$ErrorActionPreference = "Continue"
function Tem($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function RecarregarPath {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

if (-not (Tem ffmpeg)) {
  winget install -e --id Gyan.FFmpeg --silent --accept-source-agreements --accept-package-agreements | Out-Null
  RecarregarPath
}
if (-not (Tem tesseract) -and -not (Test-Path "$env:ProgramFiles\Tesseract-OCR\tesseract.exe")) {
  winget install -e --id UB-Mannheim.TesseractOCR --silent --accept-source-agreements --accept-package-agreements | Out-Null
}
$tess = "$env:ProgramFiles\Tesseract-OCR"
if (Test-Path $tess) {
  $u = [Environment]::GetEnvironmentVariable("Path", "User")
  if ($u -notlike "*Tesseract-OCR*") { [Environment]::SetEnvironmentVariable("Path", "$u;$tess", "User") }
  if (-not (Test-Path "$tess\tessdata\por.traineddata")) {
    curl.exe -fsSL -o "$tess\tessdata\por.traineddata" https://github.com/tesseract-ocr/tessdata_fast/raw/main/por.traineddata
  }
}
RecarregarPath

python -m pip install -q --disable-pip-version-check -U "yt-dlp[default]" faster-whisper PyAudioWPatch playwright `
  trafilatura pypdf python-docx python-pptx openpyxl numpy nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
python -m playwright install chromium | Out-Null

# YouTube: o yt-dlp precisa de um runtime JS; o Node já está no PC
$cfg = "$env:APPDATA\yt-dlp\config.txt"
New-Item -ItemType Directory -Force (Split-Path $cfg) | Out-Null
if (-not (Test-Path $cfg) -or -not (Select-String -Path $cfg -Pattern "js-runtimes" -Quiet)) {
  Add-Content $cfg "--js-runtimes node"
}

$py = @"
import importlib.util as u, shutil, sys
sys.path.insert(0, r'$PSScriptRoot')
import transcrever
print({'ffmpeg': bool(shutil.which('ffmpeg')), 'tesseract': bool(shutil.which('tesseract')),
       'cuda': transcrever.tem_cuda(), **{m: bool(u.find_spec(m)) for m in
       ['yt_dlp','faster_whisper','pyaudiowpatch','playwright','trafilatura','pypdf']}})
"@
python -c $py
