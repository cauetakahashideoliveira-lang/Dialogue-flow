# Convivência entre agentes no PC

Regras para o Claude Code principal, o Claude Fable, o Claude da nuvem (pelo conector) e a fábrica trabalharem no
mesmo PC sem pisar um no outro. O dono do PC está acima de todas elas: se ele abrir um programa, o agente para e solta.

## Quem é dono de quê

| Pasta ou programa | Dono | Os outros |
|---|---|---|
| Blender com janela e o MCP `blender` (porta 9876) | o dono do PC | só leitura pelo MCP; nunca rodar gerador ali |
| `.blend` aberto no Blender do dono | o dono do PC | não tocar no arquivo nem na cena |
| Roblox Studio e o MCP `Roblox_Studio` | quem tem a trava `roblox-studio` | esperar |
| Pasta do jogo (`jogo-oficina`), enquanto não tem Git | um agente por vez, com aviso em `delegacoes\` | ler à vontade; escrever só com a vez |
| `C:\dev\dialogue-flow` | agente do branch em uso | outro branch em outro worktree |
| `C:\dev\roblox` e `C:\dev\roblox-prologo` | agente do worktree | um worktree por tarefa (`claude --worktree <nome>`) |
| `C:\dev\arte-lab` (kit e ids dos assets) | o envio de arte (`subir_kit.py`) | não apagar nem regerar |
| `C:\dev\fable` e `%USERPROFILE%\.claude-fable` | Claude Fable | não mexer |
| `%USERPROFILE%\.claude` | Claude Code principal | não mexer |
| Agente do PC, n8n e tarefas agendadas | o dono do PC | não fechar nem reiniciar; mudança só com backup |

## Um branch por agente

- Nada de push em `main` ou `master`. Cada agente trabalha no próprio branch, abre PR e espera a revisão.
- Dois agentes no mesmo repositório usam worktrees separados. Branch não isola o Studio nem os data stores: tarefas
  simultâneas no Roblox pedem uma janela de Studio e um lugar de teste cada.
- Mudança em `painel/` só entra com aprovação do dono.
- Um escritor por arquivo. Em 06/12, o gerador da maquete foi editado por dois agentes em sequência e sem histórico.

## Travas de recursos exclusivos

As travas ficam em `C:\dev\.travas`, um arquivo por recurso:

| Arquivo | Recurso |
|---|---|
| `blender-gui.lock` | Blender com janela e o MCP do Blender |
| `roblox-studio.lock` | Roblox Studio, o MCP do Studio e o `subir_kit.py` |
| `gpu-render.lock` | render pesado ou vários Blenders ao mesmo tempo (a placa tem 8 GB) |
| `ollama.lock` | modelo local (4,7 GB da placa enquanto carregado) |

Pegar a trava (a criação é atômica: falha se o arquivo já existe; testado no PC em 06/12):

```powershell
New-Item C:\dev\.travas\gpu-render.lock -ItemType File -ErrorAction Stop `
  -Value '{"dono":"fable","desde":"2026-12-06 18:00","ate":"2026-12-06 19:00","motivo":"previas da v005"}'
```

Soltar, sempre, mesmo quando a tarefa falha:

```powershell
Remove-Item C:\dev\.travas\gpu-render.lock
```

Regras:

1. Leia a trava antes de usar o recurso. Se ela existe e o prazo (`ate`) não venceu, espere ou faça outra coisa.
2. Prazo curto: no máximo 2 horas. Para ficar mais, grave um novo `ate`.
3. Trava vencida: confira se o processo do dono da trava ainda roda. Se não roda, apague a trava e anote no resultado.
4. Nunca feche o programa de outro agente ou do dono para liberar um recurso.
5. Depois de usar o modelo local, rode `ollama stop qwen2.5-coder:7b`: ele segura a memória da placa por 30 minutos.

## Passagem de trabalho

- O pedido vai em `delegacoes\pedido_<assunto>.md`: objetivo, arquivos, critério de pronto, o que não tocar e o teto
  de custo.
- O resultado vai em `delegacoes\resultado_<assunto>.json`: sessão, turnos, custo, duração, erro e resposta.
- Quem recebe lê primeiro o `CLAUDE.md` da pasta, depois o pedido. Quem entrega diz o que testou e o que não testou.
- Sessão que caiu por falta de crédito não é retomada: abre-se outra, na assinatura.
- Versão entregue nunca é regravada: a próxima rodada sobe o número da versão.
