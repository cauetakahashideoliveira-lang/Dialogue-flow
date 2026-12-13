# Protótipo do roteador de leitura (v0.4)

Testado na bateria de 13/12/2026 (ver `../../relatorio-economia-2026-12-13.md`, seção 4.9). **Não está no plugin
instalado.** Foi carregado como cópia, com `claude --plugin-dir <cópia>` e o plugin original desligado.

| Arquivo | Evento | O que faz |
|---|---|---|
| `roteador.cjs` | `UserPromptSubmit` | Pergunta de entendimento (≥ 60 caracteres, verbo de leitura, sem verbo de mudança) → injeta `additionalContext` pedindo UMA delegação ao `orquestra:leitor` e liga a rota em `~/.orquestra/rota-<session_id>.json`. Pedido que não é de leitura desliga a rota. |
| `guarda.cjs` | `PreToolUse` (matcher `Read\|Bash`) | Com a rota ligada, nega no contexto PRINCIPAL: `Read` sem `limit` ≤ 120, e `cat`/`nl`/`less`/`more`/`head`/`tail`/`sed -n` de arquivo de código pelo Bash. Chamada de subagente (com `agent_id` no payload) passa. |
| `desliga_rota.cjs` | `SubagentStop` | Desliga a rota quando um subagente termina: o principal volta a ler livremente (para conferir). |
| `roteador-com-conferencia.cjs`, `guarda-com-conferencia.cjs` | idem | Mesma lógica; o texto pede, depois do relatório, para conferir 3 a 5 afirmações com `Read` de até 60 linhas. |
| `testa-roteador.cjs` | — | 12 casos, com `HOME` temporário: `node testa-roteador.cjs`. |

## Entradas no `hooks/hooks.json`

Somam-se às do 0.3.3. O `agents/leitor.md` muda `maxTurns: 7` para `maxTurns: 15`.

```json
"UserPromptSubmit": [{ "hooks": [{ "type": "command", "command": "node",
  "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/roteador.cjs"], "timeout": 5 }] }],
"PreToolUse": [{ "matcher": "Read|Bash", "hooks": [{ "type": "command", "command": "node",
  "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/guarda.cjs"], "timeout": 5 }] }],
"SubagentStop": [ /* a entrada da telemetria fica */ { "hooks": [{ "type": "command", "command": "node",
  "args": ["${CLAUDE_PLUGIN_ROOT}/scripts/desliga_rota.cjs"], "timeout": 5 }] }]
```

## Pendências antes de ir para o plugin

- Apagar `rota-<sid>.json` no `SessionEnd`. Hoje fica um arquivo por sessão.
- O guarda é contornável por leitura em fatias de 120 linhas. O Opus fez isso numa rodada, lendo 25 KB.
- As regex de leitura e de mudança são só em português. Inglês e pedidos mistos ficam de fora.
- Medir também com o leitor em Sonnet (`model: sonnet` no `leitor.md`): no juiz cego, a perda de qualidade veio do
  relatório do Haiku.
