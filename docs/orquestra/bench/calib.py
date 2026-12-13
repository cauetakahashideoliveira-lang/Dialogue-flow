#!/usr/bin/env python3
"""Calibra bytes/token por tipo de resultado de ferramenta (amostra de resultados reais das rodadas)."""
import glob, json, random, re, sys, pathlib
sys.path.insert(0, os.environ.get('ORQ_BENCH', '/tmp/orq-bench') + '/tools')
import os
import tok
TESTE = re.compile(r'(unittest|pytest|npm (run )?test|node --test|go test|cargo test)')
amostra = {}
for f in sorted(glob.glob(os.environ.get('ORQ_BENCH', '/tmp/orq-bench') + '/runs/*/stream.jsonl')):
    uses = {}
    for l in open(f):
        d = json.loads(l)
        if d.get('type') == 'assistant':
            for b in d['message'].get('content') or []:
                if b.get('type') == 'tool_use': uses[b['id']] = b
        elif d.get('type') == 'user' and isinstance(d['message'].get('content'), list):
            for b in d['message']['content']:
                if isinstance(b, dict) and b.get('type') == 'tool_result' and b.get('tool_use_id') in uses:
                    u = uses[b['tool_use_id']]; c = b.get('content')
                    t = c if isinstance(c, str) else '\n'.join(x.get('text', '') for x in (c or []) if isinstance(x, dict))
                    if len(t) < 300: continue
                    cat = u['name'] + ('(teste)' if u['name'] == 'Bash' and TESTE.search(u['input'].get('command', '')) else '')
                    amostra.setdefault(cat, []).append(t)
random.seed(3)
res = {}
for cat, ts in amostra.items():
    s = random.sample(ts, min(8, len(ts)))
    n = tok.contar(s, 'haiku')
    b = sum(len(t.encode()) for t in s)
    res[cat] = {'amostras': len(s), 'bytes_por_token': round(b / sum(n), 2)}
json.dump(res, open(os.environ.get('ORQ_BENCH', '/tmp/orq-bench') + '/calib.json', 'w'), indent=1)
print(res)
