#!/usr/bin/env bash
# Gera o pacote do celular e a skill /assistir portátil. Com --verificar, confere os pacotes existentes.
set -euo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
python3 "$RAIZ/ferramentas/skill_assistir.py" "$@"
exec python3 "$RAIZ/ferramentas/pacote.py" "$@"
