#!/usr/bin/env python3
"""Detalhe das sessões de leitura: delegou? quantas chamadas ao leitor, quantas estouraram o limite de turnos,
quanto o principal leu sozinho (bytes de Read/Grep/Bash no contexto principal), custo por modelo e se a resposta
final ficou incompleta (o modelo diz que faltou parte ou pede permissão para continuar)."""
import glob
import json
import os
import re
import sys

O = os.environ.get('ORQ_BENCH', '/tmp/orq-bench')
INCOMPLETA = re.compile(r'só deu conta de metade|ficou sem comprova|não consegui|quer que eu (faça|continue|leia)|posso (continuar|ler)', re.I)


def analisar(d):
    rid = os.path.basename(d)
    chamadas, resultados, async_ids = [], {}, set()
    bytes_main = {'Read': 0, 'Grep': 0, 'Bash': 0, 'Glob': 0}
    usos_main = {}
    final = ''
    custo = None
    mu = {}
    for l in open(d + '/stream.jsonl'):
        try:
            x = json.loads(l)
        except Exception:
            continue
        if x.get('type') == 'assistant' and not x.get('parent_tool_use_id'):
            for b in x['message'].get('content', []):
                if b.get('type') == 'tool_use':
                    usos_main[b['id']] = b['name']
                    if b['name'] in ('Task', 'Agent'):
                        chamadas.append(b['id'])
        if x.get('type') == 'user' and not x.get('parent_tool_use_id') and isinstance(x['message'].get('content'), list):
            for b in x['message']['content']:
                if b.get('type') != 'tool_result':
                    continue
                c = b.get('content')
                t = c if isinstance(c, str) else '\n'.join(y.get('text', '') for y in (c or []) if isinstance(y, dict))
                nome = usos_main.get(b.get('tool_use_id'))
                if nome in bytes_main:
                    bytes_main[nome] += len(t.encode())
                if b.get('tool_use_id') in chamadas:
                    resultados[b['tool_use_id']] = t
                    if 'Async agent launched' in t:
                        async_ids.add(b['tool_use_id'])
        if x.get('type') == 'system' and x.get('subtype') == 'task_notification':
            pass
        if x.get('type') == 'result':
            final = x.get('result') or ''
            custo = x.get('total_cost_usd')
            mu = {k: round(v.get('costUSD') or 0, 4) for k, v in (x.get('modelUsage') or {}).items()}
    texto = open(d + '/stream.jsonl').read()
    estouros = len(set(re.findall(r'stopped at its (\d+)-turn limit[^"]{0,80}', texto)))  # aproximação
    lim = texto.count('stopped at its 7-turn limit') + texto.count('stopped at its 15-turn limit')
    return {'id': rid, 'custo': custo, 'chamadas_leitor': len(chamadas), 'async': len(async_ids),
            'estourou_limite': lim > 0, 'bytes_lidos_pelo_principal': bytes_main,
            'incompleta': bool(INCOMPLETA.search(final)), 'palavras': len(final.split()), 'custo_por_modelo': mu}


if __name__ == '__main__':
    pads = sys.argv[1:] or ['*T4_*']
    res = []
    for pad in pads:
        for d in sorted(glob.glob(O + '/runs/' + pad)):
            if os.path.exists(d + '/stream.jsonl'):
                res.append(analisar(d))
    for r in res:
        b = r['bytes_lidos_pelo_principal']
        print('%-28s US$%.3f leitor=%d async=%d estouro=%s incompleta=%s palavras=%4d principal_leu=%6dB (Read %d, Grep %d, Bash %d) %s' % (
            r['id'], r['custo'] or 0, r['chamadas_leitor'], r['async'], 'SIM' if r['estourou_limite'] else 'não',
            'SIM' if r['incompleta'] else 'não', r['palavras'], sum(b.values()), b['Read'], b['Grep'], b['Bash'], r['custo_por_modelo']))
    json.dump(res, open(O + '/delegacao.json', 'w'), indent=1, ensure_ascii=False)
