#!/data/data/com.termux/files/usr/bin/sh
# Instala no Termux o que a capacidade `midia` usa. Rodar UMA vez, com o ok do dono (muda pacotes do celular).
#   sh instalar_celular.sh            → yt-dlp, node, tesseract, fonte, whisper.cpp + modelo small (~470 MB)
#   MODELO=base sh instalar_celular.sh → modelo menor (~140 MB, erra mais nomes próprios)
set -e
BASE="${CONTROLE_IR_DIR:-$HOME/.controle-ir}"
MODELO="${MODELO:-small-q5_1}"

pkg install -y ffmpeg python-numpy nodejs-lts tesseract ttf-dejavu git cmake clang curl
pip install -U "yt-dlp[default]"
mkdir -p "$HOME/.config/yt-dlp"
grep -q "js-runtimes" "$HOME/.config/yt-dlp/config" 2>/dev/null || echo "--js-runtimes node" >> "$HOME/.config/yt-dlp/config"

# OCR em português
TESS="$PREFIX/share/tessdata"
[ -f "$TESS/por.traineddata" ] || curl -fsSL -o "$TESS/por.traineddata" \
  https://github.com/tesseract-ocr/tessdata_fast/raw/main/por.traineddata

# whisper.cpp (não há pacote no Termux: compila; ~5 min)
if ! command -v whisper-cli >/dev/null 2>&1; then
  [ -d "$BASE/whisper.cpp" ] || git clone --depth 1 https://github.com/ggml-org/whisper.cpp "$BASE/whisper.cpp"
  cd "$BASE/whisper.cpp"
  cmake -B build -DGGML_OPENMP=OFF -DCMAKE_BUILD_TYPE=Release
  cmake --build build -j4 --config Release --target whisper-cli
  ln -sf "$BASE/whisper.cpp/build/bin/whisper-cli" "$PREFIX/bin/whisper-cli"
fi
mkdir -p "$BASE/modelos"
[ -f "$BASE/modelos/ggml-$MODELO.bin" ] || curl -fL -o "$BASE/modelos/ggml-$MODELO.bin" \
  "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-$MODELO.bin"

echo "pronto. Confira: midia acao=diagnostico"
