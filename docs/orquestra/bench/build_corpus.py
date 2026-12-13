#!/usr/bin/env python3
"""Gera o corpus de saídas reais de testes (stdout+stderr juntos, como o Bash do Claude Code entrega)."""
import concurrent.futures as cf
import os
import json
import pathlib
import shutil
import subprocess
import sys

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))
C = O / 'corpus'
C.mkdir(exist_ok=True)
SB = O / 'sb'
for nome, bug in (('corpus', False), ('corpus_bug', True)):
    if not (SB / nome).exists():
        shutil.copytree(SB / 'base', SB / nome, symlinks=True)
        if bug:
            subprocess.run(['bash', str(O / 'tools' / 'setups' / 'bug.sh'), str(SB / nome)], check=True)

DF = str(SB / 'corpus')
arquivos = sorted(p.name for p in (SB / 'corpus' / 'testes').glob('test_*.py'))
itens = [
    ('df_unittest', DF, 'python3 -m unittest discover -s testes'),
    ('df_unittest_v', DF, 'python3 -m unittest discover -s testes -v'),
    ('df_pytest', DF, 'python3 -m pytest testes'),
    ('df_pytest_v', DF, 'python3 -m pytest testes -v'),
    ('df_pytest_q', DF, 'python3 -m pytest testes -q'),
    ('dfbug_unittest_v', str(SB / 'corpus_bug'), 'python3 -m unittest discover -s testes -v'),
    ('dfbug_pytest_v', str(SB / 'corpus_bug'), 'python3 -m pytest testes -v'),
]
for a in arquivos:
    itens.append(('dff_u_' + a[:-3], DF, f'python3 -m unittest discover -s testes -p {a} -v'))
    itens.append(('dff_p_' + a[:-3], DF, f'python3 -m pytest testes/{a} -v'))
S = O / 'synth'
itens += [
    ('go_v', str(S / 'go'), 'go test -v ./...'),
    ('go', str(S / 'go'), 'go test ./...'),
    ('rust', str(S / 'rust'), 'cargo test'),
    ('rust_q', str(S / 'rust'), 'cargo test -q'),
    ('node', str(S / 'node'), 'node --test'),
    ('node_tap', str(S / 'node'), 'node --test --test-reporter=tap'),
    ('node_npm', str(S / 'node'), 'npm test'),
    ('py_param_v', str(S / 'py'), 'python3 -m pytest -v'),
    ('py_param', str(S / 'py'), 'python3 -m pytest'),
    ('pyu_v', str(S / 'pyu'), 'python3 -m unittest -v'),
    ('pyu', str(S / 'pyu'), 'python3 -m unittest'),
]


def rodar(item):
    iid, cwd, cmd = item
    dest = C / (iid + '.json')
    if dest.exists():
        return iid, 'cache'
    try:
        p = subprocess.run(['bash', '-c', cmd], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
        out, rc = p.stdout.decode('utf8', 'replace'), p.returncode
    except subprocess.TimeoutExpired:
        out, rc = '', 'timeout'
    json.dump({'id': iid, 'cwd': cwd, 'command': cmd, 'exit': rc, 'output': out}, open(dest, 'w'))
    return iid, rc


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    # Rust primeiro sozinho (compila) para não medir a compilação junto em paralelo
    with cf.ThreadPoolExecutor(n) as ex:
        for iid, rc in ex.map(rodar, itens):
            print(iid, rc, flush=True)
