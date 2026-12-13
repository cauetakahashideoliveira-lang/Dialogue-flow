#!/usr/bin/env python3
"""Contabilidade do Orquestra NESTA sessão real (Opus, com conectores): compactações reais x overhead fixo."""
import glob
import json
import os
import re
import sys

OVERHEAD = 643
f = os.environ.get('ORQ_TRANSCRICAO') or max(glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')), key=os.path.getmtime)
precos = json.load(open(os.environ.get('ORQ_BENCH', '/tmp/orq-bench') + '/agregado.json'))['precos_por_milhao']
p = precos.get('claude-opus-5-5')
reqs, vistos, eventos = [], set(), []
for l in open(f):
    try:
        d = json.loads(l)
    except Exception:
        continue
    if d.get('isSidechain'):
        continue
    m = d.get('message') or {}
    if d.get('type') == 'assistant' and m.get('usage') and m.get('id') not in vistos:
        vistos.add(m['id'])
        u = m['usage']
        # Mensagens sintéticas (erro de limite da conta, por exemplo) vêm com uso zerado: não são requisições.
        if m.get('model') == '<synthetic>' or not (u.get('input_tokens', 0) + u.get('cache_read_input_tokens', 0) + u.get('cache_creation_input_tokens', 0)):
            continue
        reqs.append({'in': u['input_tokens'], 'read': u.get('cache_read_input_tokens', 0), 'write': u.get('cache_creation_input_tokens', 0),
                     'out': u['output_tokens']})
    if d.get('type') == 'user' and isinstance(m.get('content'), list):
        for b in m['content']:
            if isinstance(b, dict) and b.get('type') == 'tool_result':
                c = b.get('content')
                t = c if isinstance(c, str) else '\n'.join(x.get('text', '') for x in (c or []) if isinstance(x, dict))
                if re.search(r'\[Orquestra: \d+ testes OK omitidos', t) and re.search(r'\[Orquestra: prova [0-9a-zA-Z]', t):
                    eventos.append({'apos_req': len(reqs), 'texto': t[:120], 'pytest': 'PASSED' in t})
# tokens poupados por evento (medidos no corpus com o mesmo comando e o mesmo arquivo)
poupado = {'pytest': 2884 - 368, 'unittest': 3462 - 286}
R = len(reqs)
# Compactação automática do Claude Code: o contexto recomeça e a economia de um evento deixa de se repetir.
ctx = [r['in'] + r['read'] + r['write'] for r in reqs]
quedas = [i for i in range(1, R) if ctx[i] < 0.6 * ctx[i - 1]]
eco_tok = eco_usd = 0.0
for e in eventos:
    s = poupado['pytest'] if e['pytest'] else poupado['unittest']
    fim = min([q for q in quedas if q > e['apos_req']] or [R])
    depois = fim - e['apos_req']
    e['tokens_poupados'] = s
    e['reqs_seguintes'] = depois
    eco_tok += s * depois
    if p and depois:
        eco_usd += s * (p['write'] + p['read'] * (depois - 1)) / 1e6
ov_tok = OVERHEAD * R
ov_usd = OVERHEAD * (p['write'] + p['read'] * (R - 1)) / 1e6 if p else 0
tot_tok = sum(r['in'] + r['read'] + r['write'] + r['out'] for r in reqs)
tot_usd = sum(r['in'] * p['in'] + r['read'] * p['read'] + r['write'] * p['write'] + r['out'] * p['out'] for r in reqs) / 1e6 if p else None
res = {'requisicoes': R, 'compactacoes_do_claude_code_em': quedas, 'base_1a_req': reqs[0]['in'] + reqs[0]['read'] + reqs[0]['write'], 'contexto_atual': reqs[-1]['in'] + reqs[-1]['read'] + reqs[-1]['write'],
       'tokens_total': tot_tok, 'custo_estimado_usd': tot_usd, 'eventos': eventos, 'economia_tok': eco_tok, 'overhead_tok': ov_tok,
       'liquido_tok': eco_tok - ov_tok, 'liquido_pct_tok': 100 * (eco_tok - ov_tok) / (tot_tok + eco_tok - ov_tok),
       'economia_usd': eco_usd, 'overhead_usd': ov_usd, 'liquido_usd': eco_usd - ov_usd,
       'liquido_pct_usd': 100 * (eco_usd - ov_usd) / (tot_usd + eco_usd - ov_usd) if tot_usd else None}
json.dump(res, open(os.environ.get('ORQ_BENCH', '/tmp/orq-bench') + '/sessao_atual.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps({k: v for k, v in res.items() if k != 'eventos'}, indent=1), [(e['tokens_poupados'], e['reqs_seguintes']) for e in eventos])
