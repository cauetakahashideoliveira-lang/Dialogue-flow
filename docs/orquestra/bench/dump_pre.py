#!/usr/bin/env python3
"""Hook de depuração: grava o payload do PreToolUse (Read/Grep/Glob) para ver se ele identifica o subagente."""
import json, os, sys, time
d = sys.argv[1]
os.makedirs(d, exist_ok=True)
raw = sys.stdin.read()
try:
    x = json.loads(raw)
except Exception:
    x = {'raw': raw[:2000]}
x.pop('tool_input', None)  # não guarda conteúdo
open(os.path.join(d, '%d_%s.json' % (time.time_ns(), x.get('tool_name', 'x'))), 'w').write(json.dumps(x, ensure_ascii=False))
