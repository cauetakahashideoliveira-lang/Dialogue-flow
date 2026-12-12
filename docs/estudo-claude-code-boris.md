# Claude Code em 30 minutos: o vídeo inteiro (Boris Cherny, criador do Claude Code)

**Vídeo:** "Mastering Claude Code in 30 minutes", palestra de Boris Cherny (Member of Technical Staff da Anthropic e criador do Claude Code) na conferência Code w/ Claude, em maio de 2025. Duração: 28:07.
**Original:** https://www.youtube.com/watch?v=6eBSHbLKuN0 · **Legendado em português:** https://www.youtube.com/watch?v=IZ2EJhG3hwE · **Dublado:** https://www.youtube.com/watch?v=Vxteckwl9ww
**Como foi visto:** arquivo original inteiro, com a fala transcrita (5.604 palavras) e 304 quadros lidos, incluindo os 29 slides que aparecem na gravação.

## A mensagem em uma frase

Trate o Claude Code como um engenheiro novo no time: comece fazendo perguntas, peça um plano antes do código, dê a ele as ferramentas do time e um jeito de conferir o próprio trabalho, e guarde o contexto num CLAUDE.md curto e compartilhado.

## As 7 dicas oficiais (texto dos slides)

| # | Slide (original) | Em português |
|---|---|---|
| 1 | use codebase Q&A as a way to dip your feet into Claude Code | Comece fazendo perguntas sobre o código para pegar o jeito. |
| 2 | practice prompting, and start to understand what Claude Code "gets" immediately vs. what needs more specific instructions | Pratique os pedidos e aprenda o que ele entende de primeira e o que precisa de instrução mais específica. |
| 3 | teach Claude to use your tools | Ensine o Claude a usar as suas ferramentas. |
| 4 | tailor the workflow to the task | Escolha o fluxo de trabalho conforme a tarefa. |
| 5 | the more context you give Claude, the smarter it will be | Quanto mais contexto, mais inteligente ele fica. |
| 6 | take time to tune context. Is it for you or your team? Do you want to add it automatically or lazily? | Tire um tempo para afinar o contexto: é para você ou para o time? Entra sempre ou só quando precisar? |
| 7 | configure CLAUDE.md, MCP servers, permissions, and slash commands for your team, and check them into git | Configure CLAUDE.md, servidores MCP, permissões e comandos para o time, e ponha tudo no git. |

## Mapa do vídeo

| Minuto | Parte |
|---|---|
| 00:00 | Abertura e instalação |
| 01:25 | O que é o Claude Code |
| 03:09 | Prepare o ambiente |
| 04:13 | Parte 1: perguntas sobre o código (dicas 1 e 2 às 07:20) |
| 07:52 | Parte 2: editando código (dicas 3 e 4 às 12:06) |
| 12:16 | Parte 3: dar contexto (dicas 5 e 6 às 15:12) |
| 15:39 | Parte 4: trabalhar em time (dica 7 às 18:03) |
| 18:19 | Interlúdio: atalhos de teclado |
| 20:51 | Parte 5: programar o Claude (SDK) |
| 23:03 | Interlúdio: vários Claudes em paralelo |
| 24:00 | Perguntas da plateia |
| 27:33 | Encerramento |

## 1. Abertura (00:00)

- Slide: "Mastering Claude Code in 30 minutes. Boris Cherny, Member of Technical Staff, Anthropic."
- Ele pergunta quem já usou, e quase todos levantam a mão. Para os outros, o slide diz: "Follow along: `npm install -g @anthropic-ai/claude-code`" (basta ter Node.js).
- Ele promete uma palestra prática, sem história nem teoria.

## 2. O que é o Claude Code (01:25)

Slide "Claude Code is a new kind of AI assistant":

1. Roda no terminal; não é uma IDE.
2. Funciona com todas as ferramentas.
3. Encaixa em qualquer fluxo de trabalho existente.
4. É de uso geral e serve para quase tudo.
5. Pode ser modificado à vontade ("infinitely hackable").

O que ele disse:

- As gerações anteriores de assistentes completavam uma linha, ou algumas linhas, por vez. O Claude Code é agêntico: constrói funcionalidades, escreve funções e arquivos inteiros e corrige bugs inteiros.
- Não exige trocar de fluxo. Funciona com VS Code, Xcode e JetBrains, em qualquer terminal, na própria máquina, por SSH ou dentro do tmux. Há gente na Anthropic que não larga a própria IDE por nada e usa o Claude Code junto.
- Por ser de uso geral, quem abre o Claude Code pela primeira vez vê só uma caixa de texto e não sabe o que digitar. "É uma ferramenta poderosa. Justamente por fazer tanta coisa, não te empurramos para um fluxo específico: você deve poder usar como quiser."

## 3. Prepare o ambiente (03:09)

Slide "Optimize your setup":

| Comando | Para quê |
|---|---|
| `/terminal-setup` | Shift+Enter passa a quebrar linha, sem barra invertida |
| `/theme` | Tema claro, escuro ou para daltônicos |
| `/install-github-app` | Permite marcar @claude em qualquer issue ou pull request do GitHub (o app foi lançado naquele dia) |
| `/allowed-tools` | Libera ferramentas para você não ser perguntado toda hora. Ele mesmo diz: "o que me perguntam muito, eu libero". |
| `/config` | Liga as notificações |
| Ditado do macOS | Ajustes → Acessibilidade → Ditado |

Sobre o ditado, ele disse: "Muitos dos meus prompts eu não digito. Aperto a tecla de ditado duas vezes e falo. Ajuda muito ter prompts específicos. Você fala com o Claude Code como falaria com outro engenheiro."

## 4. Parte 1: perguntas sobre o código (04:13)

Título da seção: "Getting your feet wet: Codebase Q&A" ("molhando os pés").

Slide "Use Claude Code to answer questions about your codebase":

1. É o jeito mais fácil de quem está começando.
2. Não exige configuração.
3. Seus dados ficam na sua máquina.

O que ele disse:

- É assim que a Anthropic forma quem acabou de entrar. No primeiro dia, a pessoa instala o Claude Code e já começa a fazer perguntas sobre o código. O onboarding técnico caiu de 2 a 3 semanas para 2 a 3 dias.
- Não há indexação nem banco remoto. O código não sai da máquina e não é usado para treinar modelos, então não há nada para esperar: abriu, usou.
- O Claude não faz só busca de texto. Ele vai um nível mais fundo, procura exemplos de como a classe é criada e usada, e responde melhor que uma wiki ou um Ctrl+F.
- O Claude também responde pelo histórico do git. Para uma pergunta como "por que esta função tem 15 argumentos com nomes estranhos?", ele descobre quem introduziu cada argumento, em que situação e quais issues os commits citam, e resume. Basta dizer "look through git history". "Isso não está no system prompt. Ele sabe porque o modelo é ótimo: mande usar git e ele sabe usar git."
- Ele também lê issues do GitHub, buscando na web.
- Toda segunda-feira, na reunião semanal, ele pergunta "what did I ship this week". O Claude lê o log, sabe qual é o usuário dele e monta o resumo, que ele cola no documento da reunião.

Prompts de exemplo (slide):

| Prompt | O que pede |
|---|---|
| `How is @RoutingController.py used?` | Como esse arquivo é usado |
| `How do I make a new @app/services/ValidationTemplateFactory?` | Como criar um novo objeto desse tipo |
| `Why does recoverFromException take so many arguments? Look through git history to answer` | Por que a função tem tantos argumentos, com a resposta tirada do histórico do git |
| `Why did we fix issue #18363 by adding the if/else in @src/login.ts API?` | Por que a issue foi corrigida daquele jeito |
| `In which version did we release the new @api/ext/PreHooks.php API?` | Em que versão a API saiu |
| `Look at PR #9383, then carefully verify which app versions were impacted` | Quais versões o PR afetou, conferidas com cuidado |
| `What did I ship last week?` | O que você entregou na semana passada |

Ele explicou as dicas 1 e 2 (07:20) assim:

- Para quem nunca usou, ou para treinar um time, comece pelas perguntas. Não comece por ferramentas sofisticadas nem editando código.
- As perguntas ensinam a pedir e mostram o limite do Claude: o que sai de primeira, o que precisa de duas ou três tentativas e o que pede conversa passo a passo.

## 5. Parte 2: editando código (07:52)

Título da seção: "You are no longer a padawan: Editing code" ("você não é mais aprendiz").

Slide "Use tools to get things done":

- O Claude Code vem com cerca de uma dúzia de ferramentas, e são elas que o tornam tão poderoso.
- Ferramentas embutidas: bash, busca de arquivos, listagem de arquivos, leitura e escrita de arquivos, busca e leitura na web, lista de tarefas (TODOs) e subagentes.
- Captura de tela: uma refatoração no próprio claude-cli. O Claude roda `npm run lint` e `npm run typecheck`, responde "Excellent! Everything passes" e resume as mudanças.

O que ele disse:

- "Dê ferramentas a um modelo agêntico e é mágico: ele descobre como usá-las."
- O conjunto é pequeno: editar arquivos, rodar comandos e buscar arquivos. O Claude encadeia essas ferramentas para explorar o código, levantar ideias e editar.
- Não é preciso dizer qual ferramenta usar. Basta dizer o que você quer.

Slide "Steer Claude to use tools your way" (guie o Claude):

| Prompt | Para quê |
|---|---|
| `Propose a few fixes for issue #8732, then implement the one I pick` | Propor algumas correções e implementar a que você escolher |
| `Identify edge cases that are not covered in @app/tests/signupTest.ts, then update the tests to cover these. think hard` | Achar os casos-limite sem teste e cobri-los, pensando mais |
| `commit, push, pr` | Commit, push e pull request de uma vez |
| `Use 3 parallel agents to brainstorm ideas for how to clean up @services/aggregator/feed_service.cpp` | Pôr três agentes em paralelo levantando ideias de limpeza |

O que ele disse:

- Antes de deixar o Claude escrever, peça que ele pense ou faça um plano; Boris recomenda muito. Quem pede de cara uma funcionalidade de 3.000 linhas às vezes recebe o certo na primeira, mas às vezes recebe algo que não tem nada a ver com o que queria.
- O jeito mais fácil de chegar ao resultado é pedir: "levante ideias, faça um plano, me mostre e peça aprovação antes de escrever código". Não precisa de plan mode nem de ferramenta especial. Basta dizer "Before you write code, make a plan."
- "commit, push, pr" é a fórmula que ele mais usa. O Claude cria o branch, faz o commit, dá push e abre o PR no GitHub. Ele lê o git log por conta própria para copiar o formato de commit do projeto. "Não pusemos isso no system prompt. Ele simplesmente sabe."

Slide "Plug in your team's tools" (ligue as ferramentas do time):

- Para uma ferramenta de linha de comando (o "barley" é inventado): `Use the barley CLI to check for error logs in the last training run. Use -h to check how to use it.`
- Para um servidor MCP, primeiro `claude mcp add barley_server -- node myserver`, depois `Use the barley MCP server to check for error logs in the last training run`.

O que ele disse:

- É aqui que o Claude Code começa a brilhar.
- Mande o Claude usar `--help` para aprender a ferramenta. Se você usa muito, ponha a instrução no CLAUDE.md para ele lembrar entre sessões. Esse é o padrão na Anthropic e nos clientes.
- Num código novo, dê ao Claude todas as ferramentas que o time já usa, e ele as usa por você.

Fluxos de trabalho comuns (perto de 11:30). O slide não aparece na gravação, porque a câmera ficou no palestrante. Pela fala, os fluxos são:

1. Explorar, planejar e pedir confirmação antes de codar.
2. Dar ao Claude um jeito de conferir o próprio trabalho, com testes unitários. Aí ele itera sozinho.
3. Dar ao Claude um jeito de conferir o próprio trabalho, com capturas de tela (Puppeteer, simulador do iOS). Aí ele itera sozinho.

No guia de boas práticas que o próprio Boris publicou em abril de 2025, os três fluxos são "explorar, planejar, codar, commit", "escrever os testes, codar até passar, commit" e "codar, tirar print, iterar".

Ele disse ainda: "Se você der um mock e pedir a interface web, fica bem bom. Se deixar iterar duas ou três vezes, quase sempre fica quase perfeito. O truque é dar uma ferramenta de retorno para ele conferir o trabalho. Seja qual for o seu domínio (teste unitário, teste de integração, print de app ou de site), dê um jeito de ele ver o resultado."

Dicas 3 e 4 (12:06): ensine suas ferramentas e escolha o fluxo. As opções são deixar o Claude codar direto, pedir que ele levante ideias e planeje, ou fazê-lo iterar contra uma verificação.

## 6. Parte 3: dar contexto (12:16)

Título da seção: "Down the rabbit hole: Give Claude context".

Slide "More context = better performance":

- O Claude rende mais com mais contexto.
- Há várias formas de dar contexto: CLAUDE.md, comandos de barra, @arquivo e, "em breve", recursos de MCP.

Ele disse que todo engenheiro tem na cabeça muito contexto sobre os sistemas e o histórico deles. Quanto mais disso o Claude tiver, melhores serão as decisões.

Slide "Give Claude more context". O que está nesses arquivos entra sozinho em toda sessão: comandos comuns, arquivos e convenções de estilo.

| Arquivo | Alcance |
|---|---|
| `/<raiz corporativa>/CLAUDE.md` | Todos os projetos (definido pela empresa) |
| `~/.claude/CLAUDE.md` | Todos os seus projetos |
| `CLAUDE.md` na raiz do projeto | Vai para o git, e o time todo usa |
| `CLAUDE.local.md` | Fica fora do git (só você) |
| Atalho | Digite `#` |

O que ele disse:

- O CLAUDE.md da raiz é lido no começo de toda sessão. Na prática, o primeiro turno do usuário já inclui o arquivo.
- O que colocar: comandos bash comuns, ferramentas MCP comuns, decisões de arquitetura e arquivos importantes, ou seja, "tudo que você precisaria saber para trabalhar nesse código". O CLAUDE.md da equipe dele tem os comandos comuns, um guia de estilo e alguns arquivos centrais.
- **"Mantenha curto. Se ficar longo, gasta contexto e geralmente não ajuda."**
- Um CLAUDE.md numa subpasta só entra quando o Claude trabalha naquela pasta.
- Uma empresa pode manter um CLAUDE.md corporativo, que vale para todos os funcionários.

Slide "Pull in context on demand" (contexto sob demanda):

| Arquivo | Como chamar |
|---|---|
| `~/.claude/commands/foo.md` | `/user:foo` |
| `.claude/commands/foo.md` (no projeto) | `/project:foo` |
| Pasta `a/` | `@a` |
| `a/commands/foo.md` | `/project:a:foo` |
| `a/CLAUDE.md` | Entra sozinho quando precisa |
| `a/foo.py` | `@a/foo.py` |

A árvore mostrada no slide tem `.claude/commands/` com `create-release-pr.md`, `fix-github-issue.md`, `get-feedback.md`, `label-github-issues.md` e `lint.md`, mais `settings.json` e `settings.local.json`.

O que ele disse:

- "Tive muita dificuldade de montar este slide, só para mostrar quantas formas existem."
- Os comandos de barra são arquivos em `.claude/commands`, na sua pasta pessoal ou no projeto. Exemplo real: no repositório do Claude Code, as issues são rotuladas pelo comando `label-github-issues`, que uma GitHub Action roda sozinha. "Os humanos não precisam fazer isso."
- Use @ para puxar arquivos.
- **Vale tirar um tempo para afinar o contexto.** Passe o texto por um melhorador de prompt e decida para quem ele é, se entra sempre ou sob demanda, e se é do time ou preferência sua. "Feito direito, melhora o desempenho dramaticamente."

Dicas 5 e 6 (15:12).

## 7. Parte 4: trabalhar em time (15:39)

Título da seção: "Scaling up: Work with your team".

Slide "Share permissions, memory, and MCP servers with your team":

- A hierarquia vai da política da empresa para o global (só você), daí para o projeto no git e, por fim, para o projeto só seu.
- "Build once, use everywhere": faça uma vez, use em todo lugar.

Slide "Share with your team" (onde fica cada coisa):

| | Política da empresa | Global (só eu) | Projeto (time) | Projeto (só eu) |
|---|---|---|---|---|
| Memória | `/Library/Application Support/ClaudeCode/CLAUDE.md` | `~/.claude/CLAUDE.md` | `CLAUDE.md` | `CLAUDE.local.md` |
| Comandos | — | `~/.claude/commands/` | `.claude/commands/` | — |
| Permissões | `/Library/Application Support/ClaudeCode/policies.json` | `~/.claude/settings.json` | `.claude/settings.json` | `.claude/settings.local.json` |
| Servidores MCP | — | `claude mcp` | `.mcp.json` | `claude mcp` |

O que ele disse:

- Tudo funciona nessa hierarquia, não só o CLAUDE.md:
  - "Projeto" é o repositório git; a configuração pode ir para o git ou ficar só com você.
  - "Global" vale para todos os seus projetos.
  - A política da empresa é uma configuração global que ela distribui para todos os funcionários.
- As permissões servem para liberar. Um comando que todos usam, como o de testes, fica aprovado automaticamente para todo mundo se for posto na política da empresa.
- Servem também para bloquear. Uma URL que nunca deve ser acessada, posta ali, fica proibida, e o funcionário não consegue desfazer. Assim a política tanto destrava as pessoas quanto protege o código.
- Com um `.mcp.json` no repositório, quem abrir o Claude Code ali é convidado a instalar os servidores MCP.
- "É uma matriz insana, porque engenheiros trabalham de jeitos muito diferentes e cada empresa é de um jeito."
- Se você não sabe por onde começar, comece pelo contexto de projeto compartilhado. Você escreve uma vez e o time inteiro ganha, como num efeito de rede.

Tela do `/memory` (17:18):

- Mostra todos os arquivos de memória carregados: o da empresa, o seu, o do projeto e um aninhado (`vendor/CLAUDE.md`).
- Deixa escolher qual arquivo editar: a memória do projeto, a memória local do projeto, a memória do usuário ou uma opção interna da Anthropic ("[ANT-ONLY] Ultra memory").
- Quando você usa `#` para memorizar, escolhe em qual arquivo a anotação entra.

Exemplo real:

- O repositório "apps" da Anthropic, que guarda todo o código web e de apps, tem um servidor MCP do Puppeteer com o `.mcp.json` no git.
- Por isso, qualquer engenheiro ali roda testes de ponta a ponta, tira prints automaticamente e itera, sem instalar nada.

Dica 7 (18:03).

## 8. Interlúdio: atalhos (18:19)

Ele abriu assim: "Construir para terminal é muito difícil e muito divertido. É como redescobrir uma linguagem de design. O terminal é minimalista, então os atalhos são difíceis de descobrir."

| # | Atalho | O que faz e como ele usa |
|---|---|---|
| 1 | Shift+Tab | Aceita as edições automaticamente; comandos bash continuam pedindo aprovação, e dá para pedir que ele desfaça depois. Boris usa quando o Claude está no caminho certo ou iterando em testes. |
| 2 | `#` | Cria uma memória, por exemplo quando o Claude usa uma ferramenta do jeito errado. A memória vai para o CLAUDE.md. |
| 3 | `!` | Modo bash: roda o comando na sua máquina e a saída entra no contexto. Serve para comandos longos ou cujo resultado você quer que o Claude veja. |
| 4 | `@` | Põe um arquivo ou pasta no contexto. |
| 5 | Esc | Para o que o Claude estiver fazendo, sempre com segurança e sem corromper a sessão. Exemplo de Boris: das 20 linhas propostas, 19 estão perfeitas. Ele aperta Esc, diz o que mudar na linha errada e pede para refazer. |
| 6 | Esc duas vezes | Volta no histórico. Para retomar uma sessão encerrada, use `--resume` ou `--continue`. |
| 7 | Ctrl+R | Mostra a saída completa, a mesma que o Claude vê no contexto. |
| 8 | `/vibe` | Ele pulou este item sem explicar. No fim, alguém da plateia cobrou, e ele só respondeu "pulei". |

## 9. Parte 5: programar o Claude (20:51)

Título da seção: "Leveling up: Scripting Claude".

Slide "Claude Code SDK":

- Acesso programático e de baixo nível ao Claude Code.
- É útil em CI, em contextos sem interação humana e em automação, e serve de peça para apps interativos.
- Na época, só funcionava pela linha de comando; os SDKs de TypeScript e Python vinham "em breve".
- Exemplo:

  ```bash
  claude -p "what did i do this week?" --allowedTools "Bash(git log:*)" --output-format json
  ```

- Diagrama: seu app agêntico usa o Claude Code SDK, que chama a API da Anthropic, do Bedrock ou do Vertex, que chama os modelos Claude.

O que ele disse:

- O SDK é a opção `-p`, a mesma que o próprio Claude Code usa por dentro.
- Você passa o prompt, as ferramentas permitidas (inclusive comandos bash específicos) e o formato da saída, que pode ser JSON ou JSON em fluxo contínuo.
- A Anthropic usa isso o tempo todo: em CI, na resposta a incidentes e em pipelines. "Pense nele como um utilitário Unix: você dá um prompt e ele devolve JSON."

Slide "Use the SDK as a unix utility: pipe in, pipe out":

```bash
git status | claude -p "what are my changes?" --output-format=json | jq '.result'
```

A resposta começa com "Your changes are…".

O que ele disse:

- "É um utilitário Unix superinteligente. As combinações são infinitas, e mal arranhamos a superfície."
- Um exemplo é ler um log gigante de um bucket do GCP e pedir ao Claude que ache o que é interessante nele.
- Outro é puxar dados pelo CLI do Sentry e mandar o Claude agir sobre eles.

## 10. Interlúdio: vários Claudes em paralelo (23:03)

Slide "Interlude: Multi-claude":

1. Vários checkouts do repositório, cada um numa aba do terminal.
2. Um checkout com git worktrees.
3. SSH com tmux.
4. GitHub Actions disparando trabalhos em paralelo.

O que ele disse:

- "Eu sou um usuário comum: normalmente uso um Claude por vez, talvez com algumas abas para repositórios diferentes."
- Os usuários avançados, dentro e fora da Anthropic, têm sessões SSH e túneis tmux para as sessões do Claude.
- Eles mantêm vários checkouts do mesmo repositório para rodar vários Claudes ao mesmo tempo, ou usam worktrees para isolar os trabalhos.
- "Você pode rodar quantas sessões quiser, e dá para fazer muita coisa em paralelo."

## 11. Perguntas da plateia (24:00)

1. **Qual foi a parte mais difícil de construir?**
   - Tornar os comandos bash seguros. O bash é perigoso e muda o estado do sistema de formas inesperadas.
   - Mas aprovar cada comando à mão mata a produtividade, e nem todo mundo roda o código dentro de Docker.
   - A solução tem três partes: comandos marcados como somente leitura; análise estática para saber quais comandos podem ser combinados com segurança; e permissões em camadas, com listas de liberados e de bloqueados em vários níveis.
2. **Ele entende imagens?**
   - Sim, totalmente, desde o começo. Só é difícil de descobrir porque roda num terminal.
   - Dá para arrastar a imagem, passar o caminho do arquivo ou colar.
   - Boris arrasta o mock, manda implementar e dá ao Claude um servidor Puppeteer para iterar contra o mock. "Totalmente automático."
3. **Por que linha de comando, e não uma IDE?**
   - Primeiro, na Anthropic cada um usa uma IDE (VS Code, Zed, Xcode, Vim, Emacs), e o terminal é o denominador comum.
   - Segundo, eles veem de perto a velocidade com que o modelo melhora: "há uma boa chance de que, até o fim do ano, as pessoas não usem mais IDEs" (dito em maio de 2025).
   - Por isso evitam investir demais em interface, que pode virar trabalho inútil logo.
4. **Vocês usam o Claude Code para machine learning?**
   - Muito. Cerca de 80% das pessoas técnicas da Anthropic usam o Claude Code todo dia, inclusive os pesquisadores.
   - Os pesquisadores editam e rodam notebooks com a ferramenta de notebook.

Encerramento (27:33): "We hope you enjoyed this session! Please let us know your thoughts.", com um QR code para a avaliação.

## 12. O método de prompt que sai do vídeo

1. Fale como falaria com um colega engenheiro, de preferência por voz, mas seja específico.
2. Diga o objetivo, não as ferramentas. Com "look through git history" ou "commit, push, pr", o modelo acha o caminho sozinho.
3. Peça um plano antes do código: "Before you write code, make a plan" ou "Propose a few fixes…, then implement the one I pick".
4. Dê ao Claude um jeito de conferir o trabalho (teste, print, simulador) e deixe-o iterar duas ou três vezes.
5. Quando o problema for difícil, peça mais raciocínio ("think hard").
6. Para levantar ideias, ponha agentes em paralelo: "Use 3 parallel agents to…".
7. Ensine as ferramentas ("Use -h to check how to use it") e grave no CLAUDE.md o que se repete.
8. Mantenha o contexto curto e afinado: CLAUDE.md enxuto, mais @arquivos e comandos sob demanda.
9. Corrija cedo: aperte Esc, aponte só o que está errado e mande refazer.
10. Comece perguntando, para descobrir o que sai de primeira e o que precisa de mão.

## 13. O que mudou de maio de 2025 até hoje (dezembro de 2026)

- Em outubro de 2026, num post no X noticiado pelo Business Insider, ele resumiu: "Não existe segredo para fazer prompt." A receita é dizer o que você quer, quanto esforço espera e como verificar. "Fale com o Claude como falaria com um colega", sem estrutura demais nem instruções detalhadas demais, e "use muitos tokens".
- Em junho de 2026, segundo a newsletter de Charlie Hills, ele disse que os modelos novos dispensam a etapa de planejamento e que trabalha em modo automático.
- O "Claude Code SDK" virou o Claude Agent SDK, que já tem versões em TypeScript e Python.
- Os comandos que eram chamados com `/user:foo` ou `/project:foo` hoje são chamados só por `/foo`. Os arquivos em `.claude/commands/` ainda funcionam, mas o formato documentado agora são as skills (`.claude/skills/<nome>/SKILL.md`), que este repositório já usa.
- Os recursos de MCP, que estavam "em breve", já podem ser chamados com `@`.
- Na versão atual (2.1.346):
  - o Shift+Tab alterna entre os modos;
  - a visão completa da conversa abre com Ctrl+O;
  - o Ctrl+R virou busca no histórico de comandos.

## 14. Aplicando no seu caso

- **CLAUDE.md curto.**
  - O deste repositório tem 92 linhas e 1.296 palavras (cerca de 10 KB), e entra inteiro em toda sessão.
  - Pela regra do Boris, a raiz fica só com o essencial: regras de segurança, testes e publicação.
  - Os detalhes vão para arquivos CLAUDE.md dentro de `controle-ir/`, `painel/` e `pc/`, que só entram quando o Claude mexe nessas pastas.
  - Isso economiza tokens direto, que é o objetivo da Orquestra.
- **Seu ditado já é o método dele.** Falta só a fórmula: diga o que você quer, quanto esforço espera e como provar que ficou pronto (qual teste ou qual print).
- **A verificação vocês já têm.** A regra "todo erro vira teste" e o e2e com Playwright são exatamente o "dê um jeito de conferir". Cite os dois no pedido.
- **`claude -p` como utilitário.** Um "o que entreguei esta semana" tirado do `git log` vira relatório para cliente. Logs do celular ou do PC podem ir para o Claude por pipe, para ele fazer a triagem.
- **Trabalho em paralelo.** Use git worktrees e "Use 3 parallel agents to brainstorm…" para levantar ideias de solução para um cliente.
