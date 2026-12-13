#!/usr/bin/env python3
"""Extrai métricas de cada rodada (runs/<id>/stream.jsonl + hook/*.json) para runs/<id>/metrics.json."""
import glob
import json
import os
import pathlib
import re
import subprocess
import sys

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))
TESTE = re.compile(r'(unittest|pytest|npm (run )?test|node --test|go test|cargo test|jest|vitest)')


def eleg(comandos, eventos):
    p = subprocess.run(['node', str(O / 'tools' / 'elig.cjs')], input=json.dumps({'comandos': comandos, 'eventos': eventos}),
                       capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def texto_resultado(c):
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return '\n'.join(x.get('text', '') for x in c if isinstance(x, dict))
    return ''


def analisar(run_dir):
    run_dir = pathlib.Path(run_dir)
    meta = json.load(open(run_dir / 'meta.json'))
    reqs = {}          # message.id -> dict
    ordem = []
    tool_uses = {}     # tool_use_id -> {name, input, ctx}
    resultados = {}    # tool_use_id -> texto
    init = None
    result = None
    for linha in open(run_dir / 'stream.jsonl'):
        try:
            d = json.loads(linha)
        except Exception:
            continue
        t = d.get('type')
        if t == 'system' and d.get('subtype') == 'init':
            init = d
        elif t == 'assistant':
            m = d.get('message') or {}
            mid = m.get('id')
            u = m.get('usage') or {}
            ctx = 'sub' if d.get('parent_tool_use_id') else 'main'
            if mid not in reqs:
                reqs[mid] = {'ctx': ctx, 'model': m.get('model'), 'in': 0, 'read': 0, 'write': 0, 'out': 0}
                ordem.append(mid)
            r = reqs[mid]
            if u and (u.get('output_tokens') or 0) >= r['out']:
                r.update({'in': u.get('input_tokens') or 0, 'read': u.get('cache_read_input_tokens') or 0,
                          'write': u.get('cache_creation_input_tokens') or 0, 'out': u.get('output_tokens') or 0})
            for b in m.get('content') or []:
                if b.get('type') == 'tool_use':
                    tool_uses[b['id']] = {'name': b.get('name'), 'input': b.get('input') or {}, 'ctx': ctx, 'req': mid}
        elif t == 'user':
            m = d.get('message') or {}
            for b in m.get('content') or [] if isinstance(m.get('content'), list) else []:
                if isinstance(b, dict) and b.get('type') == 'tool_result':
                    resultados[b.get('tool_use_id')] = texto_resultado(b.get('content'))
        elif t == 'result':
            result = d
    # Eventos do hook de depuração (saída ORIGINAL do Bash, antes do Orquestra)
    eventos = []
    for f in sorted(glob.glob(str(run_dir / 'hook' / '*.json'))):
        try:
            eventos.append(json.load(open(f)))
        except Exception:
            pass
    bash = [(k, v) for k, v in tool_uses.items() if v['name'] == 'Bash']
    comandos = [v['input'].get('command', '') for _, v in bash]
    e = eleg(comandos, eventos)
    ev_por_id = {}
    for ev, r in zip(eventos, e['eventos']):
        ev_por_id[ev.get('tool_use_id')] = r
    bash_rows = []
    main_ids = [i for i in ordem if reqs[i]['ctx'] == 'main']
    for (k, v), el in zip(bash, e['comandos']):
        res = resultados.get(k, '')
        r = ev_por_id.get(k) or {}
        bash_rows.append({'tool_use_id': k, 'req_idx': main_ids.index(v['req']) if v['req'] in main_ids else None,
                          'cmd': v['input'].get('command', '')[:300], 'ctx': v['ctx'], 'teste': bool(TESTE.search(v['input'].get('command', ''))),
                          'elegivel': el, 'compactado_visto': '[Orquestra:' in res, 'bytes_visto': len(res.encode()),
                          'bytes_original': r.get('antes'), 'compactaria': r.get('compacta'), 'bytes_compactado': r.get('depois'),
                          'omitidos': r.get('omitidos')})
    main = [reqs[i] for i in ordem if reqs[i]['ctx'] == 'main']
    sub = [reqs[i] for i in ordem if reqs[i]['ctx'] == 'sub']
    def tot(rs):
        return {k: sum(r[k] for r in rs) for k in ('in', 'read', 'write', 'out')}
    mu = (result or {}).get('modelUsage') or {}
    mu_tot = {'in': sum(v.get('inputTokens', 0) for v in mu.values()), 'read': sum(v.get('cacheReadInputTokens', 0) for v in mu.values()),
              'write': sum(v.get('cacheCreationInputTokens', 0) for v in mu.values()), 'out': sum(v.get('outputTokens', 0) for v in mu.values())}
    out = {
        **meta,
        'session_id': (init or {}).get('session_id'),
        'plugin_carregado': any(p.get('name') == 'orquestra' for p in (init or {}).get('plugins') or []),
        'is_error': (result or {}).get('is_error'), 'subtype': (result or {}).get('subtype'),
        'num_turns': (result or {}).get('num_turns'), 'duration_ms': (result or {}).get('duration_ms'),
        'cost_usd': (result or {}).get('total_cost_usd'),
        'modelUsage': {k: {kk: v.get(kk) for kk in ('inputTokens', 'outputTokens', 'cacheReadInputTokens', 'cacheCreationInputTokens', 'costUSD')} for k, v in mu.items()},
        'tokens_total': sum(mu_tot.values()), 'tokens': mu_tot,
        'main_reqs': len(main), 'sub_reqs': len(sub), 'main_tokens': tot(main), 'sub_tokens': tot(sub),
        'main_ctx_final': (main[-1]['in'] + main[-1]['read'] + main[-1]['write']) if main else None,
        'main_ctx_pico': max((r['in'] + r['read'] + r['write']) for r in main) if main else None,
        'main_ctx_serie': [r['in'] + r['read'] + r['write'] for r in main],
        'agentes': [v['input'].get('subagent_type') for v in tool_uses.values() if v['name'] in ('Task', 'Agent')],
        'skills': [v['input'].get('skill') for v in tool_uses.values() if v['name'] == 'Skill'],
        'ferramentas': {},
        'bash': bash_rows,
        'resposta': ((result or {}).get('result') or '')[:1500],
    }
    for v in tool_uses.values():
        out['ferramentas'][v['name']] = out['ferramentas'].get(v['name'], 0) + 1
    # Bytes de resultado de ferramenta que entraram no contexto PRINCIPAL, por ferramenta
    tr = {}
    for k, v in tool_uses.items():
        if v['ctx'] == 'main' and k in resultados:
            tr[v['name']] = tr.get(v['name'], 0) + len(resultados[k].encode())
    out['tool_result_bytes_main'] = tr
    # Peso no gasto: bytes do resultado x número de requisições seguintes que o releem (contexto principal)
    peso = {}
    n_main = len(main_ids)
    for k, v in tool_uses.items():
        if v['ctx'] == 'main' and k in resultados and v['req'] in main_ids:
            rest = n_main - main_ids.index(v['req']) - 1
            nome = v['name'] + ('(teste)' if v['name'] == 'Bash' and TESTE.search(v['input'].get('command', '')) else '')
            peso[nome] = peso.get(nome, 0) + len(resultados[k].encode()) * rest
    out['peso_bytes_x_reqs'] = peso
    out['base_ctx'] = out['main_ctx_serie'][0] if out['main_ctx_serie'] else None
    json.dump(out, open(run_dir / 'metrics.json', 'w'), indent=1, ensure_ascii=False)
    return out


if __name__ == '__main__':
    for d in sys.argv[1:]:
        m = analisar(d)
        print(json.dumps({k: m[k] for k in ('id', 'cond', 'task', 'num_turns', 'cost_usd', 'tokens_total', 'main_reqs', 'sub_reqs', 'agentes', 'skills')}, ensure_ascii=False))
        for b in m['bash']:
            if b['teste']:
                print('   ', b['ctx'], 'eleg=%s visto=%s orig=%s compactaria=%s' % (b['elegivel'], b['compactado_visto'], b['bytes_original'], b['compactaria']), b['cmd'][:120])
