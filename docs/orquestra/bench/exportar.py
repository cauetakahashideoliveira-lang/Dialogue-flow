#!/usr/bin/env python3
"""Copia os dados consolidados para docs/orquestra/dados (sem transcrições nem caminhos do contêiner)."""
import json
import os
import pathlib
import shutil

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))
D = pathlib.Path(__file__).resolve().parent.parent / 'dados'
D.mkdir(parents=True, exist_ok=True)


def ctx_jsonl(f):
    for l in open(f):
        d = json.loads(l)
        if d.get('type') == 'result':
            u = d['usage']
            return u['input_tokens'] + u['cache_creation_input_tokens'] + u['cache_read_input_tokens']


def ctx_json(f):
    u = json.load(open(f))['usage']
    return u['input_tokens'] + u['cache_creation_input_tokens'] + u['cache_read_input_tokens']


ov = {'haiku': {'on': ctx_jsonl(O / 'p_on.jsonl'), 'off': ctx_jsonl(O / 'p_off.jsonl'), 'hooksoff': ctx_jsonl(O / 'p_hooksoff.jsonl')}}
for m in ('sonnet', 'opus'):
    ov[m] = {c: ctx_json(O / ('ov_%s_%s.json' % (m, c))) for c in ('on', 'off', 'hooksoff')}
for m, v in ov.items():
    v['agentes_skills'] = v['hooksoff'] - v['off']
    v['politica'] = v['on'] - v['hooksoff']
    v['total'] = v['on'] - v['off']
json.dump({'descricao': 'Contexto (tokens) de uma sessão trivial: plugin ligado, desligado (enabledPlugins false) e só hooks desligados (ORQUESTRA_OFF=1).',
           'modelos': ov}, open(D / 'overhead.json', 'w'), indent=1)
for nome in ('agregado.json', 'corpus_resultado.json', 'candidato_resultado.json', 'formatos.json', 'formatos_candidato.json',
             'calib.json', 'cenarios.json', 'qualidade_T4.json', 'sessao_atual.json', 'delegacao.json'):
    src = O / nome
    if src.exists():
        txt = src.read_text().replace(str(O), '$ORQ_BENCH')
        (D / nome).write_text(txt)

# Juízes cegos: mapa letra → variante, notas e custo de cada juiz (sem o texto das respostas).
import csv
import re
juizes = []
for d in sorted(O.glob('runs/juiz_*')):
    mapa = json.load(open(d / 'mapa.json'))
    texto, custo = '', None
    for l in open(d / 'stream.jsonl'):
        x = json.loads(l)
        if x.get('type') == 'result':
            texto, custo = x.get('result') or '', x.get('total_cost_usd')
    blocos = re.findall(r'```json\s*(\{.*?\})\s*```', texto, re.S)
    notas = json.loads(blocos[-1]) if blocos else {}
    melhor = (re.findall(r'MELHOR:\s*([A-F])', texto) or [None])[-1]
    juizes.append({'juiz': d.name, 'custo_usd': custo, 'melhor': mapa.get(melhor, {}).get('variante') if melhor else None,
                   'notas': {mapa[k]['variante']: dict(v, rodada=mapa[k]['rodada'], letra=k) for k, v in notas.items() if k in mapa}})
json.dump({'descricao': 'Juiz cego (Opus com Read/Grep/Glob no repositório) dando notas 0–10 a seis respostas anônimas da T4.',
           'juizes': juizes}, open(D / 'juiz.json', 'w'), indent=1, ensure_ascii=False)

# Uma linha por rodada, para planilha.
a = json.load(open(O / 'agregado.json'))
dl = {r['id']: r for r in json.load(open(O / 'delegacao.json'))} if (O / 'delegacao.json').exists() else {}
with open(D / 'rodadas.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['id', 'modelo', 'condicao', 'tarefa', 'ok', 'custo_usd', 'tokens_total', 'reqs_principal', 'reqs_sub', 'segundos',
                'agentes', 'contexto_base', 'liq_contabil_tok_pct', 'liq_contabil_usd_pct', 'cmds_compactados',
                'leitor_chamadas', 'leitor_estouro', 'principal_leu_bytes'])
    for r in a['rodadas']:
        acc = r.get('acc') or {}
        x = dl.get(r['id'], {})
        w.writerow([r['id'], r['model'], r['cond'], r['task'], r.get('ok'), round(r.get('cost_usd') or 0, 6), r.get('tokens_total'),
                    r.get('main_reqs'), r.get('sub_reqs'), r.get('wall_s'), '|'.join(r.get('agentes') or []), r.get('base_ctx'),
                    round(acc.get('liq_tok_pct', 0), 3), round(acc.get('liq_usd_pct', 0), 3), len(acc.get('cmds_compactados') or []),
                    x.get('chamadas_leitor', ''), x.get('estourou_limite', ''),
                    sum((x.get('bytes_lidos_pelo_principal') or {}).values()) if x else ''])
print(sorted(p.name for p in D.iterdir()))
print(json.dumps(ov))
