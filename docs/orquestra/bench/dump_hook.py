#!/usr/bin/env python3
"""Hook de depuração (só leitura): guarda o payload PostToolUse do Bash para análise offline.

Não altera a saída da ferramenta: não imprime nada no stdout.
Uso: python3 dump_hook.py <pasta_da_rodada>
"""
import json
import os
import sys
import time

def main():
    pasta = sys.argv[1] if len(sys.argv) > 1 else '.'
    raw = sys.stdin.read()
    try:
        d = json.loads(raw)
    except Exception:
        return
    os.makedirs(os.path.join(pasta, 'hook'), exist_ok=True)
    nome = '%d_%s.json' % (time.time_ns(), (d.get('tool_use_id') or 'x')[-12:])
    with open(os.path.join(pasta, 'hook', nome), 'w') as f:
        json.dump(d, f)

if __name__ == '__main__':
    main()
