#!/usr/bin/env python3
"""Roda um lote de sessões aninhadas em paralelo.

Uso: batch.py <arquivo_plano.json> <workers>
plano: lista de {"id","model","cond","task","max_turns"?,"budget"?}
Ordem intercalada (on/off alternados) para que variações de carga atinjam as duas condições igualmente.
"""
import concurrent.futures as cf
import json
import os
import pathlib
import subprocess
import sys

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))


def um(item):
    cmd = ['python3', str(O / 'tools' / 'run_one.py'), '--id', item['id'], '--model', item['model'], '--cond', item['cond'],
           '--task', item['task'], '--max-turns', str(item.get('max_turns', 40)), '--budget', str(item.get('budget', 3.0))]
    p = subprocess.run(cmd, capture_output=True, text=True)
    try:
        subprocess.run(['python3', str(O / 'tools' / 'metrics.py'), str(O / 'runs' / item['id'])], capture_output=True, text=True, timeout=120)
    except Exception:
        pass
    return item['id'], p.returncode, (p.stdout or '').strip()[-300:], (p.stderr or '').strip()[-300:]


def main():
    plano = json.load(open(sys.argv[1]))
    n = int(sys.argv[2])
    with cf.ThreadPoolExecutor(n) as ex:
        for rid, rc, out, err in ex.map(um, plano):
            print(rid, rc, out, err, flush=True)


if __name__ == '__main__':
    main()
