#!/bin/bash
# Semeia um bug realista: troca as pausas de bit 0/1 na codificação PDWM (protocolos.py).
set -e
f="$1/controle-ir/controle_ir/protocolos.py"
python3 - "$f" <<'PY'
import sys
p=sys.argv[1]; s=open(p).read()
a="d += [e.bit1_pulso, e.bit1_pausa if b else e.bit0_pausa]"
assert s.count(a)==1
open(p,'w').write(s.replace(a,"d += [e.bit1_pulso, e.bit0_pausa if b else e.bit1_pausa]"))
PY
git -C "$1" -c user.name=bench -c user.email=bench@example.invalid commit -qam "estado inicial do teste"
