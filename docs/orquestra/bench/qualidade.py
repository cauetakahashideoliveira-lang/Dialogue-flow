#!/usr/bin/env python3
"""Qualidade objetiva das respostas de leitura (T4): citações arquivo:linha válidas e cobertura de pontos-chave."""
import glob
import json
import os
import re

O = os.environ.get('ORQ_BENCH', '/tmp/orq-bench')
BASE = O + '/sb/base'
ARQS = {}
for p in glob.glob(BASE + '/**/*.*', recursive=True):
    if '/.git/' in p or '/node_modules/' in p:
        continue
    ARQS.setdefault(os.path.basename(p), []).append(p)
CIT = re.compile(r'([\w./-]+\.(?:py|js|cjs|ts|sh|md|json|html))[:#L ]+(\d+)(?:\s*[-–]\s*(\d+))?')
# pontos-chave esperados numa boa explicação do canal (T4)
CHAVES = {'websocket': r'websocket|ws://|wss://', 'reconexao': r'reconect|backoff|tentativa|espera', 'ngrok': r'ngrok',
          'central/durable': r'central|durable|painel', 'queda': r'cai|queda|fech|desconect|perd'}


def linhas(p):
    try:
        return sum(1 for _ in open(p, errors='ignore'))
    except Exception:
        return 0


IDENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]{3,}')
IDENT2 = re.compile(r'[A-Za-z_][A-Za-z0-9_]{1,}')
GENERICOS = {'self', 'True', 'False', 'None', 'return', 'import', 'from', 'with', 'linha', 'linhas', 'arquivo', 'json', 'py', 'js', 'cjs', 'md'}


def conteudo(p):
    try:
        return open(p, errors='ignore').read().splitlines()
    except Exception:
        return []


def escolher(arq):
    cands = ARQS.get(os.path.basename(arq), [])
    melhores = [c for c in cands if c.endswith('/' + arq.lstrip('./'))]
    return (melhores or cands)


def avaliar(texto):
    """Citação válida = a linha existe. Citação ancorada = um identificador entre crases na mesma linha da resposta
    aparece no arquivo a até 3 linhas do trecho citado (prova de que a citação aponta para o código certo)."""
    cits = CIT.findall(texto)
    validas = 0
    for arq, l1, l2 in cits:
        cands = escolher(arq)
        if any(int(l1) <= linhas(c) and (not l2 or int(l2) <= linhas(c)) for c in cands):
            validas += 1
    verificaveis = ancoradas = 0
    for linha in texto.splitlines():
        spans = [(m.start(), m.end(), m.group(1)) for m in re.finditer(r'`([^`]+)`', linha)]  # pares de crases da linha
        fim_ant = 0
        for mc in CIT.finditer(linha):
            arq, l1, l2 = mc.group(1), mc.group(2), mc.group(3)
            ids = set()
            for a0, b0, t in spans:  # trechos de código entre a citação anterior e esta (que não sejam citações)
                if a0 >= fim_ant and b0 <= mc.start() and not CIT.search(t):
                    ids.update(i for i in IDENT2.findall(t) if i not in GENERICOS and i not in arq)
            fim_ant = mc.end()
            if not ids:
                continue
            verificaveis += 1
            ok = False
            for c in escolher(arq):
                ls = conteudo(c)
                ini, fim = max(int(l1) - 4, 0), min((int(l2) if l2 else int(l1)) + 3, len(ls))
                janela = '\n'.join(ls[ini:fim])
                if any(re.search(r'(?<![A-Za-z0-9_])' + re.escape(i) + r'(?![A-Za-z0-9_])', janela) for i in ids):
                    ok = True
                    break
            ancoradas += ok
    chaves = sum(bool(re.search(rx, texto, re.I)) for rx in CHAVES.values())
    return {'citacoes': len(cits), 'validas': validas, 'verificaveis': verificaveis, 'ancoradas': ancoradas,
            'pontos_chave': chaves, 'palavras': len(texto.split())}


if __name__ == '__main__':
    res = {}
    for d in sorted(glob.glob(O + '/runs/*T4_*')):
        try:
            m = json.load(open(d + '/metrics.json'))
        except Exception:
            continue
        texto = ''
        for l in open(d + '/stream.jsonl'):
            x = json.loads(l)
            if x.get('type') == 'result':
                texto = x.get('result') or ''
        res[m['id']] = {**avaliar(texto), 'usd': m['cost_usd'], 'agentes': m['agentes'], 'model': m['model'], 'cond': m['cond'], 'task': m['task']}
    json.dump(res, open(O + '/qualidade_T4.json', 'w'), indent=1)
    for k, v in res.items():
        print('%-26s US$%.3f cit=%2d válidas=%2d ancoradas=%2d/%2d chaves=%d/5 palavras=%4d %s' % (k, v['usd'] or 0, v['citacoes'], v['validas'], v['ancoradas'], v['verificaveis'], v['pontos_chave'], v['palavras'], v['agentes']))
