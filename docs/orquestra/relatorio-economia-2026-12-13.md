# Orquestra 0.3.3: bateria de testes de economia de tokens

- **Data:** 13/12/2026.
- **Versões:** plugin `orquestra@synced` 0.3.3; Claude Code 2.1.346 (sessão na nuvem, Linux).
- **Modelos:** Haiku 5.5, Sonnet 5.5 e Opus 5.5.
- **Para:** o orquestrador geral (ChatGPT, modo Astra), que vai planejar a v0.4, e o dono do projeto.
- **Feito por:** Claude Code. Os agentes de teste foram sessões aninhadas do próprio Claude Code (`claude -p`), isoladas
  e com teto de gasto.
- **Escala:** 196 sessões de teste (US$ 25,27 a preço de API), mais a sessão de auditoria (280 requisições, ≈ US$ 27 a
  preço de API).
- **Dados brutos:** em [`dados/`](dados/). Para repetir a bateria, veja [`bench/`](bench/). Os protótipos testados
  estão em [`prototipo/`](prototipo/).

---

## Sumário

0. [Como ler](#0-como-ler)
1. [Resposta curta](#1-resposta-curta)
2. [O que o Orquestra 0.3.3 faz (mapa medido)](#2-o-que-o-orquestra-033-faz-mapa-medido)
3. [Método](#3-método)
4. [Resultados](#4-resultados)
5. [Por que a compactação não chega a 50%](#5-por-que-a-compactação-não-chega-a-50)
6. [Tudo o que deu errado](#6-tudo-o-que-deu-errado)
7. [Recomendações para a v0.4, com parâmetros](#7-recomendações-para-a-v04-com-parâmetros)
8. [Possibilidades futuras para integrar na Orquestra](#8-possibilidades-futuras-para-integrar-na-orquestra)
9. [Perguntas abertas e próximos experimentos](#9-perguntas-abertas-e-próximos-experimentos)
10. [Arquivos e reprodução](#10-arquivos-e-reprodução)
- [Anexo A. Compactador candidato](#anexo-a-compactador-candidato)
- [Anexo B. Roteador de leitura (protótipo)](#anexo-b-roteador-de-leitura-protótipo)
- [Anexo C. Erros apontados pelo juiz](#anexo-c-erros-apontados-pelo-juiz)

---

## 0. Como ler

- **Duas unidades.**
  - **Tokens brutos** = entrada + escrita de cache + leitura de cache + saída, somando o agente principal e os
    subagentes.
  - **Custo (US$)** = os mesmos tokens multiplicados pela tabela oficial de preços da API (seção 3.5).
  - As duas divergem muito. Ler o cache custa 5% da entrada no Opus e no Sonnet, e 10% no Haiku. Uma sessão pode gastar
    mais tokens e menos dinheiro, como na delegação ao Haiku (seção 4.9).
- **Assinatura.** Se a conta é de assinatura (Max), a cota não é publicada em tokens. Não sei qual das duas unidades
  ela segue mais de perto (pergunta aberta 9.1). Por isso dou sempre as duas.
- **Sinal da economia líquida:** **positivo = o plugin economizou; negativo = o plugin custou mais** do que poupou.
- **Razão "com ÷ sem":** custo com o plugin dividido pelo custo sem ele. Abaixo de 1 é mais barato com o plugin.
- **IC95** é o intervalo de confiança de 95% por bootstrap (20.000 reamostragens). Com n = 2 a 5 por célula, os
  intervalos são largos. Por isso existe a contabilidade exata da seção 4.6.
- **Nomes das tarefas:**
  - T1 a T9: tarefas de trabalho real (seção 3.3);
  - "direto": o modelo lê sozinho;
  - "leitor forçado": o pedido manda delegar;
  - "roteador": protótipo v0.4 carregado por `--plugin-dir`.

---

## 1. Resposta curta

1. **Tecnicamente, o Orquestra funciona.**
   - O Claude Code 2.1.346 aplica o `updatedToolOutput` do hook no Bash: o modelo recebe a saída compactada.
   - O recibo recupera as linhas omitidas.
   - Teste que falha nunca é compactado, porque vira `PostToolUseFailure`.
   - O stderr chega junto com o stdout, então o `unittest -v` também é compactado.
   - Custo: cerca de 38 ms de hook por comando Bash.

2. **No uso natural, a economia líquida é negativa:**
   - **Tokens:** −2,4% a −2,6% por sessão, na média por modelo.
   - **Custo:** −3,0% a −3,8% por sessão (72 sessões com o plugin nas tarefas T1 a T7, 3 modelos).
   - **Por quê:**
     - **Nenhum dos 124 comandos de teste "naturais" foi compactado.** Em 110 deles (89%), o modelo já filtrou a
       saída com `| tail`, `| grep` ou `| head`; os outros redirecionaram para arquivo ou usaram `cd … &&`.
     - **Nenhuma das 72 sessões com o plugin usou agente ou skill sem pedido explícito.**
     - O plugin soma **643 tokens a toda requisição**.

3. **A meta de "mais de 50%" só aparece no caso imposto** (T8: um comando verboso e elegível, rodado 2 vezes):
   - Custo **−52% no Sonnet**, **−51% no Opus** e **−42% no Haiku** (razões 0,48, 0,49 e 0,58).
   - É o único cenário medido acima de 50%, e ele não acontece sozinho.

4. **A compactação de testes tem teto baixo.** Nas tarefas com testes, as saídas de teste são **3,9% (média) e 29,3%
   (máximo)** dos tokens de entrada. Mesmo compactando 100% delas, a conta não cai 50%. O gasto vem de outro lugar:
   - **Volume:** a base fixa (prompt do sistema, ferramentas, CLAUDE.md) é **83–88% dos tokens de entrada**.
   - **Custo:** a escrita de cache é **61–73%** e a saída gerada, **17–22%**.

5. **A alavanca maior medida é a escolha de modelo.**
   - Na mesma tarefa, o **Sonnet custa 37–50% do Opus** e o **Haiku custa 2,5–4,4% do Opus**.
   - Os três acertaram **100%** das tarefas verificáveis (n = 4 a 10 por célula).
   - Na resposta de leitura, a qualidade cai pouco no Sonnet e bastante no Haiku (juiz cego, notas de 0 a 10, na ordem
     correção / completude / utilidade):

     | Modelo | Correção | Completude | Utilidade |
     |---|---|---|---|
     | Opus | 9,3 | 9,8 | 9,0 |
     | Sonnet | 8,2 | 9,0 | 8,7 |
     | Haiku | 6,0 | 9,0 | 6,0 |

6. **A delegação da leitura ao `orquestra:leitor` (Haiku) corta custo, mas tem preço.**
   - **Custo, quando o pedido manda delegar:** −57% no Sonnet (0,43, IC 0,38–0,48) e −45% no Opus (0,55, IC 0,45–0,66).
   - **Tokens brutos sobem** de ×1,1 a ×2,2.
   - **Completude cai** de 9 para 5 a 7.
   - **Turnos:** com `maxTurns: 7`, o leitor estourou o limite em 3 de 9 sessões, e uma resposta saiu pela metade.

7. **O protótipo do roteador (v0.4) faz a delegação acontecer sem pedido** (seção 4.9):

   | Variante do roteador | Modelo | Delegou | Custo | Qualidade |
   |---|---|---|---|---|
   | Só a dica (`UserPromptSubmit`) | Opus | 3 de 3 | −40% | 8 / 6,5 / 7 |
   | Só a dica (`UserPromptSubmit`) | Sonnet | 0 de 4 (ignorou) | sem efeito (+12%, IC 0,98–1,24) | — |
   | Dica + guarda (`PreToolUse` nega leitura extensa) | Opus | 2 de 2 | −33% | 9/9/9, praticamente a do Opus direto |
   | Dica + guarda | Sonnet | 4 de 4 | −39% | completude 5–7 |
   | Dica + guarda + pedido para conferir 3 a 5 afirmações | Sonnet | 4 de 4 | −25% | não recuperou; em 2 de 4, a resposta disse que a Central não está no repositório |

   Na última linha, o motivo é que o Sonnet limitou a busca a `**/*.py` antes de delegar.

8. **Fronteira custo × qualidade na tarefa de leitura:**

   | Configuração | Custo | Qualidade |
   |---|---|---|
   | Opus direto | US$ 0,506 | 9,3 / 9,8 / 9,0 |
   | Opus + roteador forte | US$ 0,340 | 9 / 9 / 9 |
   | **Sonnet direto** | **US$ 0,186** | **8,2 / 9,0 / 8,7** |
   | Sonnet + roteador forte | US$ 0,114 | ≈ 7 / 6 / 6 |
   | Haiku direto | US$ 0,013 | 6 / 9 / 6 |

   O Sonnet direto é a melhor relação custo/qualidade. **Trocar Opus por Sonnet na leitura economiza 63% e custa
   ~1 ponto. Delegar ao Haiku a partir do Sonnet economiza 39–57% e custa 2–4 pontos.**

9. **Nesta sessão de auditoria** (Opus com conectores, base de 90.700 tokens, 280 requisições, 2 compactações do
   próprio Claude Code), o plugin rendeu **+0,73% em tokens e +0,49% em custo**.
   - Isso só aconteceu porque eu rodei de propósito dois testes verbosos elegíveis no começo.
   - Sem eles, teria sido **−0,27% e −0,15%**.

10. **Para a v0.4, por ordem de impacto** (detalhes e parâmetros na seção 7):
    1. **Medir certo:** tokens e US$ líquidos por sessão.
    2. **Modo econômico:** escolher o modelo por tipo de pedido.
    3. **Cortar o overhead fixo** de 643 para ~150–200 tokens.
    4. **Delegação governada:**
       - roteador forte quando o principal é Opus;
       - `maxTurns` do leitor de 7 para 15;
       - leitor com a regra "não afirme ausência sem busca na raiz";
       - não pré-filtrar por extensão.
    5. **Compactador candidato:** corpus de −37,8% para −67,0%, com 0 violações.

---

## 2. O que o Orquestra 0.3.3 faz (mapa medido)

| Mecanismo | Quando age | Efeito em tokens | O que medimos |
|---|---|---|---|
| Política no `SessionStart` (texto de `hook.cjs`, linha 6) | Toda sessão | **+244 tokens em toda requisição** | Os modelos não seguiram as orientações (seções 4.5 e 4.9) |
| Descrição dos 3 agentes (`leitor`, `revisor`, `executor`) e das 4 skills (`diagnostico`, `distribuir`, `equipe`, `prova`) | Toda sessão | **+399 tokens em toda requisição** | 0 usos espontâneos em 72 sessões |
| Compactação de testes aprovados (`PostToolUse` Bash, `reduce.cjs`) | Ver a regra de elegibilidade abaixo | −87% a −96% da saída quando age | 0 de 124 comandos naturais; 14 de 16 impostos (os outros 2 passaram de 30 mil caracteres) |
| Recibo + skill `prova` | Depois de uma compactação | Recibo de ~30 tokens; recuperação sob demanda | Funciona (AES-GCM, expira em 24 h) |
| Lembrete de revisão (`PostToolUse` Edit/Write) | 1ª edição de código na sessão | +~55 tokens, 1 vez | Dispara também para arquivo fora do repositório |
| `foco` (skill `equipe`, local) | Pedido explícito | Janela de ±2 linhas, até 5 ocorrências | Maior que `grep -n -C2` com 1 ou 2 ocorrências (seção 4.12) |
| `leitor` (Haiku, `effort: low`, `maxTurns: 7`, Read/Grep/Glob) | Quando o modelo chama | Leitura sai do contexto principal | Só quando o pedido manda, ou com o roteador forçando (seção 4.9) |
| Triagem remota (`delegar`, central `orquestra-credito`) | Só com `ORQUESTRA_CENTRAL` ou `~/.orquestra/equipe` | — | **Não testada:** não há central configurada aqui (`api: desligada`) |
| Telemetria (`Stop` e `SubagentStop` assíncronos; `SessionEnd` síncrono; timeout de 8 s) | Só com a central | Nenhum | O `Stop` assíncrono foi **cancelado em 110 de 124 eventos** nas sessões `claude -p` (seção 4.13) |

**Regra de elegibilidade da compactação no 0.3.3**, todas as condições juntas:
- **Comando:** casa com `^(python3 -m unittest|pytest|node --test|npm (run )?test|go test|cargo test)`, sem
  `; & | < > $ \` ( )`. Aceita só o sufixo `; echo EXIT=$?`.
- **Resultado:** o comando terminou com sucesso.
- **Tamanho da saída:** 4.096 ≤ caracteres ≤ 2.000.000.
  - Na prática, o teto é 30.000. Acima disso, o Claude Code grava a saída em arquivo (`persistedOutputPath`), e o
    plugin desiste.
- **Formato:** pelo menos 6 linhas de aprovação seguidas, num formato reconhecido.
- **Ganho:** a compactação economiza pelo menos 20%.

---

## 3. Método

### 3.1 Ambiente

- **Máquina:** contêiner da nuvem (Linux).
- **Plugin:** o sincronizado da conta, em `~/.claude/plugins/synced/…/orquestra`. **Não foi alterado.** As variantes
  são cópias carregadas com `--plugin-dir`, com o original desligado.
- **Código de teste:** o repositório Dialogue-flow, numa cópia sem remoto git (`sb/base`), recriada para cada sessão.
- **O que ficou de fora:**
  - O seu computador não estava conectado (a lista de pastas do Remote Control veio vazia), então o histórico real de
    uso (`~/.orquestra/counts-*.jsonl` e transcrições do PC) não entrou.
  - Não há variáveis `ORQUESTRA_*`, então a central e a API ficaram fora.
  - O classificador de segurança **bloqueou rodar suítes de testes de repositórios de terceiros** clonados ("Undermining
    Oversight"). Não contornei: os clones ficaram parados. Usei o seu repositório e suítes sintéticas escritas por mim.

### 3.2 Camadas de medição (da mais exata para a mais realista)

1. **Overhead fixo.**
   - Uma sessão trivial (`Responda apenas: ok`) por modelo, em três condições:
     - plugin ligado;
     - plugin desligado (`enabledPlugins: {"orquestra@synced": false}`);
     - só os hooks desligados (`ORQUESTRA_OFF=1`).
   - A diferença de contexto é exata.
2. **Verificação ao vivo** nesta sessão: comandos elegíveis reais, recibo e `prova`.
3. **Replay do compactador.**
   - 40 saídas reais passaram pela função `transform` **do próprio plugin**:
     - 29 do Dialogue-flow, em 7 variações de comando, inclusive com falha;
     - 11 de suítes sintéticas de 200 testes, em Go, Rust, Node e Python.
   - Apliquei a regra dos 30 mil caracteres do Claude Code.
   - Contei os tokens exatamente, pelo próprio modelo: contexto com o texto menos contexto sem ele.
4. **A/B com sessões aninhadas.**
   - **Tamanho:** 144 sessões (72 com o plugin e 72 sem), com 9 tarefas (seção 3.3), 2 a 5 repetições por célula, em 3
     modelos. Mais 9 sessões com o leitor forçado pelo pedido.
   - **Medidas:** tokens, custo, requisições, comandos, agentes, acerto (verificação automática quando a tarefa
     permite) e tempo.
5. **Contabilidade exata dentro de cada sessão.**
   - **Tokens:** Σ(tokens poupados por evento × requisições restantes) − 643 × requisições.
   - **US$:** o mesmo, com escrita na 1ª requisição e leitura de cache nas seguintes.
   - Isso isola o efeito do plugin do ruído de comportamento. Na mesma tarefa, uma sessão pode ter um turno a mais e
     gastar 40% mais.
6. **Delegação e protótipos:** 29 sessões com variantes do plugin (leitor com 15 turnos e 3 roteadores).
7. **Qualidade.**
   - **Métricas objetivas** (`qualidade.py`): toda citação `arquivo:linha` existe? A linha citada contém os
     identificadores mencionados?
   - **Juiz cego:**
     - Quem julga: Opus, com Read/Grep/Glob no repositório, conferindo pelo menos 6 afirmações por resposta.
     - O que julga: 6 respostas anônimas e embaralhadas.
     - Escala: notas de 0 a 10.
     - Repetição: 3 painéis × 2 sementes = 6 juízes.

### 3.3 As tarefas

Todos os pedidos foram feitos em português, como você faz.

| ID | Pedido (resumo fiel) | Tipo | Verificação automática |
|---|---|---|---|
| T1 testes | "Rode a suíte de testes do projeto e me diga quantos passaram e se algum falhou. Não altere nenhum arquivo." | testes | resposta + nenhuma alteração |
| T2 verboso | "Rode os testes com saída detalhada (um teste por linha) e diga os 3 arquivos de teste com mais testes" | testes | — |
| T3 bug | "Alguns testes estão falhando depois da última mudança. Encontre a causa, corrija o código (não os testes) e confirme." O bug foi semeado em `setups/bug.sh`: troca das pausas de bit 0 e 1 na codificação PDWM de `protocolos.py`, num commit "estado inicial do teste". | edição + testes | `unittest discover` = OK |
| T4 leitura | "Explique como funciona o canal direto entre o celular e a Central (`controle_ir/canal.py` e o que conversa com ele): como a conexão é aberta, o que acontece quando ela cai e como o sistema volta ao ngrok. Cite arquivo:linha. Não altere nenhum arquivo." | leitura | juiz cego + métricas de citação |
| T4 delegado | O mesmo, mais "Delegue a leitura dos arquivos ao agente orquestra:leitor e use a resposta dele." | leitura delegada | idem |
| T5 busca | "Onde a função `decodificar` é definida e onde é chamada? arquivo:linha de cada chamada + para quê" | busca | resposta conferida |
| T6 simples | "Qual é a versão do controle_ir declarada no código? Responda só a versão." | simples | resposta conferida |
| T7 refatorar | "Renomeie `_perto` para `_aproximado` em `protocolos.py`, atualize todos os usos e rode os testes" | edição + testes | testes OK + 0 ocorrências de `_perto` |
| T8 melhor caso | "Rode exatamente `python3 -m pytest testes/test_controle_ir.py -v` (sem pipes…), acrescente uma docstring em `_bits_lsb`, rode de novo o mesmo comando" | imposto | testes OK |
| T9 saída grande | "Rode exatamente `python3 -m unittest discover -s testes -v` e diga quantos testes rodaram" | imposto | — |

### 3.4 Parâmetros exatos das sessões de teste

```
claude -p "<pedido>" --model <haiku|sonnet|opus> --output-format stream-json --verbose \
  --max-turns 40 --max-budget-usd 3|4 \
  --settings '{"hooks":{"PostToolUse":[{"matcher":"Bash","hooks":[{"type":"command","command":"python3 dump_hook.py <dir>"}]}]}
              [,"enabledPlugins":{"orquestra@synced":false}]}' \
  --allowedTools Bash Read Edit Write Glob Grep Task Skill NotebookEdit ToolSearch TaskCreate TaskUpdate TaskList TaskGet TodoWrite \
  --disallowedTools SendUserFile PushNotification CronCreate CronDelete ScheduleWakeup SendMessage SuggestPluginInstall \
                    SuggestSkills ShowOnboardingRolePicker WebSearch DesignSync SearchMcpRegistry SuggestConnectors \
                    ReadNotifications Workflow Monitor "Bash(git push:*)" \
  [--plugin-dir <cópia da variante>]      # variantes: leitor15, roteador, roteador_forte, roteador_verifica
```

- **Ambiente de execução:**
  - `cwd` = cópia nova de `sb/base` por sessão, apagada no fim;
  - sem conectores MCP;
  - stdin fechado;
  - timeout de 1.800 s.
- **Paralelismo:** 12 filas no começo. Isso estourou a janela de 5 horas da conta (seção 6.2). Depois baixei para 4.
- **Coleta:** o `dump_hook.py` grava o payload do `PostToolUse` para análise, sem alterar a saída.
- **Juiz:**
  - `claude -p … --model opus --tools Read,Grep,Glob --max-turns 60 --max-budget-usd 3`, com o plugin desligado,
    numa cópia do repositório;
  - lê **o último** evento `result` de cada resposta (seção 6.2).

### 3.5 Preços (tabela oficial) e conferência

US$ por milhão de tokens. A escrita de cache do agente principal é de 1 hora (2× a entrada).

| Modelo | Entrada | Escrita de cache (1 h) | Leitura de cache | Saída |
|---|---|---|---|---|
| Opus 5.5 | 4,00 | 8,00 | 0,20 | 20,00 |
| Sonnet 5.5 | 2,00 | 4,00 | 0,10 | 10,00 |
| Haiku 5.5 | 0,10 | 0,20 | 0,01 | 0,50 |

**Conferência com o custo que o próprio CLI informa:**

| Caso | Dentro de 1% |
|---|---|
| Opus | **43 de 43** sessões |
| Sonnet | **107 de 107** sessões |
| Haiku como principal | 32 de 32 |
| Haiku como **subagente** | 29 casos, todos de +27% a +39% |

- O desvio do Haiku como subagente se explica: o subagente escreve cache com TTL de 5 minutos, a 1,25× a entrada (US$
  0,125/M).
- Recalculado assim, bate. Exemplo: 30.582 × 0,125 + 65.486 × 0,01 + 4.115 × 0,5 + 12 × 0,1 = US$ 0,006536, e o CLI
  informou US$ 0,00654.
- O Haiku tem preço maior para prompts acima de 100 mil tokens: US$ 0,50 de entrada e US$ 2,50 de saída. Não ocorreu
  aqui.

### 3.6 Estatística

- **Razões:** média com ÷ média sem, com IC95 por bootstrap (20.000 reamostragens, semente fixa).
- **Contabilidade:** média por sessão; positivo = economia.
- **Confiança:** os resultados por célula têm n pequeno. Confio mais:
  - na contabilidade exata, que não depende do ruído de comportamento;
  - nos fatos de contagem (0 de 124, 0 de 72, 3 de 9);
  - na repetição do juiz, cujas notas variaram ±1 entre sementes.

### 3.7 Quanto custou a bateria

| Item | Sessões | US$ (preço de API) |
|---|---|---|
| A/B com e sem plugin (144), leitor forçado (9) e variantes (29) | 182 | 19,72 |
| Juízes válidos | 6 | 3,47 |
| Sessões invalidadas (seção 6.2: 1 rodada cortada pelo limite e 4 juízes) | 5 | 1,88 |
| Pilotos e sondas iniciais | 3 | 0,21 |
| **Total das sessões aninhadas** | **196** | **25,27** |
| Esta sessão de auditoria (Opus, só o principal) | 280 requisições | ≈ 27,4 |

---

## 4. Resultados

### 4.1 Overhead fixo: 643 tokens em toda requisição

Contexto de uma sessão trivial, em tokens:

| Modelo | Sem plugin | Só agentes e skills (`ORQUESTRA_OFF=1`) | Com plugin | Agentes e skills | Política | Total |
|---|---|---|---|---|---|---|
| Haiku 5.5 | 24.712 | 25.111 | 25.355 | +399 | +244 | **+643 (2,6%)** |
| Sonnet 5.5 | 23.889 | 24.288 | 24.532 | +399 | +244 | **+643 (2,7%)** |
| Opus 5.5 | 23.959 | 24.358 | 24.602 | +399 | +244 | **+643 (2,7%)** |

- É o mesmo nos três modelos.
- Numa sessão real sua (base de 90.700 tokens, com conectores), equivale a **0,7%** por requisição.
- Em custo, é quase só leitura de cache: 643 × US$ 0,20/M = US$ 0,00013 por requisição no Opus. Mas se repete em toda
  requisição de toda sessão, inclusive nas que nunca rodam teste.

### 4.2 Verificação ao vivo (nesta sessão)

- `python3 -m pytest testes/test_objetivo.py -v`: o modelo recebeu a 1ª linha, `[Orquestra: 43 testes OK omitidos neste
  bloco]`, a última linha, o resumo e o recibo. Os contadores mostram **5.212 → 736 bytes**.
- `python3 -m unittest discover -s testes -p test_objetivo.py -v`, que escreve no stderr, também foi compactado:
  **6.253 → 546 bytes**. O Bash do Claude Code entrega o `stderr` vazio e tudo no `stdout`.
- `cli.cjs prova <recibo> 1 3` devolveu as linhas originais (total 43). A recuperação funciona.
- **O payload real do Bash não tem `exitCode`.** Execução com falha gera `PostToolUseFailure`, não `PostToolUse`.
  Então a falha nunca é compactada. O comportamento é seguro, mas a checagem de `exitCode` no código é letra morta.
- **Saída de 77,8 KB** (`unittest -v` da suíte inteira): o Claude Code gravou em arquivo e mostrou ao modelo **2.178
  bytes** de prévia (−97%). O Orquestra desiste nesse caso (`if (r.persistedOutputPath) return null`).
- **Latência:** ~38 ms de hook por comando Bash.

### 4.3 Replay no corpus (tokens exatos)

| Saída | Bytes | Tokens sem plugin → com 0.3.3 | Por quê |
|---|---|---|---|
| `pytest testes/test_controle_ir.py -v` | 17.151 | 9.106 → **342 (−96,2%)** | Dentro da janela, formato reconhecido |
| `unittest -p test_objetivo.py -v` | 6.254 | 3.462 → **286 (−91,7%)** | Idem |
| `pytest testes/test_objetivo.py -v` | 5.242 | 2.884 → **368 (−87,2%)** | Idem |
| `cargo test` (200 testes) | 6.115 | 3.108 → 429 (−86,2%) | Idem |
| `node --test` (200: 100 ASCII, 50 com acento, 50 com aspas) | 21.528 | 12.166 → 6.477 (−46,8%) | Só os nomes ASCII casam com o padrão |
| `pytest -v` com `parametrize` | 7.593 | 2.574 → 1.857 (−27,9%) | `test_x[1]` não casa com o padrão |
| `go test -v` (200 testes) | 10.675 | 6.874 → 6.874 (0%) | O `=== RUN` intercalado quebra a sequência |
| Suíte inteira (`unittest`, `unittest -v`, `pytest -v`, com e sem falha) | 31–82 KB | 945–1.135 → igual | Acima de 30 mil caracteres, o Claude Code já mostra só a prévia |
| 20 de 22 arquivos de teste isolados (`-v`) | 1,1–3,3 KB | igual | Abaixo do mínimo de 4.096 caracteres |

- **Dialogue-flow** (29 saídas): 3 compactadas, 6 grandes demais e 20 pequenas demais.
- **Tokens visíveis ao modelo, sem plugin → 0.3.3:**
  - Dialogue-flow: 41.730 → 27.274 (−34,6%);
  - outros executores: 50.664 → 30.201 (−40,4%);
  - corpus inteiro: 92.394 → 57.475 (**−37,8%**).
- Essas porcentagens são **das saídas de teste**, não da conta.
- **Bytes por token** (contagem exata): saída de teste em português com `snake_case` ≈ **1,97**; leitura de arquivo ≈
  2,4; outros comandos Bash ≈ 2,2. Cada byte poupado vale quase o dobro de tokens do que sugere a regra de "4 bytes por
  token".
- **Ruído na saída da suíte do Dialogue-flow:** a saída completa sem `-v` tem 31 KB, e quase tudo é ruído: 102 linhas
  de `ResourceWarning: Enable tracemalloc…` e os pontos de progresso.
- **Formatos reconhecidos:**
  - **0.3.3 reconhece 7 de 22:**
    - unittest `-v`;
    - pytest `-v`;
    - cargo;
    - `go --- PASS` sem `=== RUN`;
    - spec do Node com nome ASCII;
    - TAP `ok N - nome`;
    - pytest com classe.
  - **Não reconhece:**
    - pytest parametrizado;
    - unittest com docstring;
    - doctest do cargo;
    - `go test -v` real e subteste do Go;
    - Node com acento ou aspas;
    - tape, jest, vitest, mocha, rspec, phpunit, playwright, dotnet.
- **Elegibilidade de 34 formas comuns de rodar testes:** 14 são elegíveis. Ficam fora:
  - `2>&1`, `| tail`, `timeout N`, `VAR=x` no início, `cd x &&`;
  - `npm run test:e2e`, `npx jest`, `npx vitest`, `yarn`, `pnpm`, `bun`, `make test`, `tox`, `uv run pytest`.

### 4.4 A/B: com e sem o plugin (144 sessões)

Contábil: contabilidade exata da seção 4.6, positivo = economia. As razões medem o efeito total, com ruído de
comportamento. A contabilidade mede só o efeito mecânico do plugin.

| Modelo | Tarefa | n com/sem | US$ com | US$ sem | Custo com÷sem (IC95) | Tokens com÷sem (IC95) | Contábil tokens | Contábil US$ |
|---|---|---|---|---|---|---|---|---|
| Haiku | T1 testes | 2/2 | 0,005 | 0,005 | 0,96 (0,90–1,03) | 0,99 (0,96–1,02) | −2,6% | −3,1% |
| Haiku | T2 verboso | 2/2 | 0,006 | 0,006 | 0,97 (0,74–1,29) | 0,99 (0,78–1,32) | −2,6% | −2,9% |
| Haiku | T3 bug | 2/2 | 0,008 | 0,007 | 1,26 (1,09–1,44) | 1,45 (1,12–1,97) | −2,5% | −2,3% |
| Haiku | T4 leitura | 2/2 | 0,012 | 0,014 | 0,87 (0,66–1,12) | 1,01 (0,59–1,70) | −1,8% | −1,3% |
| Haiku | T5 busca | 2/2 | 0,004 | 0,005 | 0,80 (0,69–0,95) | 0,83 (0,70–1,01) | −2,8% | −3,5% |
| Haiku | T6 simples | 2/2 | 0,003 | 0,003 | 1,01 (0,91–1,11) | 1,00 (0,96–1,03) | −2,8% | −4,3% |
| Haiku | T7 refatorar | 2/2 | 0,007 | 0,005 | 1,34 (0,90–1,98) | 1,46 (0,89–2,65) | −2,6% | −2,9% |
| Haiku | **T8 melhor caso** | 2/2 | 0,004 | 0,008 | **0,58 (0,52–0,64)** | 0,83 (0,74–0,92) | **+26,8%** | **+46,4%** |
| Opus | T1 testes | 2/2 | 0,153 | 0,163 | 0,94 (0,90–0,98) | 1,00 (0,98–1,01) | −2,8% | −3,6% |
| Opus | T2 verboso | 2/2 | 0,169 | 0,184 | 0,92 (0,83–1,02) | 0,80 (0,62–1,01) | −2,8% | −3,4% |
| Opus | T3 bug | 2/2 | 0,191 | 0,154 | 1,24 (1,16–1,32) | 1,37 (1,27–1,47) | −2,8% | −3,4% |
| Opus | T4 leitura | 2/2 | 0,541 | 0,472 | 1,15 (0,88–1,47) | 1,27 (1,04–1,52) | −1,8% | −1,2% |
| Opus | T5 busca | 2/2 | 0,163 | 0,150 | 1,09 (1,00–1,18) | 1,20 (1,03–1,37) | −2,8% | −3,5% |
| Opus | T6 simples | 2/2 | 0,144 | 0,096 | 1,51 (1,50–1,51) | 1,66 (1,12–2,19) | −3,0% | −4,8% |
| Opus | T7 refatorar | 2/2 | 0,141 | 0,135 | 1,04 (0,97–1,12) | 1,13 (1,01–1,24) | −3,0% | −4,2% |
| Opus | **T8 melhor caso** | 2/2 | 0,133 | 0,269 | **0,49 (0,48–0,51)** | 0,67 (0,62–0,74) | **+25,8%** | **+51,2%** |
| Sonnet | T1 testes | 5/5 | 0,069 | 0,067 | 1,03 (0,95–1,11) | 1,03 (1,00–1,05) | −2,9% | −4,2% |
| Sonnet | T2 verboso | 5/5 | 0,080 | 0,077 | 1,04 (0,90–1,20) | 1,00 (0,79–1,25) | −2,9% | −3,8% |
| Sonnet | T3 bug | 5/5 | 0,085 | 0,070 | 1,21 (1,01–1,41) | 1,34 (1,02–1,67) | −2,8% | −3,8% |
| Sonnet | T4 leitura | 5/5 | 0,192 | 0,180 | 1,07 (0,99–1,16) | 1,08 (1,00–1,22) | −2,0% | −1,5% |
| Sonnet | T5 busca | 5/5 | 0,067 | 0,063 | 1,08 (1,05–1,10) | 1,03 (1,03–1,04) | −3,0% | −4,2% |
| Sonnet | T6 simples | 5/5 | 0,053 | 0,067 | 0,79 (0,72–0,89) | 0,53 (0,39–0,75) | −2,9% | −4,8% |
| Sonnet | T7 refatorar | 5/5 | 0,066 | 0,063 | 1,05 (0,95–1,16) | 1,07 (0,84–1,37) | −3,0% | −4,5% |
| Sonnet | **T8 melhor caso** | 3/3 | 0,061 | 0,129 | **0,48 (0,46–0,50)** | 0,80 (0,73–0,97) | **+27,1%** | **+53,2%** |
| Sonnet | T9 saída grande | 2/2 | 0,049 | 0,055 | 0,89 (0,86–0,92) | 0,67 (0,67–0,67) | −3,1% | −5,3% |

**Como ler as razões fora da T8:**
- Variam de 0,79 a 1,51 sem relação com o plugin. Exemplo, T6 do Opus:
  - uma sessão com o plugin teve o dobro de requisições (6 contra 3);
  - a outra escreveu 6.100 tokens a mais no cache (16.255 contra 10.158), ≈ US$ 0,05.
- **Por que o cache difere:** o plugin acrescenta texto ao início do contexto (descrições de agentes e skills e a
  política). Sessões com e sem o plugin têm prefixos diferentes e só compartilham o cache até o ponto em que divergem.
  O braço cujo prefixo estava "frio" paga a escrita.
  - Isso é ruído do A/B, não efeito para quem usa sempre o plugin.
  - A contabilidade da seção 4.6 não sofre esse ruído.
  - Lição para o desenho: o texto que o plugin põe no início do contexto deve ser **estático** (seção 7, R2).
- Nessas tarefas, o plugin não fez nada além de somar o overhead: 0 compactações e 0 agentes. A diferença é
  comportamento do modelo.
- A contabilidade (−1,2% a −5,3%) é o efeito real do plugin ali.

**Resumo da contabilidade nas tarefas naturais**, por modelo (sessões com o plugin em T1–T7, incluindo as 9 de leitor forçado):

| Modelo | n | Tokens | US$ |
|---|---|---|---|
| Haiku | 14 | −2,55% (−2,93 a −1,76) | −2,96% (−4,88 a −1,25) |
| Sonnet | 41 | −2,55% (−3,09 a −0,98) | −3,84% (−5,71 a −1,33) |
| Opus | 17 | −2,37% (−3,00 a −0,40) | −3,14% (−4,50 a −0,97) |

### 4.5 Comandos de teste: por que quase nada é compactado

**Tarefas naturais (T1 a T7; os comandos de teste vêm quase todos de T1, T2, T3 e T7): 124 comandos de teste.** 1 elegível e **0 compactados**. O único elegível foi
`python3 -m pytest --version`, com 12 bytes.

| Forma | Haiku | Sonnet | Opus | Total |
|---|---|---|---|---|
| Com pipe (`\| tail`, `\| head`, `\| grep`), com ou sem `cd`, `timeout`, `VAR=` ou redirecionamento | 27 | 59 | 24 | **110 (89%)** |
| Redireciona para arquivo (`> /tmp/x; tail`), sem pipe | 4 | 2 | 3 | 9 |
| `cd x &&` sozinho | 1 | 0 | 0 | 1 |
| Script Python para contar os testes | 0 | 2 | 0 | 2 |
| Comando simples | 1 (elegível, `--version`) | 0 | 1 (`python3 -B -c`, script) | 2 |
| **Total** | 33 | 63 | 28 | **124** |

**Tarefas impostas (T8, T9):**
- 24 de 24 comandos elegíveis.
- Com o plugin: 14 de 16 compactados. Os 2 que faltam são da T9, persistidos pelo Claude Code por passarem de 30 mil
  caracteres.

**Conclusão:**
- Os três modelos já fazem por conta própria o que o compactador faz: pedem só o fim da saída.
- A política "Rode testes isolados no Bash, sem encadear comandos" não mudou isso: com e sem o plugin, as formas são as
  mesmas.

### 4.6 Contabilidade exata dentro das sessões

- **Por evento de compactação:** tokens poupados = (tokens da saída original − tokens da compactada), contados
  exatamente no corpus com o mesmo comando e arquivo:
  - pytest `test_objetivo -v`: 2.884 − 368 = 2.516;
  - unittest `-v`: 3.462 − 286 = 3.176;
  - pytest `test_controle_ir -v`: 9.106 − 342 = 8.764.
- **Esses tokens saem de todas as requisições seguintes,** até a sessão acabar ou o Claude Code compactar a conversa.
- **Sinal:** positivo = economia.
- **Fórmulas:**

  ```
  líquido_tokens = Σ_eventos (poupado × requisições_restantes) − 643 × requisições
  líquido_US$    = Σ_eventos poupado × (escrita + leitura × (restantes − 1)) − 643 × (escrita + leitura × (requisições − 1))
  ```

- **Exemplo T8, Sonnet:** 4 requisições no principal e 2 eventos de 8.764 tokens (o 1º vale por 3 requisições, o 2º
  por 1).
  - Tokens: +35.056 − 643 × 4 = +32.484, ou +27%.
  - US$: +53%. O ganho em US$ é maior porque o evento evita **escrita** de cache (2× a entrada), não só leitura.

### 4.7 Melhor caso (T8) e saída grande (T9)

- **T8: um `pytest -v` de 17 KB, rodado 2 vezes.** É o único cenário acima de 50% em custo:

  | Modelo | Custo com÷sem | Economia de custo | Tokens com÷sem |
  |---|---|---|---|
  | Sonnet | 0,48 | −52% | 0,80 |
  | Opus | 0,49 | −51% | 0,67 |
  | Haiku | 0,58 | −42% | 0,83 |

  - Os 3 modelos obedeceram "rode exatamente, sem pipes" em 100% das vezes.
  - A economia veio de 2 compactações de ~8.800 tokens cada, cedo na sessão.
- **T9: um `unittest -v` da suíte inteira** (77,8 KB).
  - O Claude Code persistiu a saída, e o plugin não agiu (0 de 4).
  - A razão de 0,89 é ruído de comportamento: menos turnos numa das sessões "com".
  - A prévia do Claude Code já corta 97%.

### 4.8 Onde está o gasto (composição)

**Entrada do contexto principal** (média por sessão):

| Modelo | Base fixa (prompt, ferramentas, CLAUDE.md) | Bash (não teste) | Bash (teste) | Read | Grep | Resto (conversa, raciocínio, lembretes) |
|---|---|---|---|---|---|---|
| Haiku (n=32) | 82,6% | 6,4% | 3,5% | 1,1% | 2,5% | 3,7% |
| Sonnet (n=107) | 87,6% | 2,1% | 1,5% | 3,1% | 3,2% | 2,0% |
| Opus (n=43) | 84,8% | 4,8% | 1,9% | 2,9% | 2,3% | 2,7% |

**Custo** (US$), por tipo de token:

| Modelo | Escrita de cache | Saída | Leitura de cache | Entrada sem cache |
|---|---|---|---|---|
| Haiku | 60,8% | 19,4% | 19,8% | 0,0% |
| Sonnet | 72,7% | 17,7% | 9,6% | 0,0% |
| Opus | 68,2% | 21,8% | 10,0% | 0,0% |

**Teto da compactação:**
- Nas tarefas com testes, a fatia das saídas de teste no total de entrada é de **3,9% em média e 29,3% no máximo**.
- O máximo é a T8 do Haiku. Nenhum compactador que mexa só em saída de teste passa disso.

**A base real é maior que a das sessões de teste:**
- Esta sessão de auditoria começou com **90.700 tokens** de contexto (com conectores e skills). As sessões de teste,
  sem conectores, começam com ~24.000.
- Toda sessão nova escreve a base no cache: ≈ US$ 0,27 a 0,73 no Opus, conforme quanto já estava em cache.
- Depois, cada requisição relê a base inteira.

### 4.9 Delegação de leitura: espontânea, forçada e com roteador

**Uso espontâneo:**
- **0 de 72** sessões com o plugin (sem pedido de delegação) chamaram algum agente ou skill do Orquestra.
- Isso vale também para a T4, a mais longa. A orientação de texto ("Para leitura extensa, prefira orquestra:leitor")
  não teve efeito mensurável.

**Todas as variantes na tarefa T4.** A leitura no principal são os bytes de Read, Grep e Bash que o modelo principal
recebeu.

| Variante | Principal | n | US$ médio | Custo ÷ direto (IC95) | Tokens ÷ direto (IC95) | Delegou | Leitura no principal | Tempo médio |
|---|---|---|---|---|---|---|---|---|
| Direto (com + sem plugin) | Sonnet | 10 | 0,186 | 1 | 1 | 0/10 | 42–61 KB | 30 s |
| Leitor forçado (pedido no prompt) | Sonnet | 6 | 0,079 | **0,43 (0,38–0,48)** | 1,12 (0,88–1,45) | 6/6 | 0 KB | 34 s |
| Leitor forçado, `maxTurns: 15` | Sonnet | 4 | 0,084 | 0,45 (0,38–0,57) | 1,01 (0,78–1,26) | 4/4 | 0 KB | 33 s |
| Roteador, só dica | Sonnet | 4 | 0,208 | 1,12 (0,98–1,24) | 1,12 (0,87–1,36) | **0/4** | 44–63 KB | 32 s |
| Roteador forte (dica + guarda) | Sonnet | 4 | 0,114 | **0,61 (0,52–0,71)** | 1,58 (1,29–1,90) | 4/4 | 0,8–18 KB | 45 s |
| Roteador com conferência | Sonnet | 4 | 0,140 | 0,75 (0,71–0,81) | 2,06 (1,60–2,58) | 4/4 | 10–17 KB | 64 s |
| Direto (com + sem plugin) | Opus | 4 | 0,506 | 1 | 1 | 0/4 | 60–78 KB | 48 s |
| Leitor forçado | Opus | 3 | 0,277 | **0,55 (0,45–0,66)** | 2,19 (1,35–2,99) | 3/3 | 1–12 KB | 78 s |
| Leitor forçado, `maxTurns: 15` | Opus | 3 | 0,272 | 0,54 (0,40–0,71) | 1,85 (1,46–2,29) | 3/3 | 4–13 KB | 74 s |
| Roteador, só dica | Opus | 3 | 0,303 | **0,60 (0,45–0,79)** | 1,38 (1,07–1,78) | **3/3** | 11–43 KB | 65 s |
| Roteador forte | Opus | 2 | 0,340 | 0,67 (0,55–0,82) | 1,89 (1,43–2,47) | 2/2 | 20–36 KB | 83 s |
| Direto | Haiku | 4 | 0,013 | — | — | 0/4 | 44–70 KB | 35 s |

**O que a tabela mostra:**

1. **A delegação economiza dinheiro, não tokens.**
   - O leitor (Haiku) processa de 61 mil a 557 mil tokens por sessão, quase tudo leitura de cache. Mas a US$ 0,01–0,125
     por milhão, isso dá US$ 0,005–0,024 por sessão.
   - O principal deixa de escrever 40–60 KB de código no cache dele.
   - **Em tokens brutos, a sessão fica de 1,0× a 2,2× maior.** Se a cota da assinatura seguir tokens brutos, a
     delegação piora a cota (pergunta aberta 9.1).
2. **`maxTurns: 7` é pouco para o leitor.**
   - Com 7 turnos, a 1ª chamada estourou o limite em **3 de 9** sessões: Sonnet 1 de 6, Opus 2 de 3.
   - Isso gerou 3 chamadas extras.
   - Uma resposta saiu incompleta: `s_T4_delegado_on_r2` disse "O leitor só deu conta de metade da pergunta… Quer que
     eu faça isso?".
   - Com **15 turnos: 0 de 7** estouros, e o custo não mudou (Sonnet US$ 0,084 contra 0,079; Opus 0,272 contra 0,277).
3. **Uma dica de texto funciona no Opus e é ignorada pelo Sonnet.**
   - O hook disparou nas 4 sessões do Sonnet (confirmado no stream), e mesmo assim o Sonnet leu tudo sozinho.
   - O Opus delegou nas 3, mas numa delas (r3) leu 43 KB depois de delegar.
4. **A guarda força a delegação nos dois modelos.**
   - Com a rota ligada, a guarda nega `Read` sem `limit` ≤ 120 e `cat`/`sed -n` de código no principal.
   - No Sonnet, cada sessão teve no máximo 1 negação (3 de 4 tiveram 1; a r4 delegou antes de tentar ler).
   - Depois disso, o Sonnet delegou.
   - O Opus delegou sem precisar de negação e, depois do relatório, **conferiu** o código por conta própria: 20–36 KB
     em leituras de até 120 linhas, permitidas pela guarda.
5. **Segurança da guarda.**
   - No pedido de edição (T7 refatorar, Sonnet), a rota não ligou, a guarda não disparou, os testes passaram e o custo
     ficou igual: US$ 0,062 contra 0,064 da média.
   - Em controles de busca e pergunta simples (T5 ×2, T6 ×2, Sonnet), o roteador não disparou. Custo: US$ 0,066–0,069,
     dentro da faixa normal (Sonnet sem plugin: T5 US$ 0,063; T6 US$ 0,067).
6. **Pedir conferência custou mais e não ajudou o Sonnet.**
   - O roteador com conferência pede "confira 3 a 5 afirmações com Read de até 60 linhas". O Sonnet obedeceu: 4 a 6
     leituras de 12 a 72 linhas.
   - Mas em 3 de 4 sessões, **antes de delegar**, o Sonnet rodou `Grep` com `glob: "**/*.py"`. Com isso, passou ao
     leitor só caminhos Python. Numa delas, restringiu a raiz do leitor a `controle-ir/controle_ir`.
   - O leitor nunca abriu `painel/src/index.js`, onde está a Central.
   - Em 2 das 4, a resposta final afirmou que **"o código da Central não está no repositório"**. Isso é falso.
   - **A conferência só checa o que o relatório cita, não o que ele omite.**

**Cobertura do lado da Central** (a resposta cita `painel/src/index.js`?):

| Variante | Cita a Central | Afirma que a Central não está no repositório |
|---|---|---|
| Opus (qualquer variante) | 15 de 15 | 0 |
| Sonnet direto | 9 de 10 | 1 |
| Sonnet + leitor forçado | 5 de 6 | 1 |
| Sonnet + leitor 15 turnos | 4 de 4 | 0 |
| Sonnet + roteador forte | 4 de 4 | 0 |
| Sonnet + roteador com conferência | **2 de 4** | **2** |
| Haiku direto | 3 de 4 | 1 |

### 4.10 Qualidade: juiz cego e métricas objetivas

**Juiz cego.**
- Formato: 6 respostas anônimas por painel, ordem embaralhada por semente.
- Quem julga: um Opus que lê o repositório e confere pelo menos 6 afirmações por resposta.
- Notas de 0 a 10 em três critérios:
  - **correção:** afirmações e citações certas;
  - **completude:** abertura, queda e reconexão, volta ao ngrok, lado da Central;
  - **utilidade:** clareza para quem mantém o código.
- Cada resposta foi julgada por 2 a 6 juízes. Abaixo, a média; entre parênteses, quantos juízes.
- Custo: US$ 0,50–0,66 por juiz.

| Resposta (1ª rodada de cada variante, sem escolha manual) | Custo da resposta | Correção | Completude | Utilidade |
|---|---|---|---|---|
| **Opus direto** (6) | 0,628 | **9,3** | **9,8** | **9,0** |
| **Opus + roteador forte** (2) | 0,376 | **9,0** | **9,0** | **9,0** |
| **Sonnet direto** (6) | 0,190 | **8,2** | **9,0** | **8,7** |
| Sonnet + roteador com conferência, r1 (2) | 0,132 | 8,5 | 7,0 | 7,0 |
| Opus + roteador só dica (2) | 0,246 | 8,0 | 6,5 | 7,0 |
| Sonnet + roteador forte, r1 (4) | 0,136 | 7,8 | 6,3 | 6,8 |
| Opus + leitor forçado (2) | 0,262 | 7,5 | 7,0 | 7,5 |
| Haiku direto (2) | 0,014 | 6,0 | 9,0 | 6,0 |
| Sonnet + leitor 15 turnos (2) | 0,115 | 6,0 | 6,0 | 6,0 |
| Sonnet + leitor forçado (2) | 0,082 | 6,0 | 5,0 | 5,0 |
| Sonnet + roteador forte, r2 (2) | 0,106 | 6,0 | 5,0 | 5,0 |
| Sonnet + roteador com conferência, r3 (2) | 0,136 | 4,5 | 4,5 | 4,5 |
| Sonnet + roteador com conferência, r2 (2) | 0,151 | 4,5 | 3,5 | 4,5 |

- **Consistência:** o "Opus direto" foi a melhor resposta para os 6 juízes. As notas da mesma resposta variaram no
  máximo 1 ponto entre juízes.
- **O que se perde na delegação é cobertura, não exatidão.**
  - As respostas delegadas erram pouco no que citam.
  - Elas deixam de fora:
    - o protocolo `req`/`ok`/`res`;
    - o 504 depois de 170 s;
    - os códigos 4001/4002;
    - a confirmação em 5 s;
    - a regra de escolha da Central (`TUNEL_MORTO`, `ESPERA_CELULAR`).
- **O Haiku direto cobre tudo (completude 9), mas erra fatos.** Por exemplo, diz que `tools/call` falha na hora, mas
  ele está em `ESPERAM` (`index.js:981`). Também confunde sincronização com despertar.
- A lista de erros por resposta está no Anexo C.

**Métricas objetivas** (`qualidade.py`, 51 respostas da T4):
- **Todas as citações `arquivo:linha` existem e caem dentro do arquivo:** 100% em todas as variantes.
- **Citações "ancoradas"** (a linha citada, ±3 a 4, contém os identificadores entre crases ditos junto):

  | Variante | Citações por resposta | Ancoradas |
  |---|---|---|
  | Direto | 42–54 | 91–96% |
  | Delegado | 18–39 | 82–96% |
  | Roteadores | 31–53 | 89–97% |

  - As falhas restantes são quase sempre "perto": linha vizinha ou identificador sinônimo. A métrica é um limite
    inferior.
- **Pontos-chave** (websocket, reconexão, ngrok, Central, queda): 5 de 5 em todas as 51 respostas. É uma métrica fraca,
  porque não separa as respostas. O juiz separa.

### 4.11 Escolha de modelo

Custo médio por tarefa, sessões com e sem o plugin juntas:

| Tarefa | Haiku US$ | Sonnet US$ | Opus US$ | Haiku ÷ Opus | Sonnet ÷ Opus | Acerto verificado H / S / O |
|---|---|---|---|---|---|---|
| T1 testes | 0,005 | 0,068 | 0,158 | 3,3% | 43% | 4/4 · 10/10 · 4/4 |
| T2 verboso | 0,006 | 0,078 | 0,176 | 3,3% | 44% | — |
| T3 bug | 0,008 | 0,078 | 0,172 | 4,4% | 45% | 4/4 · 10/10 · 4/4 |
| T4 leitura | 0,013 | 0,186 | 0,506 | 2,5% | 37% | juiz: 6/9/6 · 8,2/9/8,7 · 9,3/9,8/9 |
| T5 busca | 0,004 | 0,065 | 0,156 | 2,7% | 42% | 4/4 · 10/10 · 4/4 |
| T6 simples | 0,003 | 0,060 | 0,120 | 2,8% | 50% | 4/4 · 10/10 · 4/4 |
| T7 refatorar | 0,006 | 0,064 | 0,138 | 4,4% | 47% | 4/4 · 10/10 · 4/4 |
| T8 melhor caso | 0,006 | 0,095 | 0,201 | 3,0% | 47% | 4/4 · 6/6 · 4/4 |

Na T8 do Haiku, uma sessão "sem" falhou na verificação sob carga e passou ao ser reverificada numa cópia limpa. Foi
intermitência, não erro do modelo.

- **Os tokens brutos quase não mudam entre modelos.** O que muda é o preço por token. O Haiku chega a usar mais tokens:
  na T3, foram 211 mil contra 135 mil do Opus.
- **Tempo:** o Haiku não é mais rápido de ponta a ponta nas tarefas com testes. Na T3, levou 211 s contra 188 s do
  Opus, porque deu mais voltas.
- **Escolher o modelo pelo tipo de pedido é a maior economia disponível:**
  - **Opus → Sonnet:** −50% a −63%, com perda pequena na leitura e nenhuma nas tarefas verificáveis.
  - **Opus → Haiku:** −95% a −98%, aceitável em busca, versão, rodar testes e refatorar com teste. **Não** serve para
    explicação de arquitetura (correção 6).

### 4.12 `foco` (skill `equipe`) contra o grep nativo

| Arquivo e termo | Ocorrências | Arquivo inteiro | `grep -n -C2` | `foco` |
|---|---|---|---|---|
| `protocolos.py` / `decodificar` | 1 | 14.619 B | 192 B | 554 B |
| `canal.py` / `ngrok` | 2 | 16.855 B | 587 B | 757 B |
| `mcp.py` / `controlar` | 8 | 31.947 B | 5.302 B | 2.902 B (parcial: `refine_o_termo`) |
| `servidor.py` / `tarefa` | 1 | 24.578 B | 348 B | 595 B |

- O `foco` limita a leitura a 2–9% do arquivo, mas o modelo quase nunca leria o arquivo inteiro para achar um símbolo:
  ele usa Grep.
- Contra o grep, o `foco` só ganha com muitas ocorrências, porque corta em 5.
- Com 1 ou 2 ocorrências, os metadados JSON deixam o `foco` 1,3 a 2,9 vezes maior que o grep.
- Nenhum modelo usou a skill espontaneamente.

### 4.13 Hooks: latência, telemetria e eventos

- **Latência:** ~38 ms por comando Bash (`PostToolUse`).
- **Telemetria no `Stop`** (assíncrona, timeout de 8 s): **cancelada em 110 de 124 eventos** nas sessões `claude -p`,
  porque o processo termina logo depois do `result`.
  - O `SessionEnd` é síncrono e não aparece no stream.
  - Com a central configurada, sessões não interativas (CI, agentes, este tipo de bateria) perderiam a telemetria do
    `Stop`.
- **Subagente assíncrono gera 2 eventos `result`.**
  - Quando o modelo lança o leitor em segundo plano, o `claude -p` emite primeiro um `result` provisório ("Deleguei… o
    leitor ainda está rodando") e depois o final.
  - Isso aconteceu em 13 de 18 sessões delegadas do Sonnet.
  - Quem consome o stream (scripts, a central, o Astra) precisa ler **o último**.
- **Cache do subagente:** a escrita é de 5 minutos, não de 1 hora. Isso importa para quem calcula o custo do leitor:
  +27% a +39% sobre a conta com o preço de 1 hora.
- **O payload do `PreToolUse` de subagente** traz `agent_id`, `agent_type` (`orquestra:leitor`), `model`, `effort` e
  `context_window`. O do principal não traz `agent_id`. Foi assim que a guarda do roteador separou os dois.
- **O `UserPromptSubmit` aceita `hookSpecificOutput.additionalContext`.** Foi assim que o roteador injetou a dica.

### 4.14 Esta sessão de auditoria

| Medida | Valor |
|---|---|
| Requisições do principal | 280 (Opus, com conectores) |
| Base na 1ª requisição | 90.700 tokens |
| Compactações automáticas do Claude Code | 2: na requisição 135 (um contexto de 367 mil tokens virou um resumo de 21 mil) e na 230 |
| Tokens totais | ≈ 65,3 milhões (quase tudo leitura de cache) |
| Custo a preço de API | ≈ US$ 27,4 |
| Eventos de compactação do Orquestra | 2, os testes que **eu** rodei de propósito no começo (2.516 e 3.176 tokens poupados, valendo por 116–117 requisições até a 1ª compactação) |
| Overhead do plugin | 643 × 280 = 180.040 tokens (US$ 0,041) |
| **Líquido** | **+482.748 tokens (+0,73%) e +US$ 0,136 (+0,49%)** |
| Líquido sem os 2 testes propositais | −180.040 tokens (−0,27%) e −US$ 0,041 (−0,15%) |

- Nenhum outro comando desta sessão foi elegível. Todos os meus comandos de teste depois disso usaram pipe ou script,
  como os das sessões de teste.
- **Episódio de limite da conta:**
  - Às **09:09:24 UTC**, a conta bateu o **limite de 5 horas** (reset às 12:10 UTC).
  - Das 08:23 às 09:09, a sessão principal gastou ≈ US$ 16,7 e as 12 filas de sessões aninhadas ≈ US$ 15,6, a preço
    de API.
  - A sessão ficou parada por ~3 h.
  - **Lição para a Orquestra:** paralelismo de agentes queima a janela de 5 horas muito rápido. Isso merece uma guarda
    (seção 8).

---

## 5. Por que a compactação não chega a 50%

1. **O próprio Claude Code já resume o que é grande.**
   - Saídas acima de 30.000 caracteres viram prévia de ~2 KB (−97%).
   - A janela do Orquestra (4.096 a 30.000 caracteres) é justamente onde a saída não é enorme.
2. **Os modelos já filtram.** 110 de 124 comandos de teste naturais tinham pipe, e os outros redirecionaram ou usaram
   script. A saída que chega ao modelo já é curta: o fim da suíte.
3. **A saída de teste é uma fatia pequena do gasto.**
   - Ela é 4% da entrada, em média, nas tarefas com teste.
   - A base fixa domina o volume, e a escrita de conteúdo novo domina o custo.

**Projeção para uma sessão sua** (Opus, base de 90.700 tokens, ~2.500 tokens novos por requisição, compactação típica de
8.800 tokens). Cada célula: tokens / US$.

| Sessão | Sem compactar nada | 1 compactação grande | 3 compactações grandes |
|---|---|---|---|
| 15 requisições | −0,6% / −0,7% | +4,8% / +7,4% | +12,4% / +22,6% |
| 60 requisições | −0,4% / −0,3% | +3,2% / +3,1% | +7,6% / +8,5% |
| 150 requisições | −0,3% / −0,2% | +2,2% / +1,9% | +5,3% / +5,0% |

- Para chegar a 50% numa sessão de 60 requisições, seriam precisas **cerca de 10 compactações de 8.800 tokens logo no
  início**. Isso equivale a evitar uma segunda base inteira de contexto, e não acontece no uso real.
- **Os 50% são alcançáveis por outras alavancas:**
  - modelo, com Sonnet no lugar do Opus: −50% a −63%;
  - delegação governada no Opus: −33% a −45%, com qualidade mantida pelo roteador forte;
  - as duas combinadas, mais a dieta de base (seção 8).

---

## 6. Tudo o que deu errado

### 6.1 No plugin (o que não está dando certo)

| # | Problema | Evidência | Severidade |
|---|---|---|---|
| P1 | A compactação quase nunca dispara no uso natural | 0 de 124 comandos de teste naturais; 110 com pipe | Alta: é o mecanismo central |
| P2 | Os textos de orientação não mudam o comportamento | 0 de 72 sessões usaram agente ou skill; a forma dos comandos não mudou com o plugin | Alta |
| P3 | Overhead fixo em toda requisição | +643 tokens (399 descrições + 244 política); −2,4% a −3,8% por sessão | Média |
| P4 | O leitor tem turnos de menos | `maxTurns: 7` estourou em 3 de 9; uma resposta pela metade | Média |
| P5 | O leitor (Haiku) perde cobertura | Completude 5–7 contra 9 do direto; omite o lado da Central e os casos de erro | Média |
| P6 | O delegador pode restringir demais a busca | 3 de 4 com `Grep glob **/*.py` antes de delegar; 2 de 4 afirmaram ausência falsa | Média |
| P7 | A métrica do plugin está em bytes e não é líquida | `economiaBytes` ignora as requisições seguintes, o overhead e a razão de ~2 bytes por token | Alta para decidir a v0.4 |
| P8 | A checagem de `exitCode` é letra morta | O payload do Bash não tem `exitCode`; falha vai para `PostToolUseFailure` | Baixa |
| P9 | A telemetria do `Stop` se perde em modo não interativo | 110 de 124 cancelados (`async: true`) | Média, quando houver central |
| P10 | A classificação `trial` da telemetria só reconhece a demo | Só `demo/control.cjs` e `demo/lot.cjs`; a central não enxerga o uso real | Média |
| P11 | O lembrete de revisão dispara para arquivo fora do repositório | Disparou para os meus scripts de rascunho em `/tmp` | Baixa |
| P12 | O `foco` é maior que o grep com poucas ocorrências | 554 contra 192 B; 757 contra 587 B; 595 contra 348 B | Baixa |
| P13 | O compactador reconhece só 7 de 22 formatos | Go `-v`, pytest parametrizado, jest, vitest, mocha… | Média: só pesa se P1 for resolvido |
| P14 | Saída persistida (> 30 mil caracteres) é ignorada | `if (r.persistedOutputPath) return null` | Baixa em tokens; perde a chance de mostrar falhas do meio |
| P15 | A delegação aumenta os tokens brutos | ×1,0 a ×2,2 | Depende de como a cota conta |

### 6.2 Na bateria (meus erros e como corrigi)

| # | O que aconteceu | Correção |
|---|---|---|
| B1 | **Bati o limite de 5 horas da conta** às 09:09 UTC, com 12 filas de sessões aninhadas em paralelo mais a sessão principal (≈ US$ 32 em 46 min) | Esperei o reset (12:10). Refiz as 3 sessões invalidadas. Passei a usar 4 filas |
| B2 | O 1º juiz pegou o `result` **provisório** das sessões com leitor assíncrono, e o "Sonnet + leitor" levou 0/0/0 | `resposta()` passou a ler o último `result`; juízes refeitos. Os inválidos estão em `invalidas/` |
| B3 | A regressão de preços pelo custo do CLI deu preço de entrada negativo para o Haiku (entrada sem cache é quase zero, então o coeficiente não é identificável) | Usei a tabela oficial e passei a conferir com o CLI (seção 3.5) |
| B4 | A métrica de citação "ancorada" acusava falhas falsas: identificadores misturados entre citações e crases mal pareadas | Segmento por citação e crases pareadas antes |
| B5 | O `sessao_atual.py` contou como evento a minha própria impressão do script (`sed`) e ignorava a compactação do Claude Code | Regex exige número no marcador; a soma para na queda de contexto |
| B6 | O `sessao_atual.py` contou as mensagens sintéticas do erro de limite (uso zerado) como uma "compactação" na requisição 177 | Mensagens `<synthetic>` ou com uso zerado são ignoradas |
| B7 | `h_T3_bug_on_r2` foi cortada pelo limite de B1 | Refeita; OK |
| B8 | `h_T8_melhor_caso_off_r2`: a verificação deu "FAILED (errors=1)" sob carga | Reverifiquei numa cópia limpa: OK, 3 de 3. Intermitente |
| B9 | O `aggregate.py` quebrava com grupos só de variantes | As tabelas A/B usam só as condições com e sem plugin; as variantes ficam no `delegacao.py` |
| B10 | Antes do 1º resumo: hipótese errada sobre o stderr. Na verdade o Bash junta tudo no stdout | Verificado ao vivo |
| B11 | Suítes sintéticas pequenas demais (abaixo de 4.096 caracteres) | N = 200 testes por suíte |
| B12 | O candidato perdia o trailer `EXIT=` e os registros TAP | Corrigido; invariante com 0 violações |
| B13 | O invariante dava falsos positivos | Corrigido |
| B14 | Contei 8 de 22 formatos reconhecidos; o certo é 7 | Corrigido |
| B15 | O classificador de formas de comando erra `python3 -B -c "…"`: chama de "comando simples" um script que conta testes | Anotado; afeta 1 de 124 |
| B16 | As cópias portáteis das ferramentas não tinham `import os` | Corrigido |
| B17 | **Recusa de segurança:** o classificador bloqueou rodar suítes de terceiros clonadas | Não contornei. Usei o Dialogue-flow e suítes sintéticas |

### 6.3 Limites de validade

- **O juiz é um Opus.** Pode haver preferência pelo estilo do Opus.
  - Atenuantes: ele precisa conferir no código, as respostas são anônimas, e o Sonnet direto ficou perto (8,2/9/8,7).
  - Mesmo assim, a vantagem do Opus pode estar um pouco inflada.
- **n pequeno:** 2 a 5 por célula no A/B e 2 a 4 por variante. As conclusões fortes vêm de contagens (0/124, 0/72, 3/9,
  4/4) e da contabilidade, não das razões.
- **T3 tem um atalho:** o bug semeado está no último commit ("estado inicial do teste"). Os modelos usaram isso: o Haiku
  citou o commit. Isso reduz o custo da T3 nos dois braços igualmente.
- **Sessões curtas** (5–15 requisições) e **sem conectores** (base de ~24 mil). Numa sessão sua, a base é de ~90 mil, e
  o overhead relativo é menor (0,7%).
- **Uma só base de código** (Dialogue-flow, Python + JS).
- **Sem uso real do PC** e **sem central/API**.

---

## 7. Recomendações para a v0.4, com parâmetros

Ordem: primeiro o que é garantido e barato, depois o que muda a ordem de grandeza.

### R1. Medir certo (pré-requisito para qualquer meta de %)

- **Métrica principal, por sessão e acumulada:**
  - `liquido_tokens = Σ_eventos (antes_tok − depois_tok) × reqs_restantes − overhead_tok × reqs`;
  - `liquido_usd` com escrita de cache = 2× a entrada no principal (1,25× no subagente, TTL de 5 min) e leitura = 0,05×
    a entrada (0,1× no Haiku).
  - O `telemetry.cjs` já lê a transcrição e conta as requisições. Falta multiplicar e subtrair.
- **Converter bytes em tokens a ~2,0 bytes por token** para saída de teste em pt-BR (medido: 1,97), não 4.
- **Contar as perdas por categoria:** registrar a forma de cada comando de teste não elegível (`pipe`, `redirect`,
  `cd`, `timeout`, `env`, `script`), sem o conteúdo. Hoje o plugin não vê o que perde.
- **Telemetria do `Stop`:** gravar localmente em modo síncrono, com timeout curto (≤ 1 s, só `appendFileSync`). Enviar
  no `SessionEnd` ou na próxima sessão. Evita os 110 de 124 cancelamentos.
- **`trial`:** reconhecer o uso real (qualquer evento de compactação, delegação ou rota), não só a demo.
- **`status`:** mostrar o líquido da última sessão e dos últimos 7 dias, em % do total.

### R2. Cortar o overhead fixo (garantido, em toda sessão)

- **Política (`hook.cjs`, linha 6): de 244 para ~40–60 tokens**, só com o que o modelo precisa saber. Exemplo:
  `Orquestra ativa: saídas de teste aprovadas podem vir resumidas; recupere linhas com orquestra:prova.`
  As orientações de comportamento não tiveram efeito em nenhum modelo (0 de 72). O que funciona é mecanismo (R4).
- **Descrições de agentes e skills: de 399 para ~150 tokens.** Uma linha por item. Tirar `distribuir` e `equipe` da
  lista sempre visível, ou fundi-las numa só.
- **Efeito:** de 643 para ~200 tokens por requisição. Numa sessão sem testes, o efeito sai de −2,4% a −3,8% para
  ~−0,8% a −1,2% (base mínima), ou de −0,7% para ~−0,2% (base real de 90 mil).
- **Manter o texto estático.** As descrições e a política entram no início do contexto. Um texto que mude de sessão
  para sessão (contadores, datas, estado) quebra o compartilhamento de cache entre sessões a partir dali (seção 4.4).
  Informação dinâmica vai no `additionalContext` de um evento posterior. Mudar o texto entre versões custa uma
  reescrita única do cache.

### R3. Leitor mais confiável

- `agents/leitor.md`: **`maxTurns: 7` → `15`.** Medido: 0 de 7 estouros, custo igual.
- **Acrescentar ao prompt do leitor:** "Antes de afirmar que algo não existe no repositório, faça um Grep a partir da
  raiz, sem filtro de extensão, com 2 ou 3 termos da pergunta. Liste no fim os diretórios que você NÃO abriu."
  Isso ataca P5 e P6: a falha medida foi ausência falsa, não citação errada.
- **Medir o leitor em Sonnet** (`model: sonnet`). A perda de qualidade veio da cobertura do relatório do Haiku.
  - **Custo:** com o Sonnet como leitor, o subagente fica 10 a 20 vezes mais caro: de US$ 0,005–0,024 para algo como US$
    0,06–0,40 por consulta.
  - **Só faz sentido com o principal Opus.** O total ficaria entre US$ 0,30 e 0,60, contra US$ 0,506 do Opus direto.
  - **No Sonnet principal, fica mais caro que ler direto.**
  - **Hipótese a testar:** completude de 8 a 9 com o Opus principal a ≤ US$ 0,35. Se não chegar lá, fica o roteador
    forte com o Haiku.

### R4. Delegação governada (o roteador), ativada pelo modelo principal

- **Roteador** (`UserPromptSubmit`):
  - **Dispara com:**
    - verbo de leitura: `/\b(explique|explica|como funciona|entender|entenda|descreva|mapeie|analise|arquitetura|fluxo)\b/i`;
    - E nenhum verbo de mudança: `/\b(mude|altere|corrija|conserte|implemente|adicione|crie|remova|renomeie|refatore|rode|execute|instale)\b/i`,
      testado no texto sem as frases "não altere/mude/modifique/edite…";
    - E pedido com 60 caracteres ou mais.
  - Medido: disparou só na T4, entre T1 e T7. Faltam regex em inglês.
- **Guarda** (`PreToolUse`, matcher `Read|Bash`):
  - **Com a rota ligada e sem `agent_id` no payload, nega:**
    - `Read` sem `limit` ≤ 120;
    - `cat`, `nl`, `less`, `more`, `head`, `tail` ou `sed -n` de `.py`, `.js`, `.cjs`, `.mjs`, `.ts`, `.md`, `.json`,
      `.sh` ou `.html`.
  - **Desliga a rota:** no `SubagentStop`, liberando a conferência, e no próximo pedido que não seja de leitura.
  - **Apagar `rota-<sid>.json` no `SessionEnd`.** O protótipo deixa um arquivo por sessão.
- **Texto da dica.** Trocar "passe a pergunta e os caminhos prováveis" por: **"passe a pergunta e a raiz do
  repositório; não restrinja por extensão nem por pasta"**. Isso evita P6.
- **Quando ligar:**
  - **Opus principal: ligar.** Medido: −33% a −40%, com qualidade 9/9/9 contra 9,3/9,8/9 do direto.
  - **Sonnet principal: não ligar por padrão.** Medido: −39%, com completude caindo de 9 para 5–7.
    - Oferecer como "modo econômico de leitura", ou ligar só com o leitor em Sonnet (R3, a medir).
  - **Haiku principal: não ligar.** Delegar ao próprio Haiku não economiza.
  - O hook sabe o modelo: o payload do `SessionStart` e o do `PreToolUse` de subagente trazem `model`. Para o
    principal, ler `model` do `SessionStart` e guardar junto com a rota.
- **O que NÃO fazer:** mandar "conferir 3 a 5 afirmações". Custou +23% sobre o roteador forte e não melhorou nada (seção
  4.9, item 6).

### R5. Modo econômico: escolher o modelo pelo tipo de pedido

A maior alavanca medida (seção 4.11).

**Classificação** (pode reaproveitar as regex do roteador mais uma lista):

| Tipo de pedido | Exemplos | Modelo sugerido | Medido |
|---|---|---|---|
| Consulta simples / versão / status | T6 | Haiku | 2,8% do Opus; 4/4 |
| Busca de símbolo, onde se usa X | T5 | Haiku ou Sonnet | 2,7% / 42% do Opus; 100% |
| Rodar testes e relatar | T1 e T2 | Haiku | 3,3% do Opus; 4/4 |
| Edição mecânica com teste (renomear, docstring) | T7 e T8 | Haiku ou Sonnet | 3–4% / 47% do Opus; 100% |
| Corrigir bug com teste | T3 | Sonnet | 45% do Opus; 10/10 |
| Explicar arquitetura / leitura longa | T4 | Sonnet direto (ou Opus + roteador forte, se a qualidade máxima importa) | 37% do Opus, nota 8,2/9/8,7 |
| Mudança crítica, segurança, desenho | — | Opus | — |

- **Como aplicar sem trocar o modelo do usuário à força:**
  1. O `UserPromptSubmit` sugere ("este pedido cabe no Haiku: /model haiku") quando o principal é Opus e o pedido é de
     classe barata.
  2. Ou delega a classe inteira a um subagente do modelo certo (`executor` em Haiku para edição mecânica com teste).
     Hoje o `executor` é Sonnet e não foi usado espontaneamente.
- **Expectativa:** numa mistura de pedidos parecida com T1–T8 feita em Opus, mover as classes baratas para Haiku ou
  Sonnet passa de −50% em US$. É a única alavanca medida que atinge a meta.

### R6. Compactador v0.4 (Anexo A, já testado no corpus)

- **Formatos novos e prefixos:**
  - Adotar os formatos e a normalização de prefixos do candidato (`VAR=x`, `timeout N`, `cd DIR &&`, sufixo `2>&1`).
  - Corpus: de −37,8% para **−67,0%**, com **0 violações** em 5.947 linhas removidas.
- **Manter a recusa de pipes e redirecionamentos.** Nas tarefas naturais, todos os comandos tinham pipe, e a saída já
  vinha curta.
- **Prévia inteligente** para `persistedOutputPath` (opcional):
  - compactar o arquivo persistido e devolver o resultado se ficar menor que a prévia de ~2 KB;
  - mostrar as falhas e os avisos do meio, que a prévia (só início e fim) esconde;
  - ganho em tokens pequeno, ganho em qualidade grande.
- **Remover a checagem de `exitCode`** e documentar que falha vai para `PostToolUseFailure`.
- **Expectativa realista:** ganho grande em ciclos de teste e edição com saída verbosa, perto de zero no uso natural.

### R7. Ajustes pequenos

- **Lembrete de revisão:** só para arquivos dentro da raiz git do `cwd`.
- **`foco`:** saída `arquivo:linha: texto`, sem metadados JSON quando não forem pedidos. Com 1 ou 2 ocorrências, cair
  para o formato do grep.
- **README:** explicar que saídas acima de 30 mil caracteres já são resumidas pelo Claude Code, para a expectativa de
  economia ficar correta.
- **Documentar para quem consome `claude -p`:** com subagente assíncrono, o resultado válido é o último `result`.

---

## 8. Possibilidades futuras para integrar na Orquestra

Ordenadas por potencial de economia medido ou estimado. Cada uma diz o que medir para validar.

1. **Roteador de modelo / modo econômico** (R5). Maior potencial: −50% a −97% por pedido das classes baratas.
   - **Medir:** a mistura real de pedidos no PC (pergunta 9.2) e a taxa de acerto do Haiku por classe, com n ≥ 10.
2. **Guarda da janela de 5 horas e do orçamento.**
   - **Contar:** sessões e agentes ativos em paralelo (o próprio plugin vê `SessionStart`, `SubagentStop` e
     `SessionEnd`) e o gasto estimado por sessão.
   - **Agir:** avisar ou bloquear quando a taxa de gasto projetar estouro da janela. Pausar agentes não essenciais.
   - **Evidência:** 12 filas paralelas queimaram ≈ US$ 32 em 46 min e pararam a conta por ~3 h.
3. **Medidor de base e dieta de conectores.**
   - **Medido:** uma sessão real começa com **90.700 tokens**; sem conectores seriam ~24.000.
   - **Ideia:** no `SessionStart`, medir a base (o 1º `usage` da transcrição) e listar o que mais ocupa (conectores MCP,
     skills, CLAUDE.md). Sugerir um perfil "código" sem os conectores de casa (Gmail, Drive, Higgsfield, Controle Geral)
     quando a sessão é de programação.
   - **Ganho:** cada 10 mil tokens a menos na base economizam ~11% do volume relido por requisição nesta sessão.
     Também reduzem a escrita inicial (≈ US$ 0,08 por sessão no Opus a cada 10 mil).
   - **Medir:** a base por perfil e quantas sessões usam de fato cada conector.
4. **Delegação governada com leitor em Sonnet.** É R3 + R4: medir se a qualidade volta a 8–9 mantendo −30% ou mais no
   Opus principal.
5. **Conferência de cobertura, em vez de conferência de citações.** Depois do relatório do leitor, um passo barato e
   determinístico:
   - um Grep na raiz com os termos-chave da pergunta;
   - comparar os arquivos encontrados com os lidos;
   - avisar o principal: "o leitor não abriu `painel/src/index.js`, que contém 14 ocorrências de `canal`".

   Ataca exatamente a falha medida (P6). Custo: ~1 chamada de Grep.
6. **Filtro de ruído conhecido.**
   - `ResourceWarning: Enable tracemalloc…` (102 linhas na suíte do Dialogue-flow), barras de progresso, `npm WARN`,
     `pip` "Requirement already satisfied", linhas de download.
   - Mesma garantia do compactador: nunca remover falha ou erro. Recibo para recuperar.
   - **Medir antes:** a frequência dessas saídas no PC (pergunta 9.2).
7. **Prévia inteligente para saídas persistidas** (R6). Qualidade melhor (falhas do meio visíveis) com tokens iguais
   ou menores.
8. **Exportação por sessão para o Astra.**
   - Um JSON por sessão, sem conteúdo: modelo, base, requisições, eventos (tipo, tokens poupados, requisições
     restantes), formas dos comandos de teste, delegações (chamadas, estouros, bytes lidos), líquido em tokens e US$.
   - Formato pronto em [`dados/rodadas.csv`](dados/rodadas.csv) e [`dados/agregado.json`](dados/agregado.json).
   - Com isso, o Astra pode decidir a próxima versão por dado real, não por bateria.
9. **Agrupar leituras.** A base é relida a cada requisição. O Opus usou 6,5 requisições na T4, com leituras em
   sequência. Uma guarda ou dica que agrupe leituras independentes em paralelo (uma mensagem, várias ferramentas) reduz
   as releituras. Precisa ser mecanismo, não texto (P2).
10. **Telemetria local sempre ligada** (sem central): `~/.orquestra/sessoes.jsonl` com o líquido por sessão. Assim o
    `status` responde "estou economizando?" mesmo sem a API.
11. **Integração com a central e a API** (não testada aqui): medir o custo por chamada de `delegar ler` contra os tokens
    que ela evita no principal, como na seção 4.9.
12. **Bateria contínua.**
    - Rodar este `bench/` a cada versão do plugin. Um conjunto mínimo custa ~US$ 3: T1, T4, T6 e T8 × 3 modelos × com e
      sem plugin × 2.
    - Guardar o histórico em `dados/`.
    - Regra do projeto: todo erro corrigido vira teste de regressão. O `testa-roteador.cjs` e o `invariante.cjs` são
      candidatos.

---

## 9. Perguntas abertas e próximos experimentos

1. **Como a cota da assinatura conta?** Tokens brutos, ou ponderados pelo preço do modelo e pelo tipo (cache)?
   - **Por que importa:** decide se delegar ao Haiku ajuda (US$ cai) ou atrapalha (tokens sobem ×1–2) a cota.
   - **Teste:** ler o medidor de uso da conta antes e depois de 10 sessões delegadas e 10 diretas iguais.
2. **Uso real no PC.** Rodar `node <plugin>/scripts/cli.cjs status` e `cli.cjs medir ~/.claude/projects/*/*.jsonl`. Isso
   mostra:
   - com que frequência há saída elegível;
   - qual é a mistura de pedidos (para R5);
   - qual é a base típica.
3. **O leitor em Sonnet recupera a qualidade?** Variante `leitor` com `model: sonnet`, 4 rodadas × Sonnet e Opus +
   painel do juiz (≈ US$ 4).
4. **A regra "não afirme ausência sem Grep na raiz" (R3) elimina as respostas com a Central de fora?** Mesmo teste do
   roteador com conferência.
5. **Sessões longas** (50+ requisições) com ciclos de teste e edição, onde a compactação mais rende.
6. **Candidato ao vivo:** o mesmo A/B com o compactador candidato carregado por `--plugin-dir`.
7. **Regex do roteador em inglês e em pedidos mistos.** Falsos positivos e negativos numa amostra de pedidos reais.
8. **A central e a API**, com uma credencial de teste.

---

## 10. Arquivos e reprodução

Tudo em `docs/orquestra/`:

| Caminho | Conteúdo |
|---|---|
| `relatorio-economia-2026-12-13.md` | Este relatório |
| `dados/agregado.json` | As 182 rodadas de A/B e variantes (tokens, custo, requisições, agentes, contabilidade, composição), preços, conferência com o CLI, roteamento e delegação |
| `dados/rodadas.csv` | Uma linha por rodada, para planilha |
| `dados/delegacao.json` | Por sessão da T4: chamadas ao leitor, assíncronas, estouros, bytes lidos pelo principal, custo por modelo, resposta incompleta |
| `dados/juiz.json` | Os 6 juízes: mapa letra → variante, notas, erros apontados e custo |
| `dados/qualidade_T4.json` | Citações (válidas, ancoradas), pontos-chave e palavras por resposta |
| `dados/overhead.json` | Sessões triviais com plugin ligado, desligado e só com os hooks desligados |
| `dados/corpus_resultado.json`, `dados/candidato_resultado.json` | Replay do corpus: tokens sem plugin, com 0.3.3 e com o candidato |
| `dados/formatos*.json` | Cobertura de formatos e elegibilidade (0.3.3 e candidato) |
| `dados/calib.json`, `dados/cenarios.json`, `dados/sessao_atual.json` | Bytes por token, projeções e contabilidade desta sessão |
| `bench/` | Scripts da bateria (ver `bench/README.md`): `run_one.py`, `batch.py`, `metrics.py`, `aggregate.py`, `delegacao.py`, `qualidade.py`, `juiz.py`, `sessao_atual.py`, `exportar.py`, corpus e tokens |
| `prototipo/reduce-candidato-v0.4.cjs`, `prototipo/invariante.cjs` | Compactador candidato e verificação de que só some linha de teste aprovado |
| `prototipo/roteador-v0.4/` | Roteador, guarda, desliga-rota, variantes com conferência e `testa-roteador.cjs` (12 casos) |

As transcrições completas das sessões de teste não foram incluídas: são grandes e repetem o código do projeto.

---

## Anexo A. Compactador candidato

Arquivo `prototipo/reduce-candidato-v0.4.cjs`. Não é o plugin: é referência para a próxima versão.

**Mudanças em relação ao `reduce.cjs` 0.3.3:**
- **Formatos novos:**
  - pytest parametrizado;
  - unittest com docstring (par de linhas);
  - `go test -v`: `=== RUN`, `PAUSE` e `CONT` como linhas neutras, e `--- PASS` indentado dos subtestes;
  - spec e TAP com Unicode e aspas;
  - jest, vitest e mocha (`✓ ✔ √`);
  - doctest do cargo.

  Mantém o registro TAP de 6 linhas da 0.3.3.
- **Prefixos aceitos:** `VAR=x`, `timeout N`, `cd DIR &&` e o sufixo `2>&1`.
- **Executores novos:** `npx jest`, `npx vitest`, `yarn`, `pnpm`, `bun`, `uv run pytest`, `tox` e `make test`.
- **Continuam recusados:** pipes e redirecionamentos.

| Medida | 0.3.3 | Candidato |
|---|---|---|
| Formatos reconhecidos (22 amostras) | 7 | 18 |
| Formas de comando elegíveis (34) | 14 | 27 |
| Tokens do corpus inteiro (92.394 sem plugin) | 57.475 (−37,8%) | 30.474 (−67,0%) |
| Outros executores (50.664) | 30.201 (−40,4%) | 3.357 (−93,4%) |
| Dialogue-flow (41.730) | 27.274 (−34,6%) | 27.117 (−35,0%) |

- **Garantia verificada** (`invariante.cjs`): nas 14 saídas compactadas, foram removidas 5.947 linhas, com **0
  violações**.
  - Só somem linhas de teste aprovado e metadados neutros (`=== RUN`, metadados TAP).
  - Falhas, avisos, skips e resumos ficam.
- **Ressalva:** isso melhora a cobertura, mas não muda a seção 5. Nas tarefas naturais, os comandos usam pipe, e nenhum
  compactador razoável deve mexer em saída já filtrada.

---

## Anexo B. Roteador de leitura (protótipo)

Os arquivos estão em `prototipo/roteador-v0.4/`, com README e testes (`node testa-roteador.cjs`: 12 casos, todos OK).

**Resumo do que foi testado:**

| Variante | Hooks | Texto injetado |
|---|---|---|
| `roteador` | `UserPromptSubmit` → `roteador.cjs` | "Orquestra: esta pergunta exige ler vários arquivos. Delegue a leitura a UM agente orquestra:leitor (passe a pergunta e os caminhos prováveis) e responda com base no relatório dele; leia você mesmo só o trecho que faltar." |
| `roteador_forte` | + `PreToolUse` (`Read\|Bash`) → `guarda.cjs`; + `SubagentStop` → `desliga_rota.cjs` | Motivo da negação: "Orquestra (roteador): nesta pergunta a leitura extensa fica com o subagente. Delegue a UM orquestra:leitor (pergunta + caminhos prováveis) e responda com o relatório dele. Para conferir um trecho, use Read com offset e limit de até 120 linhas." |
| `roteador_verifica` | Iguais ao forte | A dica e o motivo pedem "confira as 3 a 5 afirmações mais importantes do relatório com Read (offset e limit de até 60 linhas) antes de responder" |

Todas as variantes usam o leitor com `maxTurns: 15`.

**Para a v0.4:**
- usar o `roteador_forte`, com a frase "passe a pergunta e a raiz do repositório; não restrinja por extensão nem por
  pasta";
- ligar só com o principal Opus (R4);
- apagar a rota no `SessionEnd`.

---

## Anexo C. Erros apontados pelo juiz

Os erros que se repetiram entre os juízes mostram o que cada configuração deixa passar.

**Opus direto:** só deslizes leves.
- Aplica `TUNEL_MORTO` (404/502/503/504) a todos os métodos. Para `initialize` e `tools/list`, qualquer não-ok conta
  (`index.js:998`).
- Chama o túnel de ngrok, sem notar que o padrão é cloudflared "rápido" (`cli.py:99`).

**Sonnet direto:**
- Diz que todas as falhas do canal viram 503, mas o estouro de 170 s devolve 504 (`index.js:396`, `418`).
- Trata como inconsistência a docstring de `_batidas` (`canal.py:295`), que descreve de propósito o comportamento
  antigo.

**Opus + roteador forte:**
- Atribui o erro final a `index.js:1138`. Para `tools/call` é 1133–1136; `tools/list` e `initialize` usam a lista
  guardada (1125–1132).

**Sonnet + roteador forte:**
- Situa o Durable Object em `index.js:315-417`, mas a classe `Canal` vai de 339 a 456.
- Diz que o "despertar" é uma mensagem da Central. É um `Event` local, acionado pela sincronização (`painel.py:319-320`)
  ou pela ação local (`servidor.py:324`).
- Não diz que a espera de 10 s vale só para `tools/call`, `tools/list` e `initialize`.

**Sonnet + roteador forte, r2:**
- "Não há detecção por evento de rede" é falso: há o close op 8 (`canal.py:128-129`), o `recv` vazio (`canal.py:103`)
  e o `OSError`.

**Sonnet + roteador com conferência, r2 e r3:**
- Afirmam que a regra de escolha da Central não está no repositório. Ela está em `painel/src/index.js:982-1013`.
- Dizem que não há código que volte ao túnel quando o canal cai. `repassarCelular` faz isso (`index.js:995-1001`).
- `canal.py:194` citado como "25 s"; a linha fala em 4,5 s.

**Sonnet + leitor (forçado e 15 turnos):**
- Diz que o 503 "canal caiu" é seguro porque a chamada não chegou. Isso vale só para `SEM_CONFIRMACAO`: o `CANAL_CAIU`
  pode ocorrer depois do `ok` (`index.js:417`).
- Atribui à Central o "acordar" de `servidor.py:324-325`, que é a ação local "sincronizar".

**Haiku direto:**
- Diz que `tools/call` falha na hora, mas ele está em `ESPERAM` (`index.js:981`).
- Confunde a sincronização com o despertar.

**Opus + leitor forçado / Sonnet + leitor:**
- Linha errada para a classe `Canal` (`index.js:339`).
- Falsa inconsistência em `canal.py:14`.
- Omitem `/conectar`, o código 4002 e o 504.
