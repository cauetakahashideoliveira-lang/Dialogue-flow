#!/usr/bin/env python3
"""Replay do compactador do Orquestra sobre o corpus de saídas reais.

Para cada saída calcula o que o MODELO veria:
  sem plugin: saída inteira (<=30.000 caracteres) ou prévia de ~2 KB (acima disso o Claude Code grava em arquivo)
  com plugin: igual, exceto quando o Orquestra compacta (só <=30.000 caracteres, comando elegível, saída 0)
e conta os tokens exatos de cada visão (tok.py, tokenizador compartilhado por Haiku/Sonnet/Opus 5.5).
"""
import os
import glob
import json
import pathlib
import re
import subprocess
import sys

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))
sys.path.insert(0, str(O / 'tools'))
import tok  # noqa: E402

LIMITE = 30000  # caracteres: acima disso o Bash do Claude Code persiste a saída e mostra só a prévia


def previa(saida):
    """Aproxima a prévia que o Claude Code mostra (observada: ~2,2 KB com início e fim)."""
    b = saida.encode()
    ini = b[:1000].decode('utf8', 'ignore')
    fim = b[-1000:].decode('utf8', 'ignore')
    return ('<persisted-output>\nOutput too large (%.1fKB). Full output saved to: /root/.claude/projects/x/y/tool-results/abc.txt\n\n'
            'Preview (start and end):\n%s\n...\n%s\n</persisted-output>' % (len(b) / 1024, ini, fim))


def main():
    itens = [json.load(open(f)) for f in sorted(glob.glob(str(O / 'corpus' / '*.json')))]
    eventos = []
    for it in itens:
        eventos.append({'hook_event_name': 'PostToolUse', 'tool_name': 'Bash', 'tool_input': {'command': it['command']},
                        'tool_response': {'stdout': it['output'], 'stderr': '', 'interrupted': False, 'isImage': False,
                                          'noOutputExpected': False}})
    p = subprocess.run(['node', str(O / 'tools' / 'elig.cjs')], input=json.dumps({'comandos': [i['command'] for i in itens], 'eventos': eventos}),
                       capture_output=True, text=True, check=True)
    r = json.loads(p.stdout)
    linhas = []
    textos = []
    for it, el, ev in zip(itens, r['comandos'], r['eventos']):
        out = it['output']
        grande = len(out) > LIMITE
        falhou = it['exit'] != 0
        sem = previa(out) if grande else out
        compacta = (not grande) and (not falhou) and ev['compacta']
        if compacta:
            com = ev['texto'] + '\n[Orquestra: prova cU-ht3FXRsbRu0gl11VLpRXlkSwizaNbI3_zqLo4lxU | linhas originais | 24h neste ambiente]\n'
        else:
            com = sem
        motivo = ('saida>30k: Claude Code mostra previa' if grande else 'falhou (PostToolUseFailure)' if falhou else
                  'comando nao elegivel' if not el else '<4096 chars' if len(out) < 4096 else
                  'compactado' if compacta else 'formato nao reconhecido/economia<20%')
        linhas.append({'id': it['id'], 'cmd': it['command'], 'exit': it['exit'], 'bytes': len(out.encode()), 'linhas': out.count('\n'),
                       'elegivel': el, 'compacta': compacta, 'motivo': motivo, 'omitidos': ev.get('omitidos') if compacta else 0,
                       'bytes_sem': len(sem.encode()), 'bytes_com': len(com.encode())})
        textos += [sem, com]
    n = tok.contar(textos, 'haiku')
    for i, l in enumerate(linhas):
        l['tok_sem'], l['tok_com'] = n[2 * i], n[2 * i + 1]
        l['reducao_tok_pct'] = round(100 * (1 - l['tok_com'] / l['tok_sem']), 1) if l['tok_sem'] else 0.0
    json.dump(linhas, open(O / 'corpus_resultado.json', 'w'), indent=1, ensure_ascii=False)
    for l in linhas:
        print('%-34s exit=%-4s bytes=%7d eleg=%-5s %-38s tok %6d -> %6d (%5.1f%%)' % (
            l['id'][:34], l['exit'], l['bytes'], l['elegivel'], l['motivo'][:38], l['tok_sem'], l['tok_com'], l['reducao_tok_pct']))


if __name__ == '__main__':
    main()
