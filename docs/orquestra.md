# Orquestra: muitos agentes com pouco token (plano Max)

Objetivo: gastar o mínimo da cota do Max sem perder qualidade nem nenhuma função, em trabalho real (sites,
aplicações, código, a casa) e com muitos agentes ao mesmo tempo (30–40). O princípio: **o maestro decide, os músicos
leem.** O modelo forte trabalha com contexto pequeno; os modelos baratos absorvem o material bruto e somem, levando o
contexto deles junto.

## 1. O que a medição mostrou (12/12/2026)

Medidor: `python3 ferramentas/medir_tokens.py [transcrição.jsonl | pasta]` (lê as transcrições do Claude Code). O
custo é o equivalente em API que o próprio Claude Code registra; no Max não há cobrança por token, mas é a melhor medida
do peso na cota (o `/usage` mostra a cota de verdade).

| Sessão | Custo equivalente | Releitura do contexto | Saída (com pensamento) | Contexto por chamada |
|---|---|---|---|---|
| Esta (ambiente + PC/Ollama), ~118 chamadas | US$ 12,05 | 29,1 M tokens = 65% | 187 mil = 21% | 1ª 85 mil; mediana 260 mil; máx. 368 mil |
| Edição de vídeo (03/12) | US$ 8,88 | 26,1 M tokens ≈ 74% | 70 mil ≈ 10% | ≈ 240 mil no fim |

1. **O custo está em reler o contexto, não no trabalho.** Toda chamada ao modelo relê o contexto inteiro (do cache,
   mais barato, mas não de graça). Numa sessão de ~118 chamadas com 260 mil de mediana, isso dá 29 milhões de
   tokens. Na sessão de vídeo, uma resposta curta (201 tokens de saída) custou US$ 0,06 porque releu 241 mil tokens.
2. **Cada chamada começa com ~85 mil tokens fixos** (sistema, ferramentas, conectores, skills, CLAUDE.md). Só uns
   12 mil dependem de nós: nomes e instruções dos conectores que não servem para programar (Higgsfield: 228
   ferramentas; Gmail: 31; Drive: 15) e o CLAUDE.md (~3 mil). O resto é da plataforma.
3. **O contexto cresce até 250–370 mil porque a sessão principal faz tudo**: lê saídas longas, acompanha tarefas
   demoradas (18 consultas ao `pc_tarefa` só no benchmark do PC), escreve scripts grandes pela ferramenta (o texto
   enviado também fica no contexto) e recebe resultados de 5–12 KB (`consultar`: 7 KB relidos 89 vezes).
4. **Tudo rodou no Opus, no esforço máximo, sem nenhum subagente.** Três quartos da saída desta sessão foram
   pensamento (141 mil de 187 mil).
5. **Aviso de tarefa em segundo plano acorda a sessão grande**: cada aviso relê o contexto inteiro.
6. **O CLAUDE.md manda ler `docs/estado-atual.md` (74 KB ≈ 21 mil tokens) e o `GRAPH_REPORT.md` (27 KB ≈ 8 mil)
   no começo.** Quem obedece carrega 29 mil tokens que serão relidos em todas as chamadas seguintes.

Estimativa para esta sessão com a Orquestra: o maestro faria ~70 chamadas com ~120 mil de contexto, e o operador
(Sonnet) faria o acompanhamento do PC com ~45 mil. O custo cairia para **cerca de metade**. Meta da fase 1: −40%
medido numa tarefa típica.

## 2. A estrutura

### 2.1 Maestro (a sessão principal)
- Modelo forte (Opus ou Fable), esforço alto; máximo só em decisão difícil.
- **Não lê material bruto.** Logs, saídas longas, varreduras, benchmarks e acompanhamento de tarefas vão para o
  elenco. O maestro planeja, escreve os cartões, confere resultados curtos, revisa diffs e fala com o dono.
- **Orçamento de contexto: até ~120 mil.** Passou disso: compacta com foco ou passa o bastão para uma sessão nova.
- Uma tarefa por sessão; a continuidade vem do bastão (arquivo curto), não da conversa.

### 2.2 Elenco (`.claude/agents/`)
Cada agente tem só as ferramentas de que precisa (menos ferramentas = prompt menor) e, quando não precisa das regras
do projeto, `omitClaudeMd: true`.

| Agente | Modelo | Esforço | Ferramentas | Devolve |
|---|---|---|---|---|
| batedor | haiku | baixo | Read, Grep, Glob | onde está (arquivo:linha) + 10 linhas |
| leitor | haiku | baixo | Read, Grep, Glob, Bash de leitura | resposta a UMA pergunta sobre material longo, ≤ 10 linhas |
| testador | haiku | baixo | Bash, Read | só as falhas (nome + 5 linhas) e as contagens |
| documentador | haiku | baixo | Read, Edit, Write | docs atualizados pelas regras do projeto |
| executor | sonnet | médio | Read, Edit, Write, Bash, Grep, Glob; worktree em paralelo | o que mudou, teste que passou, pendências (≤ 15 linhas) |
| designer | sonnet | médio | executor + Playwright | telas prontas + 1–2 capturas para o maestro |
| pesquisador | sonnet | médio | WebSearch, WebFetch | resumo com fontes, ≤ 20 linhas |
| operador | sonnet | médio | Controle Geral (celular e PC) + Bash | resultado de rotinas longas nos aparelhos |
| revisor | opus | alto | Read, Grep, Glob, Bash (git diff) | problemas do diff contra o critério de aceite |

### 2.3 Cartão de tarefa e retorno curto
- Cartão (≤ 30 linhas): objetivo; arquivos; **critério de aceite** (comando que tem que passar); limites (o que não
  tocar); formato de retorno.
- O agente devolve no máximo 15 linhas. Detalhe longo vai para `.orquestra/relatorios/<tarefa>.md`, e o maestro abre
  só se precisar.

### 2.4 Saídas curtas automáticas
- Hook `PostToolUse` com `updatedToolOutput` (vale para o Bash e para as ferramentas MCP): saída acima de ~8 mil
  caracteres vira começo + fim + linhas de erro; a saída inteira fica em `.orquestra/saidas/` e o modelo recebe o
  caminho. Nada se perde, só sai do contexto.
- `consultar` do celular compacto por padrão (19 KB → ~1 KB), com o detalhe sob pedido.

### 2.5 Contexto fixo mínimo
- CLAUDE.md com até ~60 linhas (regras + índice). As seções longas (celular, PC, Central, PS4, agente de tela,
  publicação) viram skills, que só carregam quando o assunto aparece.
- "Leia primeiro estado-atual.md" vira "busque na memória": índice curto + busca.
- Conectores que não servem para programar ficam desligados nas sessões de código e continuam no chat.

### 2.6 Memória fora do contexto
- `ferramentas/memoria.py buscar "pergunta"`: 5 trechos curtos com o caminho; busca local, sem modelo, custo zero.
  O graphify continua para o código.
- Documentos grandes viram notas pequenas com índice (como `docs/aparelhos/`).
- Bastão: `/bastao` escreve até 20 linhas (feito, decidido, próximo passo). A sessão seguinte recebe isso no início.
  Como cada sessão na nuvem começa do ramo principal, o lugar certo do bastão e da memória é a Central (ferramentas
  `memoria_*` no Controle Geral): assim vale em toda sessão, no chat e no celular.

### 2.7 Painel de combustível
Linha de status com o contexto atual, a cota de 5 h e a semanal (%) e o custo equivalente. Com a cota de 5 h acima
de 70%, o maestro reduz o paralelismo.

## 3. Trinta, quarenta agentes
- **Subagentes**: é o caminho barato. Pelo menos 20 rodam juntos (`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` sobe esse
  teto) e há até 3 níveis de aninhamento. Cada um tem contexto próprio e pequeno e devolve só a conclusão.
- **Equipes de agentes** (experimental, `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`): servem quando os agentes precisam
  conversar entre si. A documentação diz que gastam bem mais tokens. Ficam para casos específicos, com Sonnet.
- **Sessões na nuvem em paralelo** (`create_session`): para trabalho grande e independente, como um site inteiro,
  cada uma no seu ramo. Cada chamada carrega os 85 mil fixos, então só compensam em trabalho grande.
- **Limite real**: a cota de 5 h e a semanal são compartilhadas entre os modelos. Mais agentes aceleram o trabalho,
  mas não aumentam a cota. O que rende mais trabalho por cota é o modelo certo, o contexto pequeno e os scripts.

## 4. n8n, "roteador de LLM" e o Qwen local
- **Roteador (LiteLLM/OpenRouter) no Claude Code: não.** O Max só vale falando direto com a Anthropic; com roteador,
  passa a ser chave de API paga por token. Quem faz a rota é o elenco, com um modelo por papel.
- **n8n**: entra para fluxos repetitivos com serviços externos (publicar site, webhooks, agendas, integrações). O
  Claude chama o fluxo e recebe uma linha, em vez de fazer 15 passos. Ele não reduz tokens sozinho, e as capacidades
  do Controle Geral já fazem esse papel no celular e no PC. Entra na fase 3, quando houver um fluxo concreto.
- **Qwen local (grátis)**: ajudante para resumir ou extrair material que já está no PC, uma tarefa por vez
  (~28 tokens/s). Entra na fase 3, depois de medir a qualidade numa tarefa real.

## 5. Fases (cada uma medida com o medidor)
- **Fase 0 (feita):** medidor e linha de base.
- **Fase 1:** elenco, hook de saídas curtas, CLAUDE.md enxuto com skills, painel de combustível, regras do maestro.
  Meta: contexto mediano do maestro abaixo de 120 mil e −40% de custo equivalente numa tarefa típica.
- **Fase 2:** memória e bastão na Central (valem em toda sessão), `consultar` compacto, conectores por projeto e o
  kit instalável em outros repositórios e no PC.
- **Fase 3:** fábrica de sites e apps (fluxo padrão com testes e capturas), Qwen local e n8n onde houver fluxo
  concreto.

## 6. Como não perder qualidade
- O modelo forte continua decidindo, planejando e revisando. Só saem dele a leitura bruta e o trabalho mecânico.
- Todo cartão tem critério de aceite objetivo (teste, build, captura): nada é aceito pela palavra do agente.
- O revisor (modelo forte) lê o diff antes de juntar.
- Tarefa difícil ou sensível (segurança, arquitetura, bug delicado) fica com o modelo forte do começo ao fim.
