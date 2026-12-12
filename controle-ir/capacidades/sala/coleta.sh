#!/data/data/com.termux/files/usr/bin/bash
# Coleta guiada do sonar da sala, direto no Termux (faz o mesmo que o conector, uma etapa por vez):
#   bash ~/controle-ir/capacidades/sala/coleta.sh [sessão]
# 1. confere tudo sem som (testar);
# 2. calibra: fundo, 5 disparos iguais e 1 a meia amplitude; com a trena, compara com uma parede à frente do topo;
# 3. faz uma varredura de 5 disparos em cada posição que você marcar (id, x, y em metros e giro em graus, sempre a
#    partir da 1ª posição: +y é para onde o topo do celular apontava nela, giro anti-horário visto de cima). Depois
#    de cada posição, a sessão junta todas (acao=sessao) e sugere a próxima: a que mais separa o que ficou ambíguo;
# 4. no fim, e só depois das previsões gravadas, pergunta as medidas da trena e compara (avaliar).
# Parar a qualquer momento: Ctrl+C (o volume volta sozinho) ou crie ~/.controle-ir/PARAR.
# Avise quem estiver na sala antes: o celular toca varreduras de som (volume até 70 %).
set -u
AQUI="$(cd "${BASH_SOURCE[0]%/*}" && pwd)"
SESSAO="${1:-$(date +%Y%m%d-%H%M%S)}"

cap() {  # chama a capacidade com um JSON e mostra a resposta legível
  printf '%s' "$1" | python3 "$AQUI/principal.py" |
    python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin), ensure_ascii=False, indent=1))'
}

esperar() {  # acompanha o processo da varredura/calibração até o fim
  local tipo="$1" fase
  while :; do
    fase="$(printf '{"acao":"estado","tipo":"%s","sessao":"%s"}' "$tipo" "$SESSAO" | python3 "$AQUI/principal.py" |
      python3 -c 'import json,sys; print(json.load(sys.stdin).get("fase") or "")')"
    case "$fase" in fim|parado|erro|"") break ;; esac
    echo "  … $fase"
    sleep 10
  done
}

numero() {  # lê um número (ponto ou vírgula); vazio = padrão
  local pergunta="$1" padrao="$2" v
  read -r -p "$pergunta [$padrao]: " v
  v="${v:-$padrao}"
  v="${v/,/.}"
  if [[ "$v" =~ ^-?[0-9]+(\.[0-9]+)?$ ]]; then echo "$v"; else echo "$padrao"; fi
}

echo "== Sonar da sala · sessão $SESSAO"
echo "Deixe o celular deitado na mesa, tela para cima, longe da borda. Avise quem está na sala."
cap '{"acao":"testar"}'
read -r -p "Tudo pronto? (s/N) " ok; [[ "$ok" =~ ^[sS] ]] || exit 0

read -r -p "Calibrar agora? (S/n) " cal
if [[ ! "$cal" =~ ^[nN] ]]; then
  parede="$(numero "Trena: centro do celular até a parede À FRENTE do topo, em m (0 = sem trena)" 0)"
  extra=""; [ "$parede" != "0" ] && extra=",\"parede_m\":$parede"
  cap "{\"acao\":\"calibrar\",\"esperar_s\":140$extra}" >/dev/null
  esperar calibracao
  cap '{"acao":"estado","tipo":"calibracao"}'
fi

n=1
px=0; py=0; pg=0
while :; do
  echo; echo "== Posição P$n"
  if [ "$n" -eq 1 ]; then x=0; y=0; g=0; echo "A 1ª posição é a origem (x=0, y=0, giro=0)."
  else
    echo "Informe onde o celular ficou DE VERDADE (Enter aceita a sugestão):"
    x="$(numero "x (m, + = à direita do celular NA 1ª POSIÇÃO)" "$px")"
    y="$(numero "y (m, + = para onde o topo apontava na 1ª posição)" "$py")"
    g="$(numero "giro (graus desde a 1ª posição, anti-horário visto de cima)" "$pg")"
  fi
  read -r -p "Celular no lugar e parado? Enter para medir" _
  cap "{\"acao\":\"varredura\",\"sessao\":\"$SESSAO\",\"pose\":{\"id\":\"P$n\",\"x\":$x,\"y\":$y,\"giro_graus\":$g,\"fonte\":\"marca manual\"},\"esperar_s\":140}" >/dev/null
  esperar varredura
  pasta="$(printf '{"acao":"estado","sessao":"%s","pose":{"id":"P%s"}}' "$SESSAO" "$n" | python3 "$AQUI/principal.py" |
    python3 -c 'import json,sys; print(json.load(sys.stdin).get("pasta") or "")')"
  [ -f "$pasta/tabela.md" ] && cat "$pasta/tabela.md"
  prox="$(printf '{"acao":"sessao","sessao":"%s"}' "$SESSAO" | python3 "$AQUI/principal.py" | python3 -c '
import json, sys
o = json.load(sys.stdin)
for a in o.get("ambiguidades_abertas") or []:
    print("  ainda ambíguo:", a.get("motivo") or a.get("id"), file=sys.stderr)
p = o.get("proxima_posicao") or {}
print(p.get("x", 0), p.get("y", 0), p.get("giro_graus", 0), p.get("instrucao", ""), sep="\t")')"
  IFS=$'\t' read -r px py pg pinstr <<< "$prox"
  px="${px:-0}"; py="${py:-0}"; pg="${pg:-0}"
  if [ -n "${pinstr:-}" ]; then
    echo "Próxima posição sugerida (P$((n + 1))): $pinstr"
    echo "  (x=$px m, y=$py m, giro=$pg°, no referencial da P1)"
  else
    echo "Nada ambíguo a separar com outra posição."; px=0; py=0; pg=0
  fi
  read -r -p "Outra posição? (s/N) " mais; [[ "$mais" =~ ^[sS] ]] || break
  n=$((n + 1))
done
[ -f "$HOME/.controle-ir/medicoes/sala/varreduras/$SESSAO/modelo3d.html" ] &&
  echo "Modelo 3D com todas as posições: ~/.controle-ir/medicoes/sala/varreduras/$SESSAO/modelo3d.html"

echo; read -r -p "Agora (e só agora) quer comparar com a trena? (s/N) " av
if [[ "$av" =~ ^[sS] ]]; then
  for i in $(seq 1 "$n"); do
    echo "== Trena na posição P$i (do centro do celular; frente = lado do topo)"
    t="$(numero "teto acima do celular (m)" 0)"; f="$(numero "parede da frente" 0)"; b="$(numero "fundo" 0)"
    e="$(numero "esquerda" 0)"; d="$(numero "direita" 0)"
    cap "{\"acao\":\"avaliar\",\"sessao\":\"$SESSAO\",\"pose\":{\"id\":\"P$i\"},\"gabarito\":{\"teto_acima_do_celular_m\":$t,\"paredes\":{\"frente\":$f,\"fundo\":$b,\"esquerda\":$e,\"direita\":$d}}}"
  done
fi
echo "Registros: ~/.controle-ir/medicoes/sala/varreduras/$SESSAO/"
