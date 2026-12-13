#!/usr/bin/env python3
"""0.3.3 vs candidato no corpus (tokens exatos). Inclui a ideia 'prévia inteligente' para saídas >30k."""
import os
import glob
import json
import pathlib
import subprocess
import sys

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))
sys.path.insert(0, str(O / 'tools'))
import tok  # noqa: E402
from analyze_corpus import previa, LIMITE  # noqa: E402

RECIBO = '\n[Orquestra: prova cU-ht3FXRsbRu0gl11VLpRXlkSwizaNbI3_zqLo4lxU | linhas originais | 24h neste ambiente]\n'
atual = {l['id']: l for l in json.load(open(O / 'corpus_resultado.json'))}
itens = [json.load(open(f)) for f in sorted(glob.glob(str(O / 'corpus' / '*.json')))]
evs = [{'tool_input': {'command': i['command']}, 'tool_response': {'stdout': i['output']}} for i in itens]
p = subprocess.run(['node', str(O / 'tools' / 'candidato.cjs')], input=json.dumps({'eventos': evs}), capture_output=True, text=True, check=True)
cand = json.loads(p.stdout)['eventos']
textos, linhas = [], []
for it, c in zip(itens, cand):
    a = atual[it['id']]
    falhou = it['exit'] != 0
    grande = len(it['output']) > LIMITE
    if falhou:
        novo = a and None
        txt = previa(it['output']) if grande else it['output']
        modo = 'falhou: intacto'
    elif grande:
        # prévia inteligente: compacta a saída COMPLETA (o hook pode ler persistedOutputPath) se ficar menor que a prévia
        txt = previa(it['output'])
        modo = 'previa'
        if c['compacta']:
            txt2 = c['texto'] + RECIBO
            if len(txt2) < len(txt):
                txt, modo = txt2, 'previa-inteligente'
    else:
        txt = (c['texto'] + RECIBO) if c['compacta'] else it['output']
        modo = 'compactado' if c['compacta'] else 'intacto'
    linhas.append({'id': it['id'], 'modo': modo, 'tok_sem': a['tok_sem'], 'tok_033': a['tok_com']})
    textos.append(txt)
n = tok.contar(textos, 'haiku')
for l, k in zip(linhas, n):
    l['tok_cand'] = k
json.dump(linhas, open(O / 'candidato_resultado.json', 'w'), indent=1)
tot = {k: sum(l[k] for l in linhas) for k in ('tok_sem', 'tok_033', 'tok_cand')}
for l in linhas:
    if l['tok_033'] != l['tok_cand']:
        print('%-32s %-20s sem plugin %6d | 0.3.3 %6d | candidato %6d' % (l['id'], l['modo'], l['tok_sem'], l['tok_033'], l['tok_cand']))
print('TOTAL corpus: sem plugin %d | 0.3.3 %d (%.1f%%) | candidato %d (%.1f%%)' % (
    tot['tok_sem'], tot['tok_033'], 100 * (1 - tot['tok_033'] / tot['tok_sem']), tot['tok_cand'], 100 * (1 - tot['tok_cand'] / tot['tok_sem'])))
