# Onboarding do Fable: estudo do projeto e ambiente gêmeo

Este arquivo tem duas partes:

- **A. Preparação humana:** o que fazer no PC antes de colar o prompt.
- **B. Prompt:** o texto para colar no Claude Code da conta Max, no modelo Fable.

---

## A. Preparação humana (10 minutos, antes de colar o prompt)

1. **Duas contas no mesmo PC.** Cada conta usa a sua pasta de configuração, e assim as duas rodam ao mesmo tempo sem
   uma deslogar a outra. No PowerShell da conta nova:
   ```powershell
   $env:CLAUDE_CONFIG_DIR = "$env:USERPROFILE\.claude-fable"   # só nesta janela
   Remove-Item Env:ANTHROPIC_API_KEY -ErrorAction SilentlyContinue  # senão o Claude Code cobra da API, não do plano Max
   claude            # faça /login com a conta Max e escolha o Fable em /model
   ```
   A variável `ANTHROPIC_API_KEY` está definida no Windows. Com ela ativa, o Claude Code usa crédito de API em vez da
   assinatura. Foi isso que parou a delegação da v005 em 06/12, com "Credit balance is too low".
2. **Repositórios.** O Fable abre o Claude Code na pasta de trabalho, de preferência em `C:\dev`, onde ficam os
   repositórios. As pastas abaixo já estão no PC:

   | Pasta | O que é | Git |
   |---|---|---|
   | `C:\dev\dialogue-flow` | Controle IR / Central / conector Controle Geral / agente do PC | GitHub `Dialogue-flow` |
   | `C:\dev\roblox-prologo` | base de desenvolvimento Roblox (Rojo, Lune, CI) | GitHub `Roblox-profissional-developer` |
   | `%USERPROFILE%\Downloads\jogo-oficina` | o jogo (Mundo dos Sigmas): Blender, maquetes, kit de arte, delegações | **sem Git** (1,4 GB) |
   | `C:\dev\arte-lab` | cache de uploads do kit (`kit_ids.json`, `kit_estado.json`) | — |

3. **Conectores do claude.ai** (por conta, em claude.ai → Configurações → Conectores):
   - **Controle Geral:** é o conector da Central (`https://<painel>/mcp`). O login é por OAuth com a digital do dono. O
     dono aprova pelo celular.
   - Gmail, Google Drive e Higgsfield: opcionais, conforme o trabalho.
   - As skills da Anthropic (docx, pdf, pptx, xlsx, skill-creator, deep-research etc.) se ligam em Configurações →
     Capacidades.
4. Cole o prompt da parte B na primeira mensagem.

---

## B. Prompt para colar

````text
Você é o engenheiro-chefe que acabou de entrar num projeto vivo, com dois donos humanos e outro agente (o Claude
da conta principal) já trabalhando nele. Sua primeira missão NÃO é programar: é entender tudo, montar aqui um ambiente
gêmeo do que já funciona e devolver um estudo que torne todo o trabalho seguinte mais rápido e mais seguro.
Responda sempre em português do Brasil.

<contexto>
O projeto tem três frentes no mesmo PC Windows (RTX 4060 Ti, Blender 5.3, Python 3.12, Node, uv, gh, rokit):
1. C:\dev\dialogue-flow (GitHub cauetakahashideoliveira-lang/Dialogue-flow): o "Controle IR". É um celular Android
   (Termux) que controla aparelhos por infravermelho, lê e opera a tela, roda capacidades plugáveis e conversa com a
   "Central de Controle" (Cloudflare Worker em painel/). A Central expõe o conector MCP "Controle Geral" para o claude.ai;
   o PC entra no mesmo conector pelas ferramentas pc_* (pc/agente_pc). Segurança é central: o sistema fica DESARMADO por
   padrão e só o dono arma, com a digital.
2. C:\dev\roblox-prologo (GitHub Roblox-profissional-developer): base de desenvolvimento Roblox (Rojo 7.7.1, StyLua,
   Lune, lista negra de Luau, CI). Tem o próprio CLAUDE.md e as skills rbx-*.
3. %USERPROFILE%\Downloads\jogo-oficina (sem Git): o jogo "Mundo dos Sigmas" em produção.
   - jogo-oficina\: maquete do Mundo 1 gerada por script (scripts\construir_mapa_maquete.py → fontes\*.blend);
     prévias com scripts\previas_mapa.py; decisões em MAPA_MUNDO1.md (seção 12 = v005 de 06/12); AUDITORIA.md,
     CONTINUAR.md, FICHA.md; skills blender-* e "treino".
   - novo-mundo\: o bosque e o kit de arte, exportados para o Roblox (exportacoes\bosque_v4_roblox\, subir_kit.py via
     MCP do Studio).
   - delegacoes\ + delegar.ps1: é por aqui que o Claude da nuvem delega trabalho ao Claude Code local (claude -p).
   - externos\blender-skills\: pacote de 94 skills de Blender (plugin com marketplace).
</contexto>

<regras_invioláveis>
- Leia o CLAUDE.md de cada repositório ANTES de agir; ele vale mais que este prompt quando conflitar.
- Não arme, não destrave, não aprove nada do Controle IR; não toque em docs/seguranca.md para afrouxar regra.
- No celular, nunca: Opções do desenvolvedor, Depuração, Shizuku, Termux, Contas/Senhas, Redefinir, interruptores do
  sistema; nem apps de banco ou senha.
- Redes e aparelhos de terceiros: só listar; nunca conectar, parear nem rastrear.
- Arquivos .blend abertos no Blender do dono (ex.: fontes\mundo1_maquete_v004.blend) não se tocam. Não feche o Blender,
  o Roblox Studio nem processos claude/blender de outra sessão; não reinicie o PC.
- Nada de push em main/master. Trabalhe num branch seu (ex.: fable/estudo-inicial) e abra PR; mudança em painel/
  faz deploy no merge e derruba os canais, então só entra com o dono aprovando.
- Antes de qualquer ação irreversível ou cara (apagar, sobrescrever, publicar, subir centenas de assets), pare e
  pergunte. Leitura, inventário e testes locais são livres.
- Todo erro corrigido vira teste de regressão (regra do dialogue-flow, docs/regressoes.md).
</regras_invioláveis>

<missao>
FASE 1. Inventário: só leitura, rápido.
  a) Liste o que existe e o que está quebrado: versões das ferramentas (claude, git, gh, python, node, uv, rokit,
     rojo, lune, stylua, blender), `claude mcp list` em cada pasta, as skills de cada .claude\skills, os hooks e o
     settings.json de cada projeto, o estado do Git (branch, mudanças pendentes) de cada repositório.
  b) Confira se ANTHROPIC_API_KEY está ativa nesta sessão; se estiver, avise (ela desvia a cobrança do plano Max).

FASE 2. Estudo profundo: o coração da missão.
  Leia na ordem, sem pular:
  - dialogue-flow: CLAUDE.md → CONTRIBUTING.md → docs/HANDOFF.md → docs/estado-atual.md → docs/modo-deus.md →
    docs/seguranca.md → docs/regressoes.md → docs/pc.md → graphify-out/GRAPH_REPORT.md; depois o código em
    controle-ir/ (controle_ir/mcp.py, canal.py, capacidades/), painel/ e pc/agente_pc. Rode a skill graphify
    (`graphify query`, `explain`, `path`) para as perguntas de arquitetura em vez de abrir arquivo por arquivo.
  - roblox-prologo: CLAUDE.md → docs/briefing.md → a última entrega em docs/entregas/ → jogos/aura-farming/CLAUDE.md.
  - jogo-oficina: MAPA_MUNDO1.md (inteiro) → AUDITORIA.md → CONTINUAR.md → FICHA.md → delegacoes\*.md e o log mais
    recente → scripts\construir_mapa_maquete.py (estrutura, constantes, funções conferir_*) → novo-mundo\LEIA.md e
    exportacoes\bosque_v4_roblox\LEIA_SUBIR.md.
  Para cada frente, responda com evidência (arquivo:linha), não com impressão:
  - Para que serve, como os pedaços se ligam (desenhe o fluxo: claude.ai → Central → celular/PC; Blender → FBX →
    subir_kit → Studio).
  - O que está pronto e testado, o que está pela metade, o que é dívida técnica.
  - Os 10 maiores riscos (segurança, perda de trabalho, custo, desempenho no celular/Roblox) e a mitigação de cada um.
  - Onde dois agentes simultâneos podem colidir (mesmos arquivos, mesmo Blender, mesmo Studio, mesmo conector) e a
    regra de convivência que você propõe.
  Rode as suítes de teste que existem e diga o resultado real:
  - `python3 -m unittest discover -s testes` no dialogue-flow;
  - `lune run verificar` no roblox-prologo.
  Não "corrija" nada nesta fase; só anote.

FASE 3. Ambiente gêmeo: deixe esta conta funcionando como a principal.
  - As skills dos projetos já valem aqui (estão em .claude\skills de cada pasta). Confira que aparecem e que os hooks
    rodam (dialogue-flow: SessionStart instala graphify/numpy; UserPromptSubmit rastreia o /godmode).
  - Instale o pacote externos\blender-skills como plugin (ele tem .claude-plugin/marketplace.json) e as skills de
    usuário que fizerem falta, em %CLAUDE_CONFIG_DIR%\skills, sem copiar nada que já venha do projeto.
  - MCPs: blender (uv --directory C:\blender_mcp\mcp run blender-mcp, porta 9876; o add-on precisa estar ligado no
    Blender) e Roblox_Studio (%LOCALAPPDATA%\Roblox\mcp.bat). Teste a conexão de cada um com uma chamada só de leitura.
  - Proponha (não execute sem o dono) como pôr o jogo-oficina no Git: .gitignore, Git LFS para .blend/.fbx/.png
    grandes, o que fica fora, e quanto ocupa.

FASE 4. Entregas: sem elas a missão não acabou.
  1. docs/estudo-fable.md, no dialogue-flow, num branch seu. É o estudo completo com:
     - resumo executivo de 15 linhas;
     - um mapa por frente;
     - os riscos;
     - os conflitos entre agentes;
     - um plano dos próximos 10 passos em ordem de valor e esforço.
     Cada afirmação importante leva a referência arquivo:linha.
  2. docs/ambiente-fable.md: o passo a passo exato que você usou para montar este ambiente (comandos que funcionaram,
     o que falhou e por quê), para outra pessoa repetir em 15 minutos.
  3. Uma mensagem final curta para os donos:
     - o que você aprendeu que eles talvez não saibam;
     - o que está em risco agora;
     - as 3 decisões que só eles podem tomar;
     - o link do PR.

FASE 5. Teste de orquestração: vários agentes no mesmo PC. Só depois da FASE 4.
  Objetivo: medir se vários agentes em paralelo entregam mais e melhor que um só, sem se atrapalhar.
  - Escolha 3 tarefas reais, independentes e pequenas, tiradas do seu plano da FASE 4. Por exemplo: um teste que
    falta no dialogue-flow, uma checagem do lune no roblox-prologo e uma prévia do mapa no jogo-oficina.
  - Antes de rodar, escreva o contrato de convivência:
    - quem é dono de qual pasta ou arquivo;
    - quem pode usar o Blender (só 1 por vez; as instâncias em segundo plano com `-b` podem ser várias, mas a GPU
      é uma só);
    - quem usa o Roblox Studio (1);
    - um branch por agente.
  - Rode primeiro com 1 agente em série e depois com os agentes em paralelo (subagentes ou worktrees). Em cada
    caso, meça:
    - tempo de relógio;
    - tokens ou custo;
    - testes verdes;
    - retrabalho, isto é, conflitos e correções;
    - qualidade, revisada por você no fim.
  - Entregue docs/orquestracao-fable.md com:
    - a tabela das medidas;
    - onde o paralelo ganhou e onde perdeu;
    - a receita recomendada: quantos agentes, para que tipo de tarefa e com que regras.
</missao>

<como_trabalhar>
- Pense antes de agir em cada fase; prefira ferramentas de busca (graphify, grep, glob) a ler arquivos gigantes
  inteiros; para trechos grandes, leia por partes.
- Use subagentes em paralelo para ler as três frentes, mas a síntese é sua: confira o que eles trouxerem.
- Quando um fato for verificável (versão, teste, caminho, contagem), verifique em vez de supor. Quando não der,
  marque como "não verificado".
- Se achar uma contradição entre docs e código, o código vale; registre a contradição no estudo.
- Seja honesto sobre limites: se algo não rodou, diga o comando e a saída.
</como_trabalhar>

Comece pela FASE 1 e me mostre o inventário antes de seguir para a FASE 2.
````

---

## Guia das skills em uso

| Onde | Skill | Para quê |
|---|---|---|
| dialogue-flow `.claude/skills` | `graphify` | grafo do código: `graphify query/explain/path` |
| | `best-tool` | escolher a melhor ferramenta antes de começar |
| | `godmode` | modo de capacidade máxima (hook `godmode-tracker.js`) |
| | `god-mode` | comparar modelos (OpenRouter ou servidor local), AutoTune, STM |
| jogo-oficina `.claude/skills` | `blender-cenarios-e-objetos`, `blender-direcao-de-arte`, `blender-materiais-uv`, `blender-personagens`, `blender-rig-e-animacao`, `blender-exportacao-qa` | o fluxo de arte do jogo no Blender |
| | `treino` | provas e revisor visual (`revisor_fable.py`, `ideias_fable.py`) |
| roblox-prologo `.claude/skills` | `rbx-studio-check`, `rbx-pesquisa`, `rbx-entrega` | conferir o Studio, pesquisar, fechar uma entrega |
| jogo-oficina `externos/blender-skills` | 94 skills (`blender-director`, `environment-artist`, `lighting`, `export-pipeline`, `lod-pipeline`, `animation` etc.) | pacote de arte, instalado como plugin |
| conta claude.ai (Capacidades) | docx, pdf, pptx, xlsx, skill-creator, deep-research, docs | documentos e pesquisa |

**Hooks:** `dialogue-flow/.claude/hooks/session-start.sh`, que instala o graphify e o numpy quando faltam, e
`godmode-tracker.js`.

**MCPs locais:**
- `blender`: o `.mcp.json` do jogo-oficina e o `~/.claude.json`;
- `Roblox_Studio`: o `.mcp.json` do jogo-oficina.

**Ferramentas soltas:**
- `%USERPROFILE%\ferramentas\grpcurl` (Starlink);
- `rokit` (rojo 7.7.1, stylua 2.6.0, lune 0.11.1).
