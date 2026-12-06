# Briefing para montar o prompt do Fable

**Para quem lê (ChatGPT):** este documento NÃO é o prompt. É a explicação completa do que o dono quer, para você
escrever o prompt final do Fable, o modelo mais avançado da Anthropic, que roda no Claude Code. Use tudo daqui.
Organize como achar melhor e devolva um prompt único, pronto para colar.

---

## 1. Onde e como o Fable vai rodar (leia antes de tudo)

- O Fable roda **dentro de uma sessão do Claude Code que já está aberta no PC do dono**, um Windows (usuário
  `felip`, RTX 4060 Ti), com a conta Max do desenvolvedor parceiro. Os repositórios já estão baixados no PC.
- A sessão **já tem tudo ligado**: lê e escreve arquivos, roda comandos sozinha, usa os MCPs (Blender e Roblox
  Studio), as APIs, os plugins e as skills de cada repositório.
- **O prompt não pode mandar o humano abrir CMD, PowerShell ou terminal, nem rodar comando à mão.** Uma versão
  anterior trazia um bloco de PowerShell "para o humano". O Fable tentou executar aquilo e confundiu todo mundo.
  Tudo o que precisar ser rodado, o próprio Fable roda na sessão.
- Ele tem **autonomia completa no PC**: instala, configura, baixa, cria ferramentas e mexe no que precisar para o
  projeto andar. Só pergunta antes de 3 coisas:
  - gastar dinheiro;
  - mudar a identidade visual ou criativa do jogo;
  - fazer algo claramente irreversível ou perigoso (ver seção 7).

## 2. O que o dono quer, em uma frase

Que o Fable **entenda o projeto inteiro de verdade**, **monte o melhor ambiente possível**, com todas as skills,
ferramentas e memória funcionando e verificadas, **corrija os erros que já existem** e, a partir daí,
**continue o trabalho principal do jogo** em sessões longas e tranquilas, de várias horas seguidas, sem
retrabalho e gastando pouco token.

## 3. O foco: o jogo, não o sistema da casa

- **Trabalho principal:** o jogo de Roblox **"Mundo dos Sigmas" / Aura Farming**.
  - A arte e o mapa são feitos no Blender, e o código e a publicação no Roblox Studio.
  - É aqui que o Fable deve trabalhar daqui para frente.
- **O repositório Dialogue-flow** (o sistema da casa: celular, Central de Controle, conector "Controle Geral" e
  agente do PC) foi colocado lá **só para o Fable entender os poderes que tem**:
  - quais ferramentas e acessos existem;
  - como o PC e o celular são controlados;
  - quão poderoso o conjunto é.

  Ele deve estudar esse repositório para conhecer o terreno e aproveitar as ferramentas, mas **não é o foco de
  trabalho**.

## 4. As etapas que o prompt deve pedir, em ordem

### 4.1 URGENTE e primeiro: graphify instalado e grafos montados

- O **graphify** transforma uma pasta (código, documentos, imagens) num grafo de conhecimento consultável.
  - Comandos: `graphify query "<pergunta>"`, `graphify explain "<nó>"` e `graphify path "A" "B"`.
  - Ele gera `graphify-out/GRAPH_REPORT.md` e `graph.json`.
  - **Reduz muito o uso de tokens:** em vez de ler dezenas de arquivos, o agente pergunta ao grafo.
- **Pacote:** `graphifyy` no PyPI (https://pypi.org/project/graphifyy/). Documentação: https://docs.graphify.com.
  A skill já está no repositório, em `Dialogue-flow/.claude/skills/graphify/SKILL.md`.
- **Atenção:** o hook que instala o graphify sozinho (`.claude/hooks/session-start.sh`) **só roda na nuvem**. No PC
  do dono ele sai sem fazer nada. Por isso o Fable precisa instalar o graphify no Windows ele mesmo
  (`uv tool install graphifyy`).
- **Hoje só o Dialogue-flow tem grafo.** O Fable deve gerar e manter grafos também de:
  - a base Roblox;
  - a pasta do jogo (`jogo-oficina`: scripts, documentos de decisão e skills).
- **REGRA ABSOLUTA, para valer em toda sessão futura:** antes de abrir arquivos para entender código ou
  arquitetura, **consultar o grafo primeiro** e só abrir os arquivos que o grafo apontar. Depois de mudanças
  grandes, **atualizar o grafo** (`graphify <pasta> --update`). Essa regra deve ir:
  - para o CLAUDE.md de cada repositório;
  - para a memória global da conta.

### 4.2 Compreensão total do projeto

- Ler e entender as **três frentes** (seção 6): código, histórico, decisões já tomadas, medições, regras e gostos
  do dono.
- Usar subagentes em paralelo, um por frente, e fazer a síntese ele mesmo. Cada afirmação importante deve trazer a
  referência arquivo:linha.
- O resultado vira um **documento de estudo** salvo no repositório. Ele contém:
  - o mapa de cada frente;
  - os fluxos (Blender → FBX → Roblox; Claude da nuvem → delegação → Claude Code local; Central → celular/PC);
  - o que está pronto, o que está pela metade e as dívidas técnicas;
  - os riscos;
  - as contradições entre documentação e código;
  - os próximos passos, em ordem de valor.

### 4.3 Pesquisa profunda de skills, ferramentas e modelos

- **Ponto mais importante para o dono.** A partir do estudo dos arquivos, dos jogos e das finalidades, o Fable deve
  **pesquisar na internet, com o próprio julgamento**:
  - skills do Claude Code;
  - plugins e marketplaces;
  - servidores MCP;
  - bibliotecas;
  - ferramentas de Blender e de Roblox;
  - modelos (inclusive locais, no Ollama);
  - métodos de trabalho e raciocínio que sirvam a ESTE projeto.

  O dono acredita que o Fable vai achar coisas em que ninguém pensou ainda.
- **Áreas para cobrir, no mínimo:**
  - modelagem e arte estilizada no Blender;
  - otimização de malha e LOD para o Roblox (o bosque tem 4 milhões de triângulos, e os contornos pesam);
  - animação e mocap para golpes;
  - combate com habilidade no Roblox (hitbox, esquiva, parry, máquina de estados de boss);
  - sistemas de RPG (atributos, níveis, árvore de habilidades);
  - Luau, testes e CI no Roblox;
  - geração de terreno e mapas;
  - render e prévias;
  - memória e contexto de agentes;
  - orquestração de vários agentes;
  - redução de custo de tokens.
- **Baixar e instalar tudo o que for útil** e **verificar que funciona**: cada skill aparece e é usada, cada MCP
  conecta e responde a uma chamada de teste. Ferramenta instalada e não testada não conta.
- Fontes de referência:
  - skills oficiais: https://github.com/anthropics/skills;
  - documentação do Claude Code (skills, plugins, MCP, hooks, memória e subagentes): https://code.claude.com/docs;
  - referência da API do Roblox para agentes: https://create.roblox.com/docs/llms.txt.

### 4.4 Criar ferramentas novas

- Onde faltar alguma coisa, **usar a inteligência dele para estruturar ferramentas novas**: skills próprias,
  scripts, MCPs e automações, documentadas e testadas.
- Exemplos do que já existe e pode servir de modelo:
  - o gerador da maquete;
  - o `subir_kit.py`, que sobe a arte para o Roblox;
  - a "fábrica de agentes" da base Roblox;
  - a skill `treino`, de refino visual com revisor.

### 4.5 Caça e correção de erros que já existem

- Rodar todos os testes e verificações dos repositórios. Achar os problemas que já existem e **corrigir na raiz**,
  para que não voltem.
- Regra da casa: **todo erro corrigido vira teste de regressão**. O teste precisa falhar sem a correção, entra no
  CI e ganha uma linha na tabela `docs/regressoes.md`.

### 4.6 Memória e "treinamento" do agente

- O dono dá muita importância a isso. O Fable deve organizar a memória para que **toda sessão futura já comece
  sabendo**:
  - as regras;
  - os gostos do dono;
  - o estado do projeto;
  - a regra do grafo.
- Para isso, deve usar:
  - o CLAUDE.md de cada repositório;
  - a memória global da conta;
  - skills de procedimento, como a `treino`;
  - documentos de passagem de bastão.
- Deve propor e montar a melhor forma de **aprender com cada sessão**, sem precisar reexplicar o projeto.

### 4.7 Ambiente para trabalhar horas seguidas

- Deixar tudo pronto para sessões longas e fluidas. O Fable deve:
  - escolher o modelo certo por tarefa (Fable para decidir e sintetizar, modelos menores para tarefa repetitiva);
  - usar subagentes em paralelo onde ajudar;
  - criar travas para recursos que só um usa por vez (o Blender com interface, o Roblox Studio, a placa de vídeo em
    render pesado);
  - abrir um branch por agente;
  - medir o custo.
- O dono quer **testar vários agentes ao mesmo tempo neste PC**. O Fable deve medir se o paralelo rende mais que um
  agente só: tempo, custo, testes que passam e retrabalho. Depois, recomendar a receita.

## 5. O que o Fable entrega no fim da configuração

1. Os grafos do graphify das três frentes, e a regra "grafo primeiro" escrita no CLAUDE.md e na memória.
2. O estudo completo do projeto (seção 4.2).
3. A lista de skills, ferramentas e MCPs **pesquisados, instalados e verificados**, com o porquê de cada um e o que
   ficou de fora.
4. As ferramentas novas que criou.
5. Os erros encontrados e corrigidos, com os testes de regressão.
6. A memória organizada e o protocolo de trabalho longo e de vários agentes.
7. Uma mensagem curta ao dono:
   - o que aprendeu que o dono talvez não saiba;
   - os riscos atuais;
   - as decisões que só o dono pode tomar.

Em seguida, ele **retoma o trabalho do jogo** de onde parou (seção 6c).

## 6. Contexto do projeto (com links e caminhos)

### 6a. Base Roblox: `C:\dev\roblox-prologo`

- GitHub: https://github.com/cauetakahashideoliveira-lang/Roblox-profissional-developer
- Rojo 7.7.1 leva os scripts do Git ao Studio. A verificação é `lune run verificar` (StyLua e lista negra de Luau)
  com CI.
- Skills: `rbx-studio-check`, `rbx-pesquisa` e `rbx-entrega`. A fábrica de agentes fica em `ferramentas/fabrica` e
  `docs/fabrica.md`.
- Jogo: `jogos/aura-farming/` (tem CLAUDE.md próprio). Entregas: `docs/entregas/`.
- MCP do Roblox Studio: `%LOCALAPPDATA%\Roblox\mcp.bat`.

### 6b. Sistema da casa (só para conhecer o poder): `C:\dev\dialogue-flow`

- GitHub: https://github.com/cauetakahashideoliveira-lang/Dialogue-flow
- Comece por `CLAUDE.md`, `docs/HANDOFF.md` (arquitetura e histórico), `docs/estado-atual.md` (diário),
  `docs/seguranca.md`, `docs/pc.md` (agente do PC) e `docs/modo-deus.md` (visão).
- **Partes:**
  - celular Android com o serviço Controle IR: infravermelho, leitura e operação da tela, capacidades plugáveis;
  - Central de Controle, um Cloudflare Worker que expõe o conector MCP "Controle Geral";
  - agente do PC: as ferramentas `pc_*`, com comandos, arquivos, tela, mouse e teclado.
- O **Claude da nuvem** (a conta principal) opera este mesmo PC por esse conector. Comandos podem aparecer sozinhos
  no PC: é o outro agente trabalhando.
- Skills do repositório: `graphify`, `best-tool`, `godmode` e `god-mode`.

### 6c. O jogo em produção: `%USERPROFILE%\Downloads\jogo-oficina` (ainda SEM Git, 1,4 GB)

- **`jogo-oficina\`:** o Mundo 1 é gerado por código no Blender 5.3.
  - `scripts\construir_mapa_maquete.py` gera `fontes\mundo1_maquete_vNNN.blend`, e `scripts\previas_mapa.py` gera as
    prévias.
  - A versão atual, a **v005**, foi aprovada pelo dono em 06/12. As decisões estão na seção 12 do `MAPA_MUNDO1.md`:
    - o monte é grandioso: tem 10,9 alturas de casa;
    - a cidade tem 240 casas pequenas;
    - a chegada tem dois terraços, de Ø 130 e Ø 190;
    - há o Jardim do Rei;
    - a Roda dos Ofícios é baixa e as galerias são simples.
  - Leia também `FICHA.md` (unidades: 1 stud = 0,28 m, grade de 8 studs, avatar de 5 studs), `CONTINUAR.md` e
    `AUDITORIA.md`.
- **Próximos passos já combinados:**
  - aumentar para 250–350 casas;
  - suavizar a encosta do monte, que ficou com cara de "bolo em camadas";
  - detalhar o spawn e o Jardim do Rei;
  - fazer uma rodada sobre a utilidade de cada ilha.
- **`novo-mundo\`:** o bosque estilizado.
  - O kit tem 70 peças para o Roblox e fica em `exportacoes\bosque_v4_roblox\`.
  - Está pendente reduzir os contornos, sem perder qualidade, e subir de novo.
  - Há um teste de 3 árvores no Studio que funcionou.
- **Skills locais:** `blender-*` (cenários, direção de arte, materiais, personagens, rig e animação, exportação) e
  `treino` (refino visual).
- **Pacote externo:** `externos\blender-skills`, com 94 skills de Blender, instalável como plugin.
- **MCP do Blender:** `C:\blender_mcp`, porta 9876.
- **Delegação:** `delegacoes\` e `delegar.ps1` são como o Claude da nuvem manda tarefas ao Claude Code local, com o
  pedido em `.md` e o resultado em `.json`.
- **O design em discussão**, para guiar a pesquisa de skills:
  - 7 atributos (força, resistência, saúde, sorte, intelecto…), um RPG completo;
  - níveis e um mapa de habilidades caminhável, o "Santuário Interior", aberto pela meditação;
  - templos de treino passivo e o Santuário dos Espíritos, onde espíritos de aura lutam com o jogador;
  - templos que se desbloqueiam;
  - depois, bosses com combate de habilidade;
  - animações próprias, feitas no Blender ou com mocap.
- **Filosofia do dono:** qualidade acima de volume, nada de "excesso de efeito e explosão", poderes muito
  personalizados, e ele quer participar de cada etapa criativa.

### 6d. A máquina

- Ferramentas instaladas:
  - Blender 5.3, com render pelo OptiX na RTX 4060 Ti de 8 GB;
  - Python 3.12, uv, Node, git, gh e rokit (rojo, stylua, lune);
  - Roblox Studio;
  - Ollama, com um modelo local;
  - n8n em localhost:5678.
- Antivírus: é o Microsoft Defender. Não contornar.
- **Cobrança:** existe uma `ANTHROPIC_API_KEY` no Windows, usada de propósito pelos donos na delegação e na fábrica
  de agentes. O crédito dessa chave acabou em 06/12. A sessão do Fable deve rodar pela **assinatura Max**: o Fable
  confere com `/status` e resolve sozinho, sem mandar o humano rodar nada.

## 7. Limites que o prompt deve manter (mesmo com autonomia total)

- O CLAUDE.md de cada repositório vale mais que o prompt.
- Segurança do sistema da casa:
  - nunca armar, destravar ou aprovar nada pelo conector;
  - no celular, nunca entrar em Opções do desenvolvedor, Depuração, Shizuku, Termux, Contas, Senhas e Redefinir;
  - nunca usar app de banco ou de senha;
  - redes e aparelhos de terceiros: só listar.
- Não fechar nem mexer em programas que o dono esteja usando: o Blender aberto, o Roblox Studio e o
  `.blend` aberto sem salvar. Não reiniciar o PC. Não usar mouse e teclado enquanto o dono usa o PC; preferir o
  Blender em segundo plano (`-b`), os MCPs e os scripts.
- Git:
  - um branch por agente, com PR;
  - nada direto em main;
  - mudança no painel da Central só entra com aprovação do dono, porque faz deploy.
- Antes de apagar ou sobrescrever, fazer backup. Para subir centenas de assets no Roblox, perguntar antes.

## 8. Pedido final ao ChatGPT

Monte um prompt único, em português do Brasil, que:
- deixe claro que o Fable já está numa sessão ativa no PC, sem nenhum passo manual para o humano;
- ponha o graphify como **primeira tarefa** e "grafo primeiro" como **regra absoluta e permanente**;
- peça a compreensão total, a pesquisa profunda e a instalação **verificada** de skills, ferramentas e modelos, a
  criação de ferramentas novas, a correção de erros com teste de regressão, a memória organizada e o ambiente para
  trabalhar horas seguidas e com vários agentes;
- mantenha o foco no **jogo** e use o Dialogue-flow só como mapa de poderes;
- defina as entregas da seção 5 e os limites da seção 7;
- peça mensagens curtas de progresso a cada etapa e que, no fim, ele retome o trabalho do jogo.
