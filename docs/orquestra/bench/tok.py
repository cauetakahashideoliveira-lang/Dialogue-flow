#!/usr/bin/env python3
"""Conta tokens EXATOS de textos usando o próprio modelo (sem ferramentas, plugin desligado).

tokens(texto) = contexto(prompt + texto) - contexto(prompt + "x")
Cache em tok_cache.json por sha256(modelo + texto).
Uso como módulo: contar(textos, modelo='haiku') -> lista de ints
"""
import concurrent.futures as cf
import os
import hashlib
import json
import pathlib
import subprocess
import tempfile
import threading

O = pathlib.Path(os.environ.get('ORQ_BENCH', '/tmp/orq-bench'))
CACHE = O / 'tok_cache.json'
_lock = threading.Lock()
_cache = json.load(open(CACHE)) if CACHE.exists() else {}
NEUTRO = O / 'neutro'
NEUTRO.mkdir(exist_ok=True)


def _ctx(texto, modelo):
    with tempfile.NamedTemporaryFile('w', delete=False, dir=O, suffix='.txt') as f:
        f.write(texto)
        nome = f.name
    try:
        p = subprocess.run(['claude', '-p', 'Responda apenas: ok', '--model', modelo, '--tools', '', '--output-format', 'json',
                            '--max-turns', '1', '--settings', '{"enabledPlugins":{"orquestra@synced":false}}'],
                           cwd=NEUTRO, stdin=open(nome), capture_output=True, text=True, timeout=300)
        d = json.loads(p.stdout)
        u = d['usage']
        return u['input_tokens'] + u['cache_creation_input_tokens'] + u['cache_read_input_tokens']
    finally:
        pathlib.Path(nome).unlink(missing_ok=True)


def _um(args):
    texto, modelo = args
    k = hashlib.sha256((modelo + '\0' + texto).encode()).hexdigest()
    with _lock:
        if k in _cache:
            return _cache[k]
    v = _ctx(texto, modelo)
    with _lock:
        _cache[k] = v
        json.dump(_cache, open(CACHE, 'w'))
    return v


def contar(textos, modelo='haiku', workers=6):
    base = _um(('x', modelo))
    with cf.ThreadPoolExecutor(workers) as ex:
        vals = list(ex.map(_um, [(t, modelo) for t in textos]))
    return [v - base for v in vals]


if __name__ == '__main__':
    import sys
    modelo = sys.argv[1]
    textos = [open(f).read() for f in sys.argv[2:]]
    for f, n in zip(sys.argv[2:], contar(textos, modelo)):
        print(n, len(open(f).read().encode()), f)
