# Bateria de medição do Orquestra

Scripts usados no relatório [`../relatorio-economia-2026-12-13.md`](../relatorio-economia-2026-12-13.md). Servem para
repetir a medição em qualquer versão do plugin.

## Variáveis

| Variável | Para quê | Padrão |
|---|---|---|
| `ORQ_BENCH` | Pasta de trabalho, com `runs/`, `corpus/`, `sb/` e `synth/` | `/tmp/orq-bench` |
| `ORQ_PLUGIN` | Raiz do plugin instalado (para os `.cjs` chamarem o `reduce.cjs` real) | — |
| `ORQ_CORPUS` | Corpus para o `../prototipo/invariante.cjs` | `$ORQ_BENCH/corpus` |

Copie os scripts para `$ORQ_BENCH/tools/` (o `run_one.py` procura `tools/tasks.json`, `tools/dump_hook.py` e
`tools/setups/`). Antes de rodar, crie a cópia-base do repositório, sem remoto:

```bash
git clone -q <repo> $ORQ_BENCH/sb/base && git -C $ORQ_BENCH/sb/base remote remove origin
```

## Camadas

1. **Overhead fixo.** Rode `claude -p "Responda apenas: ok" --output-format json` em três condições: normal, com
   `--settings '{"enabledPlugins":{"orquestra@synced":false}}'` e com `ORQUESTRA_OFF=1`. Compare
   `input + cache_creation + cache_read`.
2. **Replay do compactador:**
   - `gen_synth.py` cria as suítes sintéticas;
   - `build_corpus.py` roda os comandos (stdout e stderr juntos, como o Bash do Claude Code);
   - `analyze_corpus.py` aplica o `transform` real e conta os tokens exatos (`tok.py`);
   - `formatos.cjs` mede a cobertura de formatos e a elegibilidade;
   - `compara_candidato.py` compara com o protótipo.
3. **A/B com sessões aninhadas:** `batch.py plano.json N` chama `run_one.py` (uma sessão `claude -p` isolada por
   rodada) e `metrics.py`. As tarefas ficam em `tasks.json`; o bug semeado, em `setups/bug.sh`.
4. **Agregação:**
   - `aggregate.py` usa a tabela oficial de preços e confere com o custo que o CLI informa, e calcula: as razões com e
     sem plugin com IC por bootstrap, a contabilidade exata, a composição do gasto, o custo por modelo (roteamento) e
     a delegação ao `leitor`;
   - `calib.py` calcula os bytes por token por ferramenta;
   - `qualidade.py` avalia as citações das respostas de leitura;
   - `cenarios.py` faz a projeção;
   - `sessao_atual.py` faz a conta da sessão real (transcrição em `ORQ_TRANSCRICAO` ou a mais recente de
     `~/.claude/projects/`). Para a soma no ponto em que o Claude Code compacta a conversa e ignora as mensagens
     sintéticas, como o erro de limite da conta;
   - `delegacao.py` mostra, por sessão da T4: chamadas ao leitor, assíncronas, estouro de turnos, resposta incompleta
     e bytes lidos pelo principal;
   - `exportar.py` copia os resultados para `../dados/`, inclusive `juiz.json` e `rodadas.csv`.
5. **Variantes do plugin:** `run_one.py --cond leitor15|roteador|roteador_forte|roteador_verifica` carrega uma
   CÓPIA de `$ORQ_BENCH/variantes/<nome>/orquestra` com `--plugin-dir`, e o plugin instalado fica desligado
   (`enabledPlugins: false`). Para montar uma cópia, copie o plugin, aplique os arquivos de `../prototipo/roteador-v0.4/`
   e acrescente as entradas de hooks do README de lá.
6. **Juiz cego:** `juiz.py --painel N <sementes>`. Um Opus com Read/Grep/Glob numa cópia do repositório dá notas de 0 a
   10 a 6 respostas anônimas. Os painéis estão em `PAINEIS`, e Opus direto e Sonnet direto são as âncoras comuns.
   Cada juiz custa US$ 0,50–0,66.
7. **Depuração:** `dump_pre.py` é um hook `PreToolUse` que grava os payloads sem o `tool_input`. Foi usado para
   descobrir os campos `agent_id` e `agent_type` dos subagentes.

## Lições de operação

- Com subagente assíncrono, o `claude -p` emite 2 eventos `result`: leia o último.
- Não rode mais que 4 sessões em paralelo. Com 12, a janela de 5 horas da conta estourou em 46 minutos.

## Segurança

- As sessões aninhadas rodam sem conectores (não carregam MCP), numa cópia sem remoto git, com `git push`, publicação,
  notificação e agendamento bloqueados, e com `--max-budget-usd` por rodada.
- O `dump_hook.py` só grava o payload do `PostToolUse` para análise; não altera a saída.
- Não rode suítes de testes de repositórios de terceiros sem autorização explícita.
