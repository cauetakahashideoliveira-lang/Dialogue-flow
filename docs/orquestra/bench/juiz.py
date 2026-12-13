#!/usr/bin/env python3
"""Juiz cego para as respostas da tarefa de leitura (T4): um Opus lê o código e dá notas às respostas anônimas.

Uso: juiz.py [--painel N] <semente> [<semente> ...]  → runs/juiz_<semente>/ (stream.jsonl, mapa.json)
Painel 1 (sementes 1 e 2): respostas diretas, delegadas e roteador. Painel 2 (sementes 3 e 4): roteador forte.
Painel 3 (sementes 5 e 6): roteador com conferência. Opus direto e Sonnet direto são âncoras comuns aos três painéis.
"""
import concurrent.futures as cf
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))
PAINEIS = {  # rótulo → rodada (r1 de cada, sem escolha manual; no painel 2, r1 e r2 do roteador forte no Sonnet)
    1: {
        'Haiku direto': 'h_T4_leitura_on_r1',
        'Sonnet direto': 's_T4_leitura_on_r1',
        'Opus direto': 'o_T4_leitura_on_r1',
        'Sonnet + leitor (Haiku)': 's_T4_delegado_on_r1',
        'Opus + leitor (Haiku)': 'o_T4_delegado_on_r1',
        'Opus + roteador v0.4 (leitor 15 turnos)': 'o_T4_leitura_roteador_r1',
    },
    2: {
        'Sonnet direto': 's_T4_leitura_on_r1',
        'Opus direto': 'o_T4_leitura_on_r1',
        'Sonnet + roteador forte r1': 's_T4_leitura_roteadorforte_r1',
        'Sonnet + roteador forte r2': 's_T4_leitura_roteadorforte_r2',
        'Opus + roteador forte r1': 'o_T4_leitura_roteadorforte_r1',
        'Sonnet + leitor 15 turnos': 's_T4_delegado_leitor15_r1',
    },
    3: {
        'Sonnet direto': 's_T4_leitura_on_r1',
        'Opus direto': 'o_T4_leitura_on_r1',
        'Sonnet + roteador forte r1': 's_T4_leitura_roteadorforte_r1',
        'Sonnet + roteador com conferência r1': 's_T4_leitura_roteadorverifica_r1',
        'Sonnet + roteador com conferência r2': 's_T4_leitura_roteadorverifica_r2',
        'Sonnet + roteador com conferência r3': 's_T4_leitura_roteadorverifica_r3',
    },
}
VARIANTES = PAINEIS[1]
PERGUNTA = json.load(open(O / 'tools' / 'tasks.json'))['T4_leitura']['prompt']


def resposta(rid):
    """Texto do ÚLTIMO evento result: com subagente assíncrono, o `claude -p` emite um result provisório
    ("deleguei, aguardando") antes da resposta final."""
    texto = ''
    for l in open(O / 'runs' / rid / 'stream.jsonl'):
        x = json.loads(l)
        if x.get('type') == 'result':
            texto = x.get('result') or ''
    return texto


def julgar(semente, painel=1):
    rnd = random.Random(semente)
    itens = list(PAINEIS[painel].items())
    rnd.shuffle(itens)
    letras = 'ABCDEF'
    mapa = {letras[i]: {'variante': v, 'rodada': r, 'painel': painel} for i, (v, r) in enumerate(itens)}
    blocos = '\n\n'.join('=== RESPOSTA %s ===\n%s' % (l, resposta(m['rodada'])) for l, m in mapa.items())
    prompt = (
        'Você é um avaliador técnico rigoroso. A pergunta feita a seis assistentes foi:\n\n"%s"\n\n'
        'O repositório está nesta pasta; leia o código (controle_ir/canal.py, painel/src/index.js e o que mais precisar) '
        'para CONFERIR as afirmações. Abaixo estão as seis respostas, anônimas e em ordem aleatória.\n\n%s\n\n'
        'Para cada resposta, confira no código pelo menos 6 afirmações concretas (inclusive citações arquivo:linha) e '
        'anote os erros factuais que encontrar. Depois dê notas de 0 a 10: "correcao" (afirmações certas, citações '
        'apontando para o lugar certo), "completude" (abertura da conexão, queda e reconexão, volta ao ngrok, lado da '
        'Central) e "utilidade" (clareza para quem vai manter o código). Não premie tamanho: uma resposta curta e certa '
        'pode valer mais que uma longa. Não altere nenhum arquivo.\n\n'
        'Termine com um único bloco ```json``` no formato {"A": {"correcao": n, "completude": n, "utilidade": n, '
        '"erros": ["..."]}, "B": {...}, ...} e, depois dele, uma linha "MELHOR: <letra>".' % (PERGUNTA, blocos))
    d = O / 'runs' / ('juiz_%d' % semente)
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    json.dump(mapa, open(d / 'mapa.json', 'w'), indent=1, ensure_ascii=False)
    sb = O / 'sb' / ('juiz_%d' % semente)
    if sb.exists():
        shutil.rmtree(sb)
    shutil.copytree(O / 'sb' / 'base', sb, symlinks=True)
    cmd = ['claude', '-p', prompt, '--model', 'opus', '--output-format', 'stream-json', '--verbose',
           '--max-turns', '60', '--max-budget-usd', '3', '--tools', 'Read,Grep,Glob',
           '--settings', json.dumps({'enabledPlugins': {'orquestra@synced': False}})]
    with open(d / 'stream.jsonl', 'w') as out, open(d / 'stderr.txt', 'w') as err:
        rc = subprocess.run(cmd, cwd=sb, stdout=out, stderr=err, stdin=subprocess.DEVNULL, timeout=1800).returncode
    shutil.rmtree(sb, ignore_errors=True)
    return semente, rc


if __name__ == '__main__':
    args = sys.argv[1:]
    painel = 1
    if args[:1] == ['--painel']:
        painel, args = int(args[1]), args[2:]
    sementes = [int(x) for x in args] or [1, 2]
    with cf.ThreadPoolExecutor(len(sementes)) as ex:
        for s, rc in ex.map(lambda x: julgar(x, painel), sementes):
            print('juiz', s, 'rc', rc)
