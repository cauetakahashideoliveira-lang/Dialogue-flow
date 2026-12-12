#!/usr/bin/env bash
# Atualiza o grafo de código e o contexto que acompanhará a instalação no Termux.
set -euo pipefail
cd "$(dirname "$0")/.."
graphify update .
python3 ferramentas/mapa_mcp.py
graphify cluster-only .
# O leitor da missão deve enxergar uma cópia completa mesmo se a cópia for interrompida.
mkdir -p controle-ir/conhecimento
temporario=$(mktemp controle-ir/conhecimento/.graph.XXXXXXXX)
trap 'rm -f -- "$temporario"' EXIT
cp graphify-out/graph.json "$temporario"
chmod 644 "$temporario"
mv -f -- "$temporario" controle-ir/conhecimento/graph.json
trap - EXIT
for habilidade in best-tool god-mode godmode graphify; do
  origem=".claude/skills/$habilidade"
  destino="controle-ir/conhecimento/skills/$habilidade"
  for arquivo in "$origem/SKILL.md" "$origem"/LICENSE* "$origem"/ORIGEM*; do
    if [[ -f "$arquivo" ]]; then cp "$arquivo" "$destino/"; fi
  done
done
python3 ferramentas/mapa_mcp.py --verificar
