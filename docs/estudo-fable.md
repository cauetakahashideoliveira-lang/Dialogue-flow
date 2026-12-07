# Estudo do ecossistema (onboarding do Fable, 06/12/2026)

Leitura das frentes dos donos, feita por uma sessão do Claude Code na nuvem que operou o PC pelo conector Controle
Geral. O que está aqui foi lido ou medido; o que é dedução está marcado como "inferência". A leitura profunda do
`dialogue-flow` e da base Roblox foi interrompida a pedido do dono antes do relatório: essas duas frentes trazem só o
que foi conferido diretamente (testes, versões, estado do Git). A pasta do jogo (`jogo-oficina`) foi lida por inteiro.

Caminhos do PC começam por `%USERPROFILE%` ou `C:\`. `arquivo:45` quer dizer linha 45.

## Resumo executivo

1. São três frentes: Controle IR e Central (este repositório), base Roblox do jogo Aura Farming, e a arte do Mundo dos
   Sigmas feita no Blender por código (pasta `jogo-oficina`, fora do Git).
2. Os testes passam: `unittest` deste repositório (353 testes, 1 pulado, 72 s), e2e da Central (88 verificações, 2 min 35 s) e
   `lune run verificar` da base Roblox (10 de 10 etapas, 344 de 344 testes de lógica, 0,9 s).
3. A maquete aprovada é a v005 (06/12). Ela é gerada por um script de 3.316 linhas em cerca de 25 s e não lê nenhum
   arquivo externo; cada prévia leva de 16 a 26 s.
4. A pasta do jogo tem 2.645 arquivos e 1.463 MB, sem Git e sem cópia fora do disco C:. O texto-fonte soma cerca de 2 MB.
5. O Blender do dono está aberto com a v004 não salva desde 30/11. O gerador começa apagando a cena: se rodar dentro
   desse Blender, o trabalho não salvo some.
6. O Claude Code do PC só funcionava pela chave de API, e a chave ficou sem crédito em 06/12. Sem a chave não havia
   login de assinatura. O atalho novo resolve isso depois de um `/login` do dono.
7. A delegação da v005 custou US$ 11,33 em 48 minutos e caiu por falta de crédito. Não há teto de custo no `delegar.ps1`.
   Correção de 07/12: com a delegação do bosque (US$ 5,14), o dia somou US$ 16,47. A bateria de 07/12 corrigiu a rota
   da delegação (veja Fluxos); o teto de custo continua faltando.
8. Esta sessão de estudo custaria US$ 60,57 a preço de API (medido às 17h50); sem cache de prompt seriam US$ 680. Ela
   rodou no plano da conta, não na chave.
9. O PC roda código que não está no ramo principal: o agente do PC 1.0.4 vem de um branch sem PR, e o worktree
   `C:\dev\roblox-prologo` tem 27 mudanças sem commit. Detalhes da auditoria de 07/12:
   - o PC roda `379c4ab` em HEAD destacado, ancestral do `claude/sharp-newton-go3tb0` (hoje `fb0d619`);
   - o PR 36 (1.0.3) está aberto desde 29/11, com CI verde, e conflita com esse branch em `docs/estado-atual.md`;
   - um `pc_atualizar` sem `ref` rebaixa o PC para a 1.0.2 e volta a bloquear o `pc_tela`.
10. O n8n caiu em 06/12 porque rodava dentro de uma janela minimizada do Terminal. A tarefa agendada passou a iniciar
    sem janela.
11. O modelo local (Ollama, `qwen2.5-coder:7b`) gera 54,8 tokens por segundo e ocupa 4,7 dos 8 GB da placa por 30
    minutos depois de usado: disputa memória com o render.
12. O bosque tem 4,07 milhões de triângulos; os contornos são 45,9% disso. Nada da pasta foi medido no Studio.
13. O ambiente gêmeo do Fable está pronto no PC: lançador, três atalhos, MCPs do Blender e do Studio testados, 94 skills
   de Blender sem o servidor de terceiros, regras globais e travas. Passo a passo em `docs/ambiente-fable.md`.
14. As regras de convivência entre agentes estão em `docs/convivencia-agentes.md`.
15. Três decisões são só dos donos: pôr o jogo no Git (e pagar ou não por LFS), assinatura ou chave de API, e manter
    este repositório público.

## Mapa por frente

### dialogue-flow (este repositório, público)

- Serviço do celular `controle_ir` 1.0.129 (`controle-ir/controle_ir/__init__.py:2`), Central em `painel/` (Cloudflare
  Worker) e agente do PC em `pc/agente_pc`. Arquitetura e regras em `CLAUDE.md`, `docs/seguranca.md` e `docs/pc.md`.
- Testes rodados na nuvem em 06/12: `python3 -m unittest discover -s testes` (353 testes, 1 pulado, 72 s) e
  `npm run test:e2e` em `painel/` (`painel/package.json:12`; 88 verificações, 2 min 35 s). Esses números valem para
  `cfcc867`. Os 30 testes do agente 1.0.4 nunca rodaram no CI; rodados na auditoria de 07/12, passaram.
- Pela metade: o PC roda o agente 1.0.4 a partir do branch `claude/sharp-newton-go3tb0`, que não tem PR; há um PR
  aberto com a versão 1.0.3.
- A auditoria C de 07/12 leu o serviço do celular e a Central (anexo `docs/estudio/engenharia-geral/auditoria/C-casa.md`
  no repositório Roblox). Para perguntas de arquitetura, use o grafo (`graphify query`).

### Base Roblox (`Roblox-profissional-developer`, privado)

- `lune run verificar` passa na nuvem: 10 de 10 etapas e 344 de 344 testes de lógica. O CI instala o Rokit 1.2.0
  (`.github/workflows/verificar.yml:47-50`).
- Fábrica de agentes: teto total por `FABRICA_TETO_USD` (padrão 80) e reserva do pior caso antes de cada chamada
  (`ferramentas/fabrica/fabrica.py:25-26`). Gasto real de 26/11: US$ 12,63 em 7 rodadas
  (`docs/estudio/gastos/2026-11-26-p2.md`) e US$ 13,08 em outra sessão do mesmo dia.
- No PC: o clone `C:\dev\roblox` está 65 commits atrás do ramo padrão; `C:\dev\roblox-prologo` é um worktree em commit
  solto, com 27 mudanças sem commit; sobraram 3 worktrees da fábrica e a pasta `C:\dev\teste-p1`, abandonada.
- Um branch de 06/12 de outro agente (`ccr-0af22c3c-njjx3s`) guarda `.blend` e PNG no Git comum, sem LFS.

### jogo-oficina (arte no Blender, fora do Git)

- Tudo é gerado por código, com semente fixa. Frentes: maquete do Mundo 1 (ativa), árvores e bosque (exportados,
  envio começado: 7 de 70 peças) e peças da oficina (paradas).
- Gerador `scripts\construir_mapa_maquete.py`: saída definida nas linhas 43 a 47 (`RAIZ`, `VERSAO`, `BLEND`,
  `SEMENTE`); `main()` começa por `limpar()` (345-349, 3226) e roda ao carregar, sem guarda (3312); só salva o `.blend`
  em segundo plano (3313-3315); grava sempre o `medidas_<VERSAO>.json` (3304-3307).
- Prévias: `scripts\previas_mapa.py` (92 linhas) tenta OptiX, depois CUDA, depois CPU (37-51) e grava em
  `previas\<base>_<nome>.png` (86).
- Decisões do dono para a v005: seção 12 do `MAPA_MUNDO1.md` (232-266). Unidades e orçamento: `FICHA.md:15-40`.
- Pela metade: 240 casas (o alvo era de 250 a 350); só 2 das 18 prévias da pasta da v005 saíram do `.blend` final; a
  maquete não tem caminho de exportação para o Roblox; os documentos gerais ainda descrevem a v004.

### Outras pastas do PC

`C:\dev\arte-lab` (1,7 GB, em uso: `kit_ids.json` e `kit_estado.json`, não é Git), `C:\dev\biblioteca` (324 MB de
recursos CC0), `C:\dev\capturas` (288 MB), `C:\blender_mcp` (servidor MCP do Blender, 26 ferramentas, 18 de leitura).

## Fluxos

```
(1) claude.ai ou Claude Code -> conector Controle Geral -> Central (painel/) -> canal -> celular (controle_ir)
                                                                                    '-> PC (agente_pc, ferramentas pc_*)
(2) gerador .py -> blender -b -> .blend mestre -> exportar_* -> FBX + PNG -> subir_kit.py (Studio MCP)
                -> assets privados no Roblox -> montar_bosque.lua -> Workspace -> Play
(3) Claude da nuvem -> delegacoes\pedido_*.md -> delegar.ps1 -> claude -p (Claude Code local)
                    -> resultado_*.json + registro do dia -> Claude da nuvem responde ao dono
```

No fluxo 3 (estado de 06/12), o `delegar.ps1` entra na pasta externa (linhas 11-12), mas as skills e o `.mcp.json`
ficam na interna; ele não fixa modelo nem teto de custo (14-18), e o registro do dia não guarda custo nem duração (21).

Correções da auditoria de 07/12:
- **Fluxo 1:** o túnel ngrok continua como plano B do celular; o PC não tem túnel. Armar na Central arma os dois
  aparelhos (`painel/public/app.js:192-193` não manda `aparelho`).
- **Fluxo 3:** o `delegar.ps1` foi criado pelo próprio conector em 06/12. Ele roda como administrador e usa a
  configuração principal do Claude, não a do Fable.
- **Correções de 07/12 no fluxo 3:**
  - a rota carrega o projeto interno (`--mcp-config` e `--add-dir`);
  - o MCP de leitura está aprovado e o de escrita, barrado com `--disallowedTools`;
  - o modelo é explícito (`-Modelo`, padrão Opus 5.5);
  - a saída sai em UTF-8, com o stderr separado;
  - o verificador fica em `C:\dev\engenharia-geral\scripts\verificar_delegacao.py`.

  O teto de custo e o custo por passada no registro ainda faltam.

## Os 10 maiores riscos

| # | Risco | Mitigação |
|---|---|---|
| 1 | Perder a cena não salva do Blender aberto (gerador com `limpar()` sem guarda; o MCP executa código nessa sessão) | o dono salva com outro nome; gerador só em `blender -b`; guarda no código que recusa rodar fora do segundo plano |
| 2 | Perder a pasta do jogo: sem Git e num disco só | cópia fria fora do disco e repositório privado (proposta em `docs/ambiente-fable.md`) |
| 3 | Regravar uma versão entregue: a mesma `VERSAO` reescreve `.blend` e JSON | subir `VERSAO` a cada rodada ou gerar numa cópia; recusar salvar se o arquivo existe; etiqueta por entrega |
| 4 | Gasto sem teto na chave de API (delegação de US$ 11,33 sem limite) | assinatura por padrão; teto por tarefa; custo e duração no registro |
| 5 | Claude Code do PC sem caminho de cobrança que funcione (chave sem crédito, sem login de assinatura) | `/login` do dono na config do Fable; atalho "assinatura" |
| 6 | O PC roda código fora do ramo principal (agente do PC 1.0.4 sem PR; 27 mudanças sem commit) | abrir PR e mesclar; commitar o worktree. Até lá, não usar `pc_atualizar` sem `ref` (rebaixa para a 1.0.2). Backup do worktree feito em 07/12 (`C:\dev\engenharia-geral\backup\roblox-prologo`) |
| 7 | Dois agentes escrevendo o mesmo arquivo (em 06/12 foi em sequência, sem histórico) | um branch ou worktree por agente; travas em `C:\dev\.travas` |
| 8 | Falta de memória na placa de 8 GB (Ollama segura 4,7 GB por 30 min) | travas `gpu-render` e `ollama`; `ollama stop` ao terminar |
| 9 | n8n cai quando fecham a janela dele | corrigido para o próximo início (`conhost --headless`); até lá, não fechar a janela minimizada |
| 10 | Desempenho no Roblox desconhecido (bosque com 4,07 milhões de triângulos) | medir o bosquinho no Studio e no celular, com contorno ligado e desligado, antes de subir o resto |

## Contradições entre documento e código (o código vale)

| O documento diz | O código ou o arquivo diz |
|---|---|
| A v004 é a atual (`MAPA_MUNDO1.md:1,52,180-185`; `CONTINUAR.md:78-87`) | `VERSAO = "v005"` (gerador, linha 45) |
| Alvo de 250 a 350 casas | `ALVO_CASAS = 340` (953), mas saem 240 |
| Roda dos Ofícios com no máximo 6 de altura (`MAPA_MUNDO1.md:255`) | esferas com topo entre 6,4 e 7,6 (1512, 1522) |
| Contornos são "cerca de 60%" da cena (`LEIA_SUBIR.md:33`) | 45,9% dos triângulos da cena; 63,7% dos triângulos únicos |
| Uso com `--factory-startup` (gerador, linha 31) | em 06/12 rodou sem a opção |
| Bosque "ainda não subido" | 7 peças no cache de envio, uma incompleta |
| A pasta de prévias da v005 parece um conjunto único | mistura três construções; só 2 imagens são do `.blend` final |
| O pacote `blender-skills` são só skills | o pacote traz um `.mcp.json` que ligaria um servidor de terceiros; instalei só as skills |
| A chave de API no Windows é uma escolha entre duas opções | sem a chave, `claude auth status` mostra "sem login": era o único caminho |

## Próximos 10 passos (valor ÷ esforço)

1. Dono: salvar a cena aberta do Blender com outro nome (1 minuto).
2. Dono: `/login` na janela do Claude Fable aberta no PC (2 minutos).
3. Guarda no gerador: recusar rodar fora do segundo plano e recusar salvar por cima de arquivo existente, com teste.
4. Jogo no Git: repositório privado só com o texto (cerca de 2 MB); binários depois, com a decisão sobre LFS.
5. `delegar.ps1`: teto de custo, modelo fixo, pasta interna, custo e duração no registro.
6. Abrir o PR do agente do PC 1.0.4 e commitar as 27 mudanças do `roblox-prologo`.
7. Atualizar `CONTINUAR.md` e `MAPA_MUNDO1.md` para a v005, com os números tirados só do `medidas_v005.json`.
8. Medir o bosquinho de teste no Studio antes de subir os cerca de 350 arquivos que faltam.
9. Se o plano for Max ou Ultra, pedir os créditos mensais de API incluídos e usá-los na fábrica.
10. Regerar as prévias da v005 a partir do `.blend` final, numa pasta limpa (cerca de 10 minutos de máquina).

## O que eu faria diferente

- Git desde o primeiro dia na pasta de arte: versão entregue vira etiqueta, não cópia de arquivo.
- Gerador em módulos. O arquivo único de 186 KB custa dezenas de milhares de tokens a cada leitura; inferência: isso
  explica boa parte dos US$ 11 da delegação.
- Uma fonte só para os números (o JSON de medidas), e o documento cita o arquivo.
- Assinatura para sessões e agentes; chave de API só para volume em lote, com teto.
- Medir no Studio cedo e fixar um orçamento de triângulos por região antes de polir a arte.
- Agente de estudo grava o relatório em partes desde o começo. Nesta sessão, dois de quatro agentes foram parados
  antes de escrever e o trabalho deles se perdeu.

## Medições desta sessão

| O quê | Valor |
|---|---|
| Ollama `qwen2.5-coder:7b` (benchmark do kit) | 54,8 tokens/s; carga a frio de 31,5 s; placa de 1,8 para 6,5 GB |
| Construção da maquete (tarefas de 06/12) | 23,8 a 25,6 s; prévia de 1600×900 em 16 a 20 s |
| MCPs `blender` e `Roblox_Studio` | conectam em 2,2 s; o Studio leva cerca de 8 s para aparecer na lista |
| `lune run verificar` na nuvem | 0,9 s |
| Custo da sessão a preço de API | US$ 60,57 (principal 16,92; agentes 43,64); sem cache, US$ 680 |

As fases de orquestração medida (série contra paralelo) e de desempenho (antes e depois) não foram executadas: o dono
encerrou o estudo antes delas.
