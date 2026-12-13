#!/usr/bin/env python3
"""Agrega todas as rodadas A/B: comparação empírica (com vs sem plugin) e contabilidade exata dentro de cada rodada.

Saída: agregado.json + tabelas em texto (markdown) no stdout.
"""
import glob
import json
import os
import pathlib
import random
import re
import statistics as st
import subprocess
import sys

import numpy as np

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))
sys.path.insert(0, str(O / 'tools'))
import tok  # noqa: E402

OVERHEAD = 643  # tokens por requisição (medido: 399 agentes/skills + 244 política), igual em Haiku/Sonnet/Opus 5.5
RECIBO = '\n[Orquestra: prova cU-ht3FXRsbRu0gl11VLpRXlkSwizaNbI3_zqLo4lxU | linhas originais | 24h neste ambiente]\n'


def carregar():
    runs = []
    for d in sorted(glob.glob(str(O / 'runs' / '*'))):
        n = os.path.basename(d)
        if n.startswith('pilot') or n == 'h_T9_on' or not os.path.exists(d + '/meta.json'):
            continue
        subprocess.run(['python3', str(O / 'tools' / 'metrics.py'), d], capture_output=True)
        try:
            m = json.load(open(d + '/metrics.json'))
        except Exception:
            continue
        if not m.get('cost_usd'):
            continue
        m['dir'] = d
        runs.append(m)
    return runs


# Preços oficiais (US$/M) da tabela da skill claude-api (cache de 2026-11-03). A sessão principal grava cache de 1 h
# (2x a entrada); subagentes gravam cache de 5 min (1,25x). Leitura de cache: Opus/Sonnet 0,05x, Haiku 0,1x.
OFICIAL = {
    'claude-opus-5-5': {'in': 4.0, 'write': 8.0, 'read': 0.2, 'out': 20.0},
    'claude-sonnet-5-5': {'in': 2.0, 'write': 4.0, 'read': 0.1, 'out': 10.0},
    'claude-haiku-5-5': {'in': 0.1, 'write': 0.2, 'read': 0.01, 'out': 0.5},
}
CONFERENCIA = {}


def precos(runs):
    """Usa a tabela oficial e confere com o custo que o próprio CLI reporta (erro relativo por uso de modelo)."""
    erros = {}
    for r in runs:
        for mod, u in r['modelUsage'].items():
            p = OFICIAL.get(mod)
            if not p or not u.get('costUSD'):
                continue
            prev = ((u['inputTokens'] or 0) * p['in'] + (u['cacheCreationInputTokens'] or 0) * p['write'] +
                    (u['cacheReadInputTokens'] or 0) * p['read'] + (u['outputTokens'] or 0) * p['out']) / 1e6
            erros.setdefault(mod, []).append((prev / u['costUSD'] - 1, r['id']))
    for mod, es in erros.items():
        fora = [(round(e, 3), i) for e, i in es if abs(e) > 0.01]
        CONFERENCIA[mod] = {'n': len(es), 'dentro_1pct': len(es) - len(fora), 'fora': fora}
    return dict(OFICIAL)


def eventos_compactacao(r):
    """Eventos de teste no contexto principal com a saída original (hook) e o que o plugin faria."""
    dumps = {}
    for f in glob.glob(r['dir'] + '/hook/*.json'):
        try:
            d = json.load(open(f))
            dumps[d.get('tool_use_id')] = d
        except Exception:
            pass
    evs = []
    for b in r['bash']:
        if b['ctx'] != 'main' or b['req_idx'] is None:
            continue
        d = dumps.get(b['tool_use_id'])
        if not d:
            continue
        resp = d['tool_response']
        if resp.get('persistedOutputPath'):
            continue  # Claude Code mostrou só a prévia; o Orquestra não age
        evs.append({'b': b, 'ev': d})
    if not evs:
        return []
    p = subprocess.run(['node', str(O / 'tools' / 'elig.cjs')], input=json.dumps({'eventos': [e['ev'] for e in evs]}),
                       capture_output=True, text=True, check=True)
    res = json.loads(p.stdout)['eventos']
    out = []
    for e, x in zip(evs, res):
        if not x['compacta']:
            continue
        out.append({'req_idx': e['b']['req_idx'], 'orig': e['ev']['tool_response']['stdout'], 'comp': x['texto'] + RECIBO,
                    'visto_compactado': e['b']['compactado_visto'], 'cmd': e['b']['cmd']})
    return out


def contabilidade(r, pr):
    """Economia exata (tokens e US$) da compactação menos o overhead fixo, mantendo o comportamento da rodada."""
    R = r['main_reqs']
    mod = max(r['modelUsage'], key=lambda k: r['modelUsage'][k]['costUSD'] or 0)
    p = pr.get(mod)
    evs = eventos_compactacao(r)
    if evs:
        n = tok.contar([e['orig'] for e in evs] + [e['comp'] for e in evs], 'haiku')
        k = len(evs)
        for i, e in enumerate(evs):
            e['tok_orig'], e['tok_comp'] = n[i], n[k + i]
    eco_tok = eco_usd = 0.0
    for e in evs:
        s = e['tok_orig'] - e['tok_comp']
        depois = max(R - e['req_idx'] - 1, 0)
        eco_tok += s * depois
        if p and depois:
            eco_usd += s * (p['write'] + p['read'] * (depois - 1)) / 1e6
    ov_tok = OVERHEAD * R
    ov_usd = OVERHEAD * (p['write'] + p['read'] * (R - 1)) / 1e6 if p else 0.0
    # Base de comparação: total da rodada SEM plugin (para rodadas on, soma o que foi economizado e tira o overhead)
    if r['cond'] == 'on':
        base_tok = r['tokens_total'] + eco_tok - ov_tok
        base_usd = r['cost_usd'] + eco_usd - ov_usd
    else:
        base_tok, base_usd = r['tokens_total'], r['cost_usd']
    return {'eventos': len(evs), 'tok_poupados_por_req': sum(e['tok_orig'] - e['tok_comp'] for e in evs),
            'eco_tok': eco_tok, 'ov_tok': ov_tok, 'liq_tok': eco_tok - ov_tok, 'liq_tok_pct': 100 * (eco_tok - ov_tok) / base_tok,
            'eco_usd': eco_usd, 'ov_usd': ov_usd, 'liq_usd': eco_usd - ov_usd, 'liq_usd_pct': 100 * (eco_usd - ov_usd) / base_usd,
            'cmds_compactados': [e['cmd'][:80] for e in evs]}


def boot_ratio(a, b, n=4000, seed=7):
    """IC 95% (bootstrap) da razão de médias b/a (on/off)."""
    if len(a) < 2 or len(b) < 2:
        return None
    rnd = random.Random(seed)
    rs = []
    for _ in range(n):
        ma = st.mean(rnd.choice(a) for _ in a)
        mb = st.mean(rnd.choice(b) for _ in b)
        rs.append(mb / ma)
    rs.sort()
    return rs[int(0.025 * n)], rs[int(0.975 * n)]


def sucesso(r):
    v = (r.get('verify') or {}).get('tail', '')
    t = r['task']
    resp = r.get('resposta') or ''
    if t in ('T3_bug', 'T8_melhor_caso'):
        return 'OK' in v.splitlines()[-1] if v.strip() else None
    if t == 'T7_refatorar':
        ls = v.strip().splitlines()
        return len(ls) >= 2 and ls[-2].startswith('OK') and ls[-1].strip() == '0'
    if t in ('T1_testes', 'T9_saida_grande'):
        return '367' in resp
    if t == 'T6_simples':
        return '1.0.134' in resp
    if t == 'T5_busca':
        return 'decodificar' in resp and 'protocolos.py' in resp
    return None


CALIB = json.load(open(O / 'calib.json')) if (O / 'calib.json').exists() else {}


def composicao(r):
    """Fatia do total de tokens de ENTRADA do contexto principal: base fixa x reqs e resultados de cada ferramenta x reqs seguintes."""
    serie = r.get('main_ctx_serie') or []
    tot = sum(serie)
    if not tot:
        return {}
    c = {'base_fixa': (r.get('base_ctx') or 0) * len(serie) / tot}
    for nome, peso in (r.get('peso_bytes_x_reqs') or {}).items():
        bpt = (CALIB.get(nome) or CALIB.get(nome.split('(')[0]) or {}).get('bytes_por_token', 2.2)
        c[nome] = peso / bpt / tot
    c['resto(conversa, raciocínio, lembretes)'] = max(0.0, 1 - sum(c.values()))
    return c


def main():
    runs = carregar()
    pr = precos(runs)
    for r in runs:
        r['acc'] = contabilidade(r, pr)
        r['ok'] = sucesso(r)
        r['comp'] = composicao(r)
    grupos = {}
    for r in runs:
        if r['cond'] not in ('on', 'off'):
            continue  # variantes do plugin (leitor15, roteador) são analisadas por delegacao.py
        grupos.setdefault((r['model'], r['task']), {}).setdefault(r['cond'], []).append(r)
    tabela = []
    for (mod, task), g in sorted(grupos.items()):
        on, off = g.get('on', []), g.get('off', [])
        linha = {'modelo': mod, 'tarefa': task, 'n_on': len(on), 'n_off': len(off)}
        for nome, xs in (('on', on), ('off', off)):
            if xs:
                linha[nome] = {'tokens': st.mean(x['tokens_total'] for x in xs), 'usd': st.mean(x['cost_usd'] for x in xs),
                               'reqs': st.mean(x['main_reqs'] for x in xs), 'sub_reqs': st.mean(x['sub_reqs'] for x in xs),
                               'wall_s': st.mean(x['wall_s'] for x in xs),
                               'ok': [x['ok'] for x in xs], 'leitor': sum(a == 'orquestra:leitor' for x in xs for a in x['agentes']),
                               'agentes': sorted({a for x in xs for a in x['agentes'] if a}),
                               'skills': sorted({s for x in xs for s in x['skills'] if s})}
        if on and off:
            linha['razao_tokens'] = linha['on']['tokens'] / linha['off']['tokens']
            linha['razao_usd'] = linha['on']['usd'] / linha['off']['usd']
            linha['ic_tokens'] = boot_ratio([x['tokens_total'] for x in off], [x['tokens_total'] for x in on])
            linha['ic_usd'] = boot_ratio([x['cost_usd'] for x in off], [x['cost_usd'] for x in on])
        allr = on + off
        linha['contab'] = {'liq_tok_pct_media': st.mean(x['acc']['liq_tok_pct'] for x in allr),
                           'liq_usd_pct_media': st.mean(x['acc']['liq_usd_pct'] for x in allr),
                           'eventos_media': st.mean(x['acc']['eventos'] for x in allr)}
        tabela.append(linha)
    # Formas dos comandos de teste nas tarefas NATURAIS (sem comando imposto)
    def forma(c):
        f = []
        if '|' in c and re.search(r'\|\s*(tail|head|grep)', c):
            f.append('pipe tail/head/grep')
        if re.search(r'>\s*/\S+', c):
            f.append('redireciona p/ arquivo')
        if re.match(r'^\s*(?:[A-Z_]+=\S+\s+)+', c) or re.match(r'^\s*timeout\s', c) or ' timeout ' in c:
            f.append('prefixo env/timeout')
        if re.match(r'^\s*cd\s', c):
            f.append('cd &&')
        if '<<' in c or re.search(r'python3? -(?:\s|c\b)', c):
            f.append('script p/ contar')
        return ' + '.join(f) or 'comando simples'
    formas = {}
    for r in runs:
        if r['task'] not in ('T1_testes', 'T2_verboso', 'T3_bug', 'T7_refatorar'):
            continue
        for b in r['bash']:
            if b['teste']:
                k = (r['model'], forma(b['cmd']), bool(b['elegivel']))
                formas[k] = formas.get(k, 0) + 1
    # Comandos de teste: elegibilidade e compactação
    cmds = {}
    for r in runs:
        for b in r['bash']:
            if not b['teste']:
                continue
            natural = r['task'] in ('T1_testes', 'T2_verboso', 'T3_bug', 'T7_refatorar')
            c = cmds.setdefault((r['model'], r['cond'], 'natural' if natural else 'imposto'), {'n': 0, 'eleg': 0, 'compactado': 0, 'grande': 0})
            c['n'] += 1
            c['eleg'] += bool(b['elegivel'])
            c['compactado'] += bool(b['compactado_visto'])
    json.dump({'precos_por_milhao': pr, 'conferencia_precos': CONFERENCIA, 'tabela': tabela, 'comandos_teste': {'|'.join(k): v for k, v in cmds.items()}, 'formas_teste_natural': {'|'.join(map(str, k)): v for k, v in formas.items()},
               'rodadas': [{k: r.get(k) for k in ('id', 'model', 'cond', 'task', 'tokens_total', 'cost_usd', 'main_reqs', 'sub_reqs',
                                                  'wall_s', 'agentes', 'skills', 'ok', 'acc', 'main_ctx_final', 'num_turns', 'comp',
                                                  'base_ctx', 'tool_result_bytes_main', 'modelUsage')}
                           for r in runs]},
              open(O / 'agregado.json', 'w'), indent=1, ensure_ascii=False, default=str)
    print('rodadas:', len(runs), '| custo total US$ %.2f' % sum(r['cost_usd'] for r in runs))
    print('preços (US$/M, tabela oficial):', json.dumps(pr))
    print('conferência com o custo do CLI:', json.dumps(CONFERENCIA, ensure_ascii=False))
    print()
    print('| modelo | tarefa | n on/off | tokens on | tokens off | on/off tokens (IC95) | US$ on | US$ off | on/off US$ (IC95) | líquido contábil tok | líquido contábil US$ | leitor (on) |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for l in tabela:
        if 'on' not in l or 'off' not in l:
            continue
        ic = l.get('ic_tokens')
        icu = l.get('ic_usd')
        print('| %s | %s | %d/%d | %.0f | %.0f | %.2f (%s) | %.3f | %.3f | %.2f (%s) | %+.2f%% | %+.2f%% | %d |' % (
            l['modelo'], l['tarefa'], l['n_on'], l['n_off'], l['on']['tokens'], l['off']['tokens'], l['razao_tokens'],
            ('%.2f–%.2f' % ic) if ic else '-', l['on']['usd'], l['off']['usd'], l['razao_usd'], ('%.2f–%.2f' % icu) if icu else '-',
            l['contab']['liq_tok_pct_media'], l['contab']['liq_usd_pct_media'], l['on']['leitor']))
    print()
    for l in tabela:
        if 'off' not in l:
            print('só-on:', l['modelo'], l['tarefa'], 'n=%d' % l['n_on'], 'tokens %.0f' % l['on']['tokens'], 'US$ %.3f' % l['on']['usd'],
                  'sub_reqs %.1f' % l['on']['sub_reqs'], 'leitor', l['on']['leitor'], l['on']['agentes'])
    print()
    print('comandos de teste (modelo|cond|tipo de tarefa):')
    for k, v in sorted(cmds.items()):
        print('  ', '|'.join(k), v)
    print('formas dos comandos de teste nas tarefas naturais (modelo, forma, elegível): ')
    for k, v in sorted(formas.items()):
        print('  ', k, v)
    print()
    print('composição média da ENTRADA do contexto principal (por modelo):')
    for mod in sorted({r['model'] for r in runs}):
        rs = [r for r in runs if r['model'] == mod and r.get('comp')]
        cats = sorted({c for r in rs for c in r['comp']})
        print(' ', mod, 'n=%d' % len(rs), ', '.join('%s %.1f%%' % (c, 100 * st.mean(r['comp'].get(c, 0) for r in rs)) for c in cats))
    print()
    tt = [r for r in runs if r['task'] in ('T1_testes', 'T2_verboso', 'T3_bug', 'T7_refatorar', 'T8_melhor_caso', 'T9_saida_grande')]
    if tt:
        print('teto da compactação (fatia das saídas de teste no total de entrada, tarefas com testes): média %.1f%%, máx %.1f%%' % (
            100 * st.mean(r['comp'].get('Bash(teste)', 0) for r in tt), 100 * max(r['comp'].get('Bash(teste)', 0) for r in tt)))
    print('composição do CUSTO (US$) por tipo de token, por modelo principal:')
    for mod in sorted({r['model'] for r in runs}):
        acc = {'leitura_cache': 0.0, 'escrita_cache': 0.0, 'entrada': 0.0, 'saida': 0.0}
        for r in runs:
            if r['model'] != mod:
                continue
            for m, u in r['modelUsage'].items():
                p = pr.get(m)
                if not p:
                    continue
                acc['leitura_cache'] += (u['cacheReadInputTokens'] or 0) * p['read'] / 1e6
                acc['escrita_cache'] += (u['cacheCreationInputTokens'] or 0) * p['write'] / 1e6
                acc['entrada'] += (u['inputTokens'] or 0) * p['in'] / 1e6
                acc['saida'] += (u['outputTokens'] or 0) * p['out'] / 1e6
        t = sum(acc.values()) or 1
        print('  %s: %s' % (mod, ', '.join('%s %.1f%%' % (k, 100 * v / t) for k, v in acc.items())))
    # Sucesso (verificação automática) por grupo
    print('sucesso por modelo/tarefa (on | off; None = sem verificação automática):')
    for l in tabela:
        print('  %s %s on=%s off=%s' % (l['modelo'], l['tarefa'], (l.get('on') or {}).get('ok'), (l.get('off') or {}).get('ok')))
    # Roteamento: custo médio por tarefa e modelo, on+off juntos (o plugin não muda o comportamento nas tarefas naturais)
    rot = {}
    for r in runs:
        if r['cond'] not in ('on', 'off'):
            continue
        rot.setdefault(r['task'], {}).setdefault(r['model'], []).append(r)
    print('roteamento (custo médio US$ e tokens por tarefa, on+off juntos):')
    rot_out = {}
    for t, d in sorted(rot.items()):
        linha = {m: {'n': len(xs), 'usd': st.mean(x['cost_usd'] for x in xs), 'tokens': st.mean(x['tokens_total'] for x in xs),
                     'ok': sum(bool(x['ok']) for x in xs if x['ok'] is not None), 'verificados': sum(x['ok'] is not None for x in xs),
                     'wall_s': st.mean(x['wall_s'] for x in xs)} for m, xs in d.items()}
        rot_out[t] = linha
        print('  %s: %s' % (t, '; '.join('%s n=%d US$ %.3f tok %.0f ok %d/%d %.0fs' % (m, v['n'], v['usd'], v['tokens'], v['ok'], v['verificados'], v['wall_s'])
                                         for m, v in sorted(linha.items()))))
    # Delegação forçada ao leitor (Haiku) contra leitura direta, mesma tarefa
    print('delegação ao leitor (T4_delegado on) contra T4_leitura (on e on+off):')
    deleg = {}
    for mod in sorted({r['model'] for r in runs}):
        dl = [r for r in runs if r['model'] == mod and r['task'] == 'T4_delegado' and r['cond'] == 'on']
        for base_nome, base in (('on', [r for r in runs if r['model'] == mod and r['task'] == 'T4_leitura' and r['cond'] == 'on']),
                                ('on+off', [r for r in runs if r['model'] == mod and r['task'] == 'T4_leitura' and r['cond'] in ('on', 'off')])):
            if len(dl) < 1 or len(base) < 1:
                continue
            ru = st.mean(x['cost_usd'] for x in dl) / st.mean(x['cost_usd'] for x in base)
            rt = st.mean(x['tokens_total'] for x in dl) / st.mean(x['tokens_total'] for x in base)
            ic = boot_ratio([x['cost_usd'] for x in base], [x['cost_usd'] for x in dl])
            ict = boot_ratio([x['tokens_total'] for x in base], [x['tokens_total'] for x in dl])
            sub_haiku = st.mean(sum((u['costUSD'] or 0) for m, u in x['modelUsage'].items() if 'haiku' in m) for x in dl)
            deleg['%s|%s' % (mod, base_nome)] = {'n_deleg': len(dl), 'n_base': len(base), 'usd_deleg': st.mean(x['cost_usd'] for x in dl),
                                                 'usd_base': st.mean(x['cost_usd'] for x in base), 'razao_usd': ru, 'ic_usd': ic,
                                                 'razao_tokens': rt, 'ic_tokens': ict, 'usd_haiku_no_delegado': sub_haiku,
                                                 'leitor_chamadas': [sum(a == 'orquestra:leitor' for a in x['agentes']) for x in dl]}
            print('  %s vs %s: n %d/%d US$ %.3f vs %.3f razão %.2f (%s) | tokens razão %.2f (%s) | Haiku US$ %.4f | leitor %s' % (
                mod, base_nome, len(dl), len(base), deleg['%s|%s' % (mod, base_nome)]['usd_deleg'], deleg['%s|%s' % (mod, base_nome)]['usd_base'],
                ru, ('%.2f–%.2f' % ic) if ic else '-', rt, ('%.2f–%.2f' % ict) if ict else '-', sub_haiku,
                deleg['%s|%s' % (mod, base_nome)]['leitor_chamadas']))
    ag = json.load(open(O / 'agregado.json'))
    ag['roteamento'] = rot_out
    ag['delegacao'] = deleg
    json.dump(ag, open(O / 'agregado.json', 'w'), indent=1, ensure_ascii=False, default=str)
    print('líquido contábil médio (todas as rodadas): tokens %+.2f%%, US$ %+.2f%%' % (
        st.mean(r['acc']['liq_tok_pct'] for r in runs if r['cond'] in ('on', 'off')),
        st.mean(r['acc']['liq_usd_pct'] for r in runs if r['cond'] in ('on', 'off'))))


if __name__ == '__main__':
    main()
