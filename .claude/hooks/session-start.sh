#!/bin/bash
# A abertura da sessão não depende da rede. Preparação explícita só na nuvem.
set -euo pipefail
[[ ${CLAUDE_CODE_REMOTE:-} == true ]] || exit 0

case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) export PATH="$HOME/.local/bin:$PATH" ;;
esac
if [[ -n ${CLAUDE_ENV_FILE:-} ]]; then
  # A expansão ocorre na sessão que carrega o arquivo.
  linha='export PATH="$HOME/.local/bin:$PATH"'
  if ! grep -qxF "$linha" "$CLAUDE_ENV_FILE" 2>/dev/null; then
    echo "$linha" >> "$CLAUDE_ENV_FILE" || echo "Não foi possível persistir o PATH." >&2
  fi
fi
(( $# )) || exit 0
if [[ $# != 2 || $1 != --preparar || ! $2 =~ ^(grafo|testes|todos)$ ]]; then
  echo "Uso na nuvem: bash .claude/hooks/session-start.sh --preparar grafo|testes|todos" >&2
  exit 2
fi

instalar_pip() {
  local flags=()
  [[ -n ${VIRTUAL_ENV:-} ]] || flags+=(--user)
  python3 -m pip install --disable-pip-version-check "${flags[@]}" "$@" >&2
}

grafo() {
  command -v graphify >/dev/null && return 0
  local pacote='graphifyy[sql]==0.9.111'
  if command -v uv >/dev/null; then
    uv tool install "$pacote" >&2 || return 1
  else
    instalar_pip "$pacote" || return 1
  fi
  command -v graphify >/dev/null
}

testes() {
  python3 -c 'import numpy' >/dev/null 2>&1 && return 0
  instalar_pip numpy && python3 -c 'import numpy'
}

erro=0
for tarefa in grafo testes; do
  if [[ $2 == todos || $2 == "$tarefa" ]]; then
    "$tarefa" || { echo "Falha ao preparar $tarefa." >&2; erro=1; }
  fi
done
exit "$erro"
