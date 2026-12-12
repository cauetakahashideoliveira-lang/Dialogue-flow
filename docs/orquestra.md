# Orquestra: economia de tokens integrada ao Claude (plano Max)

> Dossiê para arquitetar a estrutura. Foi escrito pelo Claude Code em 12/12/2026, a partir de medições das sessões
> reais do dono. A implantação será feita pelo Claude Code neste repositório, e este arquivo é a referência do projeto.

## 1. O pedido

O dono quer gastar bem menos da cota do plano Max, em todos os projetos, sem perder qualidade (de preferência
ganhando), e sem pensar nisso no dia a dia.

- **Integração completa ("liga uma vez e esquece").** Depois de instalada, ele usa o Claude normalmente: Opus 5.5 no
  esforço máximo ("Ultra"). A economia funciona por baixo, sem ele pedir.
- **Nada do operacional atual pode se perder:** conectores, celular, PC, Central, skills e testes.
- **Trabalho real:** sites, aplicações e código, além da automação da casa (celular e PC pelo conector Controle Geral).
- **Muitos agentes juntos (30 a 40)** quando a tarefa pedir.
- **Plano Max (assinatura):** sem API paga por token.
- **Sem modelo local:** o Qwen do PC fica fora.
- **Créditos de API:** o dono tem US$ 100 de crédito na API da Anthropic, separados do Max. A ideia é transformar esse
  crédito em mais uso: o trabalho bruto roda pago pelo crédito, e a cota do Max fica para o Claude Code.

## 2. O ambiente hoje

- **Onde roda:** quase tudo em sessões do Claude Code na nuvem, abertas pelo celular (Android e iOS) e pelo app de
  desktop.
  - Cada sessão é um contêiner novo que começa do ramo principal do repositório.
  - O trabalho vai para um ramo da sessão e só entra no principal por merge aprovado pelo dono.
  - Versão: Claude Code 2.1.346, com o Opus 5.5 (janela de até 1 milhão de tokens) no esforço máximo.
- **Também:** o chat do claude.ai, com os mesmos conectores, e o Claude Code no PC Windows, pouco usado.
- **Conectores da conta (MCP):**
  - Controle Geral: a casa (celular Android e PC Windows), servido pela Central, um Cloudflare Worker do dono;
  - Higgsfield (228 ferramentas), Gmail (31), Google Drive (15), Claude Docs e artefatos.

  As ferramentas MCP entram "adiadas": só o nome fica no contexto até a ferramenta ser usada.
- **Ajustes da plataforma nas sessões na nuvem** (lidos nas variáveis de ambiente):
  - a compactação automática só acontece em 92% da janela (`CLAUDE_AUTOCOMPACT_PCT_OVERRIDE=92`);
  - subagente não pode criar subagente (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`);
  - a sincronização de plugins da conta está ligada (`CLAUDE_CODE_SYNC_PLUGINS=1`), mas hoje não há nenhum plugin.
- **O que chega sozinho a toda sessão na nuvem** (pela documentação; skills e sincronização conferidas no contêiner):
  - **chega:**
    - skills e plugins adicionados na conta do claude.ai, em Personalizar > Plugins: envio de um .zip ou um
      marketplace no GitHub, que pode ser privado se o app do Claude no GitHub tiver acesso;
    - o `.claude/` do repositório (agentes, skills, hooks), em sessões de um repositório só;
  - **não chega:** o CLAUDE.md e as configurações do usuário (`~/.claude`), os plugins instalados pelo terminal e os
    marketplaces declarados no repositório;
  - **ajuste que vale para todas as sessões:** variáveis de ambiente do ambiente da nuvem, como
    `CLAUDE_CODE_AUTO_COMPACT_WINDOW`, que a documentação cita.
- **Repositórios:** um por projeto. Este (celular, Central e PC) é o principal; há outros, como edição de vídeo e
  pesquisas.
- **Regras de segurança da casa que a estrutura não pode afrouxar:**
  - o sistema fica desarmado por padrão;
  - só o dono arma, destrava ou aprova, no celular ou na Central;
  - nenhuma aprovação é contornada;
  - segredos ficam fora do repositório.

## 3. Medições (12/12/2026)

**Fontes:** os totais que o próprio Claude Code registra por sessão (`modelUsage`) e o medidor
`ferramentas/medir_tokens.py`, que lê as transcrições.

**Como ler o custo:** é o equivalente em API. No Max não há cobrança por token, mas essa é a melhor medida do peso na
cota; a cota real aparece no `/usage`. A divisão usa os preços da API por milhão de tokens, e com eles o cálculo bate
com o custo que o Claude Code registra:

| Modelo | Entrada | Saída | Releitura do cache | Gravação no cache (1 h) |
|---|---|---|---|---|
| Opus 5.5 | US$ 4 | US$ 20 | US$ 0,20 | US$ 8 |
| Sonnet 5.5 | US$ 2 | US$ 10 | US$ 0,10 | US$ 4 |
| Haiku 5.5 | US$ 0,10 | US$ 0,50 | — | — |

O Claude Code grava o cache por 1 hora, a 2× o preço da entrada. Com isso, todo texto novo no contexto paga duas
vezes: uma ao entrar (gravação) e outra em cada chamada seguinte (releitura).

| Sessão (tipo) | Custo equiv. | Releitura do contexto | Gravação no cache | Saída (% de pensamento) |
|---|---|---|---|---|
| Aparelhos da casa, 2 dias | US$ 105,06 | 155 M tokens · 30% | 4,1 M · 29% | 2,17 M · 41% (61%) |
| Pesquisa de campo + PDF de 34 páginas | US$ 24,89 | 51 M · 41% | 0,8 M · 26% | 0,40 M · 32% (45%) |
| Ambiente + otimização do PC | US$ 12,05 | 29 M · 48% | 0,3 M · 20% | 0,19 M · 31% (75%) |
| Edição de vídeo | US$ 8,88 | 26 M · 59% | 0,3 M · 25% | 0,07 M · 16% (21%) |
| Uma pergunta de matemática | US$ 0,46 | 0,1 M · 5% | 0,05 M · 80% | 0,003 M · 15% |

1. **O grosso do custo é o contexto.** Toda chamada ao modelo relê o contexto inteiro: vem do cache, mais barato,
   mas não de graça. Somando a releitura e a gravação no cache, o contexto responde por 59% a 85% do custo. A
   resposta, com o pensamento, fica com 15% a 41%.
2. **Toda chamada já começa com uns 82 a 85 mil tokens.** Composição medida na primeira chamada:

   | Parte | Tokens |
   |---|---|
   | Plataforma (sistema, ferramentas embutidas e da nuvem) | ~61 mil |
   | Nomes de ferramentas dos conectores (71% são do Higgsfield) | ~7 mil |
   | Instruções dos conectores | ~7 mil |
   | Lista de skills | ~6 mil |
   | CLAUDE.md | ~3 mil |
   | Lista de agentes | ~1,5 mil |

   Numa pergunta simples, esse contexto fixo é cerca de 85% do custo.
3. **O problema são as sessões longas.** O contexto da sessão principal chega a 240–370 mil tokens; nesta sessão a
   mediana foi de 260 mil. A sessão de 2 dias custou US$ 105: releu 155 milhões de tokens e gastou 1,3 milhão em
   pensamento, uns US$ 27 (um quarto da sessão). No esforço máximo, o Opus pensa em toda chamada, inclusive nas
   mecânicas; quanto menos chamadas o maestro fizer, menos pensamento se paga.
4. **Ninguém delega.** Nenhuma das cinco sessões usou subagente, e todas rodaram no Opus, no esforço máximo.
5. **Delegar funciona.** Um subagente Haiku leu a documentação do Claude Code para esta sessão:
   - começou com 5 mil tokens de contexto, contra 85 mil da sessão principal;
   - leu 166 mil tokens de páginas;
   - devolveu uns 1,5 mil à sessão principal.

   Se a sessão principal tivesse lido essas páginas, elas seriam relidas em todas as chamadas seguintes.
6. **Saída grande fica no contexto até a próxima compactação.** Uma saída de 12 KB foi relida 103 vezes. O resumo do
   celular (`consultar`, 7 KB) foi relido 89 vezes.
7. **Aviso de tarefa em segundo plano acorda a sessão grande.** Cada aviso relê o contexto inteiro. Na sessão de
   vídeo, uma resposta de 201 tokens custou US$ 0,06 porque releu 241 mil.
8. **O CLAUDE.md deste repositório manda ler dois documentos no início (uns 29 mil tokens).** Quem obedece paga isso
   em toda chamada seguinte.

## 4. O que o Claude Code oferece

Fonte: documentação oficial, lida em 12/12/2026.

- **Subagentes** (`.claude/agents/*.md`). Campos:
  - `model`: haiku, sonnet, opus, fable, um ID de modelo ou inherit;
  - `tools` e `disallowedTools`, `effort`, `maxTurns`, `isolation: worktree`, `background`;
  - `skills`, `mcpServers`, `hooks`, `memory`, `omitClaudeMd`, `autoCompactWindow`, `permissionMode`, `initialPrompt`.

  Rodam pelo menos 20 em paralelo, e `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` sobe esse teto. Cada um tem contexto
  próprio e devolve só o relatório.
- **Equipes de agentes** (experimental, `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`):
  - cada companheiro tem contexto próprio e caixa de mensagens, e pode usar outro modelo;
  - todos compartilham uma lista de tarefas.

  A documentação avisa que gastam bem mais tokens e recomenda Sonnet.
- **Hooks** (34 eventos):
  - `PostToolUse` pode trocar a saída de qualquer ferramenta, inclusive MCP, antes que o modelo a veja
    (`updatedToolOutput`);
  - `PreToolUse` reescreve a entrada;
  - `SessionStart` injeta contexto;
  - também há `PreCompact`/`PostCompact`, `SubagentStart`/`SubagentStop`, `Stop` e `SessionEnd`.
- **Linha de status:** recebe o uso do contexto, o custo, o esforço e as cotas de 5 h e de 7 dias (`rate_limits`).
- **Plugins:** empacotam agentes, skills, hooks, servidores MCP, estilos de saída, executáveis (`bin/`) e fluxos.
  - Na nuvem, valem os plugins adicionados na conta do claude.ai, que são sincronizados quando a sessão começa.
  - No terminal, valem os instalados com `claude plugin install`.
  - A documentação diz que, num plugin sincronizado, skills, agentes, hooks e MCP carregam no terminal; não detalha a
    nuvem.
- **Modelos e esforço:**
  - aliases `opusplan`, `sonnet`, `haiku`, `best` e `fable`;
  - esforço por sessão, por modelo e por agente;
  - `CLAUDE_CODE_SUBAGENT_MODEL` define o modelo dos subagentes.
- **Compactação:** `CLAUDE_CODE_AUTO_COMPACT_WINDOW` (ou `autoCompactWindow`), mais instruções de compactação no
  CLAUDE.md.
- **Guia oficial de custos:**
  - limpar o contexto entre tarefas e compactar com foco;
  - Sonnet para trabalho leve e Haiku em subagentes simples;
  - desligar servidores MCP sem uso e filtrar saídas com hooks;
  - mover fluxos do CLAUDE.md para skills e manter o CLAUDE.md com menos de 200 linhas;
  - reduzir o esforço e delegar o trabalho verboso.
- **As cotas de 5 h e semanal são compartilhadas entre os modelos:** mais agentes aceleram o trabalho, mas não
  aumentam a cota.
- **API paga por token (créditos):** é um produto separado do Max.
  - Com US$ 100 dá para pagar, por exemplo, 1 bilhão de tokens de entrada no Haiku 5.5, 50 milhões no Sonnet 5.5 ou
    25 milhões no Opus 5.5.
  - O preço do Haiku 5.5 vale para pedidos de até 100 mil tokens; acima disso, fica 5× mais caro. Material grande vai
    em partes.
  - O processamento em lote (Batch API) custa metade, com resposta em até 24 h.
  - A busca na web custa US$ 10 por mil buscas.
  - Agentes agendados rodam na própria Anthropic (Managed Agents, em beta), sem servidor; cobram o tempo de sessão
    além dos tokens.

## 5. Proposta inicial do Claude Code, como base para o Astra melhorar

Princípio: **o maestro decide, os músicos leem.** O Opus no esforço máximo continua sendo o cérebro, mas trabalha com
contexto pequeno e só nas decisões. O material bruto e o trabalho mecânico vão para agentes mais baratos, e o contexto
deles some quando terminam.

1. **Distribuição "liga uma vez":** um plugin "orquestra" com agentes, skills, hooks e medidor.
   - O marketplace fica num repositório privado no GitHub e é adicionado uma vez no claude.ai (Personalizar >
     Plugins). A partir daí, o plugin chega sozinho a toda sessão na nuvem, em qualquer repositório, e à aba Code do
     app. Para atualizar, basta publicar no repositório.
   - No PC, o mesmo marketplace entra com `claude plugin install`.
   - O que o plugin não leva (limite de compactação, teto de paralelismo) vai, uma vez, como variável de ambiente
     nos ambientes da nuvem.
   - Primeiro teste da implantação: confirmar que os hooks e os agentes do plugin carregam na nuvem. Se não
     carregarem, o mesmo kit vai para o `.claude/` de cada repositório por um script.
2. **Delegação automática:** agentes com descrição "use proativamente" e regras do maestro injetadas pelo plugin no
   `SessionStart`. Assim o Opus delega sozinho, sem o dono pedir.
3. **Elenco.** Modelo e esforço ficam fixos na definição, porque o maestro está no Opus:

   | Papel | Modelo | Esforço | Ferramentas | Devolve |
   |---|---|---|---|---|
   | batedor (acha coisas) | haiku | baixo | Read, Grep, Glob | arquivo:linha + 10 linhas |
   | leitor (logs, docs, saídas longas) | haiku | baixo | Read, Grep, Glob, Bash só de leitura | resposta a uma pergunta, até 10 linhas |
   | testador | haiku | baixo | Bash, Read | só as falhas e as contagens |
   | documentador | haiku | baixo | Read, Edit, Write | docs no padrão do projeto |
   | executor (código) | sonnet | médio | Read, Edit, Write, Bash, Grep, Glob; worktree | o que mudou e o teste que passou, até 15 linhas |
   | designer (sites e telas) | sonnet | médio | as do executor + Playwright | telas e 1–2 capturas |
   | pesquisador (web) | sonnet | médio | WebSearch, WebFetch | resumo com fontes, até 20 linhas |
   | operador (celular e PC) | sonnet | médio | Controle Geral + Bash | resultado de rotinas longas |
   | revisor | opus | alto | Read, Grep, Glob, git diff | problemas do diff frente ao critério de aceite |
4. **Cartão de tarefa:**
   - objetivo, arquivos e limites;
   - critério de aceite objetivo: teste, build ou captura;
   - formato do retorno.

   Detalhe longo vai para arquivo, não para o contexto.
5. **Saídas curtas automáticas:** um hook `PostToolUse` corta saídas grandes, deixando o começo, o fim e as linhas de
   erro. A íntegra fica em arquivo, e o modelo recebe o caminho.
6. **Contexto fixo mínimo:**
   - conectores que não servem para programar ficam desligados nas sessões de código, mas continuam no chat;
   - o CLAUDE.md fica curto e o resto vira skill;
   - "leia primeiro" é trocado por busca.
7. **Higiene de contexto automática:**
   - compactar mais cedo, por exemplo em 200–250 mil tokens em vez de 92% de 1 milhão, com instruções do que
     preservar;
   - trocar de sessão com um bastão curto quando a tarefa muda.
8. **Memória fora do contexto:**
   - busca local nos documentos, que devolve 5 trechos em vez de arquivos inteiros;
   - memória e bastão guardados na Central, para valer em toda sessão, no chat e no celular.
9. **Painel e medição:** linha de status com o contexto e as cotas, e o medidor rodando no fim das tarefas grandes.
10. **Escala:**
    - fan-out plano a partir do maestro, porque na nuvem subagente não cria subagente;
    - teto de paralelismo ajustado pela cota de 5 h;
    - equipes só quando os agentes precisam conversar;
    - sessões paralelas na nuvem para trabalhos grandes e independentes, cada uma no seu ramo.

11. **Créditos de API como força de trabalho extra.** O trabalho bruto sai da cota do Max e vai para o crédito, em
    modelos baratos:
    - **`delegar` (uma chamada):** uma ferramenta de linha de comando chama o Haiku ou o Sonnet pela API com o
      material lido direto do disco (logs, PDFs, páginas, saídas longas, varreduras) e devolve só a resposta. O
      material não entra na sessão do Max, e a conta vai para o crédito. Fica no plugin, e o maestro a usa sozinho.
    - **Agentes autônomos pagos pelo crédito:** `claude -p` com chave de API, ou o Agent SDK, em Sonnet ou Haiku,
      para tarefas longas sem supervisão (corrigir testes, varrer repositório, gerar documentação). O Batch API
      entra quando não há pressa.
    - **Fluxos agendados e com serviços externos:** n8n, agentes agendados da Anthropic ou os Workers da Central,
      usando os mesmos modelos pela API.
    - **Travas:**
      - limite de gasto no Console igual ao crédito, para nunca cobrar além dele;
      - chave guardada só como segredo (credencial do ambiente da nuvem ou do n8n), nunca no repositório nem no
        chat;
      - o `delegar` chama `api.anthropic.com` direto, porque a sessão na nuvem tem outro `ANTHROPIC_BASE_URL`;
      - gasto medido pelo relatório de uso do Console.
    - **O que fica fora do crédito:** a sessão principal (Opus no Ultra) continua no Max. No Opus, US$ 100 pagam
      uma única sessão longa como a de 2 dias.

**Decisões já tomadas:**
- **Sem roteador de modelos no Claude Code.** Ele exigiria API paga e tiraria a sessão principal do Max; o `delegar`
  escolhe o modelo sozinho.
- **Sem modelo local.**
- **n8n (ou agentes agendados) pago pelo crédito de API,** para fluxos repetidos e trabalho agendado fora do Claude
  Code.

**Estimativa:** aplicada à sessão do PC (US$ 12,05), a estrutura teria custado de 40% a 50% menos:
- o maestro faria umas 70 chamadas, com uns 120 mil tokens de contexto;
- o acompanhamento do PC ficaria num agente Sonnet, com uns 45 mil.

Com esse agente pago pelo crédito de API, a parte que sai da cota do Max cai à volta de metade.

## 6. O que o Astra precisa decidir

1. **Distribuição:** o plugin da conta serve como canal principal? O que fazer se os hooks dele não carregarem na
   nuvem? Como atualizar sem o dono pensar?
2. **Delegação:** como fazer o Opus no esforço máximo delegar sozinho, de forma confiável e sem perder qualidade? Por
   exemplo: descrições dos agentes, regras injetadas ou hooks que impedem o maestro de ler material bruto grande.
3. **Compactação:** qual limite de compactação e qual regra de troca de sessão preservam a qualidade?
4. **Elenco:** quais papéis, com qual modelo e esforço? Quando usar Sonnet, Haiku ou Opus?
5. **Escala:** como orquestrar 30 a 40 agentes com o aninhamento desligado? Fan-out do maestro, equipes ou sessões
   paralelas? E o git: worktrees, ramos e merge.
6. **Memória:** onde guardar, para valer em toda sessão e no chat? No repositório, na Central (Cloudflare) ou nas
   skills da conta?
7. **Medição:** como medir o ganho sempre, com metas e alarmes, já que o Max só mostra a cota no `/usage` e na linha
   de status?
8. **Qualidade:** quais são os riscos e como evitá-los?
9. **Créditos de API:** o que mandar para eles: a leitura bruta (`delegar`), agentes autônomos ou fluxos agendados?
   Onde hospedar os fluxos: n8n no PC, n8n na nuvem, agentes agendados da Anthropic ou Workers da Central? Como
   garantir que o gasto nunca passe do crédito?

## 7. Critérios de sucesso

- O dono não muda o jeito de usar: Opus 5.5, esforço máximo, qualquer repositório, no celular ou no desktop.
- O custo equivalente por tarefa típica cai pelo menos 40%, medido.
- A mediana do contexto da sessão principal fica abaixo de 120 mil tokens, e o contexto nunca passa de 250 mil.
- Nenhuma função se perde, e os testes do projeto continuam passando.
- A qualidade fica igual ou melhor: toda tarefa tem critério de aceite objetivo e passa pela revisão do modelo forte.
