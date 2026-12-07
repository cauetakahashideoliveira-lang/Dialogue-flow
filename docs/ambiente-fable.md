# Ambiente do Fable no PC e na nuvem (06/12/2026)

Como o ambiente do Claude Fable foi montado, o que falhou no caminho e como repetir em 15 minutos. O ambiente do Fable
é separado do Claude Code principal: tem pasta de configuração, login, skills e MCPs próprios.

## O que existe hoje

| Onde | O quê |
|---|---|
| `%USERPROFILE%\claude-fable.ps1` | lançador (cópia em `ferramentas/claude-fable.ps1`) |
| Área de Trabalho | atalhos "Claude Fable (assinatura)", "Claude Fable (chave de API)" e "Claude Fable - Blender (jogo)" |
| `%USERPROFILE%\.claude-fable` | configuração do Fable: `CLAUDE.md` global, MCPs `blender` e `Roblox_Studio`, plugin `blender-skills` |
| `C:\dev\fable` | marketplace local das skills, `mcp_teste.py`, backups |
| `C:\dev\.travas` | travas de recursos exclusivos (`LEIA-ME.txt`) |
| Tarefa agendada "n8n - local" | passou a iniciar sem janela; backup em `C:\dev\fable\backup\` |

Nada do Claude Code principal (`%USERPROFILE%\.claude`) foi alterado, e a variável `ANTHROPIC_API_KEY` do Windows
continua como estava.

## Repetir em 15 minutos

1. Copie `ferramentas/claude-fable.ps1` para `%USERPROFILE%`. O arquivo tem BOM e CRLF de propósito: o PowerShell 5.1
   lê `.ps1` sem BOM como ANSI e quebra os acentos.
2. Crie os atalhos (alvo `powershell.exe`, argumentos abaixo, pasta inicial `C:\dev`):
   `-NoExit -ExecutionPolicy Bypass -File "%USERPROFILE%\claude-fable.ps1" -Assinatura`
   Sem `-Assinatura`, a sessão usa a chave de API. Com `-Pasta <caminho>`, abre em outra pasta.
3. Registre os MCPs na config do Fable (PowerShell, com `$env:CLAUDE_CONFIG_DIR = "$env:USERPROFILE\.claude-fable"`):

   ```powershell
   claude mcp add --scope user blender -- uv --directory C:\blender_mcp\mcp run blender-mcp
   claude mcp add --scope user Roblox_Studio -- cmd /c "%LOCALAPPDATA%\Roblox\mcp.bat"
   claude mcp list
   ```

4. Instale as skills de Blender pelo marketplace local (`C:\dev\fable\marketplace`), que contém só a pasta de skills do
   pacote `blender-skills` 1.3.0 (MIT), sem o `.mcp.json` dele:

   ```powershell
   claude plugin marketplace add C:\dev\fable\marketplace
   claude plugin install blender-skills@fable-local --scope user
   ```

5. Abra o atalho "assinatura" e faça `/login` uma vez. O login fica guardado na config do Fable.
6. Confira: `python C:\dev\fable\mcp_teste.py blender` e, com `MCP_ESPERA=8`,
   `python C:\dev\fable\mcp_teste.py Roblox_Studio list_roblox_studios`.

O lançador aceita `-SoMostrar` para mostrar config, cobrança, pasta e comando sem abrir o `claude`.

## O que falhou e por quê

| O que aconteceu | Causa | Saída |
|---|---|---|
| Instalar o pacote `blender-skills` como veio ligaria um servidor MCP de terceiros | o pacote tem um `.mcp.json` na raiz, e plugin registra esse servidor sozinho | marketplace local só com as skills; conferido: 94 skills, 0 servidores |
| `list_roblox_studios` voltou vazio | o servidor do Studio leva alguns segundos para se ligar à janela | esperar 8 s antes da chamada (`MCP_ESPERA`) |
| O hook do godmode "não ligava" no teste | o PowerShell do agente põe um BOM na frente do texto enviado por pipe, e o JSON não abre | passar o JSON por arquivo: `cmd /c "node hook.js < arquivo"` |
| O n8n caiu entre 17:21 e 17:31 | a tarefa abria uma janela do Terminal, minimizada; fechar a janela derruba o serviço | tarefa trocada para `conhost.exe --headless powershell ...`; vale no próximo início |
| `N8n GET /workflows` deu 404 | o ajudante já põe a barra: o certo é `N8n GET workflows` | corrigido no uso |
| `rokit install` falhou na nuvem | o proxy da sessão recusa a API do GitHub para repositórios de fora | baixar os três binários pelos endereços de release, com soma conferida |
| A pasta do jogo não pôde ser ligada pelo Remote Control | apareceu como "não disponível" na lista de pastas; causa não confirmada | o PC foi operado pelo conector Controle Geral |
| `claude auth status` sem a chave mostrou "sem login" | a config principal só tinha a chave de API | `/login` na config do Fable |

## Skills, hooks e MCPs

- O plugin `blender-skills` custa cerca de 4,2 mil tokens por sessão (as descrições das 94 skills).
- As skills dos projetos continuam nos projetos (4 no dialogue-flow, 7 na pasta do jogo, 3 na base Roblox). Nada foi
  duplicado na config do Fable.
- Hooks do dialogue-flow no PC: o `godmode-tracker.js` roda. O `session-start.sh` não faz nada fora da nuvem, porque só
  age com `CLAUDE_CODE_REMOTE=true` (correção da auditoria de 07/12).
- MCP `blender`: 26 ferramentas, 18 só de leitura. Ele fala com o Blender aberto do dono: use só leitura, salvo
  pedido dele. MCP `Roblox_Studio`: 41 ferramentas.
- n8n: 2 fluxos de teste e cerca de 360 MB de memória. Ollama: 54,8 tokens por segundo e 4,7 GB da placa enquanto
  carregado. Nenhum dos dois foi ativado como ferramenta do Fable: não há ganho medido que pague o custo.

## Ambiente da nuvem

A sessão de nuvem precisa de `rojo` 7.7.1, `stylua` 2.6.0 e `lune` 0.11.1 (versões do `rokit.toml` da base Roblox) e
do graphify deste repositório. O script de preparação do ambiente baixa os três binários dos endereços de release,
confere a soma SHA-256 e roda `.claude/hooks/session-start.sh`. Uma falha ali não impede a sessão de começar.

## Custo: chave de API contra assinatura

Preços de tabela em 06/12/2026, em dólares por milhão de tokens:

| Modelo | Entrada | Saída | Leitura de cache | Lote (entrada / saída) |
|---|---|---|---|---|
| Fable 5.2 | 8 | 40 | 0,20 | 4 / 20 |
| Opus 5.5 | 4 | 20 | 0,20 | 2 / 10 |
| Sonnet 5.5 | 2 | 10 | 0,10 | 1 / 5 |
| Haiku 5.5 (até 100 mil tokens de prompt) | 0,10 | 0,50 | 0,01 | 0,05 / 0,25 |

Planos na mesma data: Pro a US$ 20 por mês, Max a US$ 100 (5 vezes o uso do Pro) e Ultra a US$ 200 (10 vezes por
semana). Max e Ultra incluem créditos mensais de API (US$ 100 e US$ 200) que valem para a API, e portanto para a
fábrica, mas não para o Claude Code.

| Medido | Custo a preço de API |
|---|---|
| Este estudo (sessão principal e 5 agentes, até 17h50) | US$ 60,57; sem cache de prompt, US$ 680 |
| Delegação da v005 ao Claude Code local (48 minutos) | US$ 11,33, interrompida por falta de crédito |
| Um dia de fábrica (26/11, Sonnet 5.5) | US$ 12,63 e US$ 13,08 em duas sessões |

Um dia como 06/12 custa cerca de US$ 70 na chave. Dez dias assim por mês passam de US$ 700, contra US$ 100 ou 200 de
plano. Recomendação: sessões e agentes na assinatura; chave de API só para volume em lote, com teto.

Como cortar o gasto na chave:

- **Cache de prompt:** neste estudo ele reduziu o custo em 11 vezes. Mantenha o começo do prompt estável.
- **Lote com 50%:** a fábrica já tem o modo de lote; use-o para tudo o que não precisa de resposta na hora.
- **Modelo menor:** Haiku 5.5 para volume e Sonnet 5.5 para revisão; Fable só onde o julgamento pesa.
- **Teto por tarefa:** a fábrica tem `FABRICA_TETO_USD`; o `delegar.ps1` ainda não tem nenhum.
- **Arquivos menores:** partir o gerador de 186 KB reduz o que cada agente lê.

## Conectores da conta (recomendação; nada foi ativado)

- **Controle Geral:** manter. É o caminho para o celular e o PC.
- **Google Drive:** vale para a cópia fria da pasta do jogo e para mostrar prévias ao sócio.
- **Gmail, Higgsfield e skills de documentos:** só quando houver um uso concreto (por exemplo, o trailer para o sócio).

## Proposta: o jogo no Git (não executada; depende do OK dos donos)

- Destino: o repositório privado `Profissional-Blender`, que está vazio. `git init` na pasta externa, para pegar
  `delegar.ps1`, `delegacoes\` e as três frentes.
- Primeiro passo, sem custo: só texto (scripts, documentos, JSON, skills), cerca de 2 MB.
- Fora do Git: `*.blend1` (166 MB), `__pycache__`, `node_modules`, `externos\` (clone de terceiro; registrar a URL e
  o commit), texturas baixadas (155 MB, voltam por script) e prévias de passes antigos.
- Em LFS, se os donos aprovarem: mestres entregues, exportações e prévias aprovadas (algumas centenas de MB). O LFS
  do GitHub tem cota e pode custar: é decisão dos donos.
- Antes do primeiro envio: cópia fria da pasta inteira para fora do disco C: e nova varredura de segredos.
- Ramos: `main` protegido, um branch por agente, etiqueta por versão entregue (`maquete-v005`).

## Pendências dos donos

1. `/login` na janela do Claude Fable aberta no PC.
2. Salvar a cena aberta do Blender (v004) com outro nome.
3. Decidir: jogo no Git e LFS; assinatura ou chave de API; manter este repositório público.
