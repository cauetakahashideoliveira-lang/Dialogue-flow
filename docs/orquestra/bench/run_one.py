#!/usr/bin/env python3
"""Executa UMA sessão aninhada do Claude Code (headless) numa cópia isolada do repositório.

Condições:
  on        plugin Orquestra carregado e ativo (como o usuário usa)
  off       plugin desabilitado por completo (enabledPlugins false) = controle
  hooksoff  plugin carregado, mas ORQUESTRA_OFF=1 (só a lista de agentes/skills)

Grava em runs/<id>/: stream.jsonl (stream-json), stderr.txt, meta.json, diff.patch, hook/*.json
"""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import time

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))
ALLOWED = ['Bash', 'Read', 'Edit', 'Write', 'Glob', 'Grep', 'Task', 'Skill', 'NotebookEdit',
           'ToolSearch', 'TaskCreate', 'TaskUpdate', 'TaskList', 'TaskGet', 'TodoWrite']
# Nada que fale com o usuário, agende coisas, saia para a web ou publique.
DISALLOWED = ['SendUserFile', 'PushNotification', 'CronCreate', 'CronDelete', 'ScheduleWakeup',
              'SendMessage', 'SuggestPluginInstall', 'SuggestSkills', 'ShowOnboardingRolePicker',
              'WebSearch', 'DesignSync', 'SearchMcpRegistry', 'SuggestConnectors', 'ReadNotifications',
              'Workflow', 'Monitor', 'Bash(git push:*)']
# Variantes do plugin (cópias em variantes/, carregadas com --plugin-dir; o plugin instalado fica desligado e intacto)
VARIANTES = {'leitor15': O / 'variantes' / 'leitor15' / 'orquestra',  # leitor com maxTurns 15 (era 7)
             'roteador': O / 'variantes' / 'roteador' / 'orquestra',  # leitor15 + roteador de leitura no UserPromptSubmit
             'roteador_forte': O / 'variantes' / 'roteador_forte' / 'orquestra',  # roteador + guarda PreToolUse (nega leitura extensa no principal)
             'roteador_verifica': O / 'variantes' / 'roteador_verifica' / 'orquestra'}  # roteador forte + pede conferir 3 a 5 afirmações do relatório


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--id', required=True)
    ap.add_argument('--model', required=True)
    ap.add_argument('--cond', choices=['on', 'off', 'hooksoff'] + sorted(VARIANTES), required=True)
    ap.add_argument('--task', required=True)
    ap.add_argument('--max-turns', type=int, default=40)
    ap.add_argument('--budget', type=float, default=3.0)
    ap.add_argument('--keep', action='store_true')
    a = ap.parse_args()

    tarefa = json.load(open(O / 'tools' / 'tasks.json'))[a.task]
    run_dir = O / 'runs' / a.id
    try:
        run_dir.mkdir(parents=True)  # reivindicação atômica: outra fila já pegou esta rodada?
    except FileExistsError:
        print(json.dumps({'id': a.id, 'pulado': 'ja_iniciado'}))
        return
    sb = O / 'sb' / a.id
    if sb.exists():
        shutil.rmtree(sb)
    shutil.copytree(O / 'sb' / 'base', sb, symlinks=True)
    if tarefa.get('setup'):
        subprocess.run(['bash', str(O / 'tools' / 'setups' / (tarefa['setup'] + '.sh')), str(sb)], check=True)

    settings = {'hooks': {'PostToolUse': [{'matcher': 'Bash', 'hooks': [
        {'type': 'command', 'command': 'python3 %s/tools/dump_hook.py %s' % (O, run_dir)}]}]}}
    extra = []
    if a.cond == 'off' or a.cond in VARIANTES:
        settings['enabledPlugins'] = {'orquestra@synced': False}
    if a.cond in VARIANTES:
        extra = ['--plugin-dir', str(VARIANTES[a.cond])]
    env = dict(os.environ)
    if a.cond == 'hooksoff':
        env['ORQUESTRA_OFF'] = '1'

    cmd = ['claude', '-p', tarefa['prompt'], '--model', a.model, '--output-format', 'stream-json', '--verbose',
           '--max-turns', str(a.max_turns), '--max-budget-usd', str(a.budget),
           '--settings', json.dumps(settings), '--allowedTools', *ALLOWED, '--disallowedTools', *DISALLOWED] + extra
    t0 = time.time()
    rc = None
    with open(run_dir / 'stream.jsonl', 'w') as out, open(run_dir / 'stderr.txt', 'w') as err:
        try:
            p = subprocess.run(cmd, cwd=sb, stdin=subprocess.DEVNULL, stdout=out, stderr=err, env=env, timeout=1800)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            rc = 'timeout'
    dur = time.time() - t0
    diff = subprocess.run(['git', 'diff'], cwd=sb, capture_output=True, text=True).stdout
    (run_dir / 'diff.patch').write_text(diff)
    verif = None
    if tarefa.get('verify'):
        v = subprocess.run(['bash', '-c', tarefa['verify']], cwd=sb, capture_output=True, text=True, timeout=600)
        verif = {'rc': v.returncode, 'tail': (v.stdout + v.stderr)[-600:]}
    meta = {'id': a.id, 'model': a.model, 'cond': a.cond, 'task': a.task, 'rc': rc, 'wall_s': round(dur, 1),
            'diff_bytes': len(diff), 'verify': verif}
    json.dump(meta, open(run_dir / 'meta.json', 'w'), indent=1)
    if not a.keep:
        shutil.rmtree(sb)
    print(json.dumps(meta))


if __name__ == '__main__':
    main()
