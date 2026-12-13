#!/usr/bin/env python3
"""Projeção do efeito líquido do Orquestra em sessões típicas (preços inferidos do CLI; base medida nesta sessão real).

Modelo: contexto na requisição r = BASE + g*r (g = conteúdo novo por requisição: resultados de ferramentas + texto).
Custo por requisição = conteúdo novo * p_write + resto do contexto * p_read + saída * p_out.
Compactação de S tokens na requisição k: economiza S*(R-k) tokens brutos e S*(p_write + p_read*(R-k-1)) em US$.
Overhead do plugin: 643 tokens em toda requisição (lidos do cache) + 1 escrita no início.
"""
import os
import json

P = {'opus': {'write': 8.0, 'read': 0.2, 'out': 20.0}, 'sonnet': {'write': 4.0, 'read': 0.1, 'out': 10.0}}
BASE, BASE_NOVA, OV = 90700, 34033, 643  # base real (1a req desta sessão) e parte não compartilhada (escrita no início)


def sessao(mod, R, g, out_por_req, compactacoes):
    p = P[mod]
    tok = usd = 0.0
    usd += BASE_NOVA * p['write'] / 1e6
    for r in range(R):
        ctx = BASE + g * r
        tok += ctx + out_por_req
        usd += (ctx - g) * p['read'] / 1e6 + g * p['write'] / 1e6 + out_por_req * p['out'] / 1e6
    eco_tok = sum(S * (R - k) for S, k in compactacoes)
    eco_usd = sum(S * (p['write'] + p['read'] * (R - k - 1)) / 1e6 for S, k in compactacoes)
    ov_tok = OV * R
    ov_usd = OV * (p['write'] + p['read'] * (R - 1)) / 1e6
    return {'modelo': mod, 'reqs': R, 'g': g, 'compactacoes': len(compactacoes), 'tokens_sem_plugin': round(tok),
            'usd_sem_plugin': round(usd, 3), 'liquido_tok_pct': round(100 * (eco_tok - ov_tok) / tok, 2),
            'liquido_usd_pct': round(100 * (eco_usd - ov_usd) / usd, 2)}


if __name__ == '__main__':
    S = 8800  # economia típica de uma compactação grande (pytest -v de test_controle_ir: 9.106 -> 342 tokens)
    linhas = []
    for mod in ('opus', 'sonnet'):
        for R, g in ((15, 2500), (60, 2500), (150, 2000)):
            for comp in ([], [(S, R // 3)], [(S, R // 4), (S, R // 2), (S, 3 * R // 4)]):
                linhas.append(sessao(mod, R, g, 600, comp))
    # Para chegar a 50%: quantas compactações de 8.800 tokens seriam precisas numa sessão de 60 reqs?
    for n in (1, 3, 10, 30, 60):
        linhas.append({'meta50': True, **sessao('opus', 60, 2500, 600, [(S, 0)] * n)})
    json.dump(linhas, open(os.environ.get('ORQ_BENCH', '/tmp/orq-bench') + '/cenarios.json', 'w'), indent=1)
    for l in linhas:
        print(l)
