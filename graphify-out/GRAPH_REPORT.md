# Graph Report - Dialogue-flow  (2026-12-12)

## Corpus Check
- 145 files · ~213,231 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 3, .ir 3, .jsonl 2)

## Summary
- 3150 nodes · 6994 edges · 180 communities (95 shown, 85 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 534 edges (avg confidence: 0.86)
- Token cost: 157,587 input · 0 output

## Graph Freshness
- Built from commit: `2bc21477`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- index.js
- Descoberta
- Segurança do controle-ir: administração externa, armação e auditoria
- TestVocabulario
- TestTcl112
- package.json
- Controlador
- agir
- TestExecutorObjetivo
- TestSonarFrequencia
- aparelhos.py
- steps
- execucao.py
- TestTelaPorArquivo
- ligar
- json
- Catalogo
- protocolos.py
- test_objetivo.py
- _extrair_imagens
- Instalador (instalar.sh)
- Tela
- CLAUDE.md
- jogador.py
- objetivo.py
- e2e.cjs
- nome_da_chamada
- steps
- re
- painel.py
- Tunel
- descobrir_rede/principal.py
- TestJogador
- Politica
- godmode-tracker.js
- Tarefas
- normalizar
- piloto.py
- Conexao
- TestOuvirBipe
- ouvir_bipe/principal.py
- ServidorMCP
- TestSegundoPlano
- test_god_mode.py
- Registro
- webauthn.js
- session-start.sh
- TestEstadoCelularSemProc
- base64
- Modo deus — arquitetura evolutiva e mapa de oportunidades
- autorizar.js
- app.js
- Canal
- catalogo_base
- Execucao
- modos/principal.py
- TestPiloto
- ver
- .anotar
- ErroEmissor
- TestSonar
- _objetivo
- Passagem de bastão do Dialogue-flow
- ps4/principal.py
- Servico
- CelularFalso
- local.cjs
- TestAgentePC
- test_objetivo.py
- _ajudante
- vigia.py
- Piloto
- BluetoothAdapter
- shutil
- tela/principal.py
- TestArmacao
- TestRegioesWeb
- scripts
- Celular
- criar_servidor
- TestVigia
- android.bluetooth.le.ScanResult
- TestProtocolos
- PlanoTest
- TestObservador
- Problemas já resolvidos (para não repetir)
- .main
- observador.py
- _iniciar
- bluetooth/principal.py
- BluetoothClass
- modulo_embutido
- Ferramentas
- Bluetooth.java
- test_consistencia.py
- TestParidadeDoBloqueio
- atualizar_conhecimento.sh
- gree_variante.py
- TestAtualizacaoRecompila
- TestPilotoVisao
- TestLigacaoNoServicoDaTela
- armado
- Contribuir com o Dialogue-flow
- Bluetooth
- tv do quarto (TV Samsung)
- Notificador
- TestGodModeStmEPontuacao
- .controlar
- sistema.py
- Tela
- TestCapacidades
- TestBuscarNoCelular
- _Servidor
- .startScan
- sonar/principal.py
- Origens
- AttributionSource
- construir_app_bluetooth.sh script
- TestServidorMCP
- Process
- elementos
- schema.sql
- TestVerATela
- Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude
- TestStockfishLocal
- Cerebros
- atualizar
- tcl112.py
- .test_memoria_guarda_so_o_caminho_certo_sem_desvios
- Motor
- pacote.py
- controle_ir/cli.py
- Sinal
- .visao
- TestPainel
- Sincronizador
- Conexao
- TestTunel
- TestLeitorJava
- TestAppAuxiliar
- Guardiao
- HANDOFF.md
- os
- .test_atualizar_sem_ref_sai_do_head_destacado
- TestClassificacao
- novo_servico
- PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)
- ._laco
- Aparelhos
- TestTelaDicaDoCampo
- TestRepositorio
- .test_ping_sai_no_horario_mesmo_com_trafego
- _Gdi
- .servir_painel
- TestCanal
- TestGreeVariante
- TestTela
- TestTermometro
- TestSono
- .test_sincronizar_com_painel_falso

## God Nodes (most connected - your core abstractions)
1. `Servico` - 55 edges
2. `f()` - 47 edges
3. `Celular` - 47 edges
4. `main()` - 39 edges
5. `Tela` - 37 edges
6. `TestTelaPorArquivo` - 36 edges
7. `Descoberta` - 36 edges
8. `Sinal` - 36 edges
9. `_iniciar()` - 35 edges
10. `Catalogo` - 34 edges

## Surprising Connections (you probably didn't know these)
- `Regressões: cada erro vira um teste` --references--> `start()`  [INFERRED]
  docs/regressoes.md → testes/test_agente_pc.py
- `3b. Gateway OAuth na borda (1.0.26, implementada)` --references--> `TestPainel`  [INFERRED]
  docs/seguranca.md → testes/test_controle_ir.py
- `Catálogo instalado: base + ampliado (9.380 perfis)` --conceptually_related_to--> `ampliar_catalogo()`  [INFERRED]
  docs/estado-atual.md → controle-ir/controle_ir/cli.py
- `PC na Central de Controle (agente do PC)` --references--> `verificar_requisicao()`  [INFERRED]
  docs/pc.md → controle-ir/controle_ir/painel.py
- `Regressões: cada erro vira um teste` --references--> `CanalPC`  [INFERRED]
  docs/regressoes.md → pc/agente_pc/cli.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Regras para qualquer agente que opere os aparelhos** — docs_aparelhos_readme_regra_nome_exato_no_conector, docs_aparelhos_readme_regra_opcoes_antes_de_comandar, docs_aparelhos_readme_estado_completo, docs_aparelhos_readme_sinal_enviado_nao_e_confirmacao, docs_aparelhos_readme_regra_recurso_ausente_no_perfil, docs_aparelhos_readme_codigos_compartilhados_perfil_94 [EXTRACTED 1.00]
- **Criação de botão novo: gerar variante, testar com enviar_sinal, salvar com editar_aparelho** — docs_aparelhos_readme_criar_botao_novo, ferramentas_gree_variante, docs_aparelhos_quarto_ar_do_quarto_variante_gree_da_captura_real, controle_ir_controle_ir_servico_servico_enviar_sinal, controle_ir_controle_ir_servico_servico_editar_aparelho [INFERRED 0.85]
- **Fluxo de descoberta com número falado (buscar, pausar, retestar, confirmar)** — docs_estado_atual_anuncio_por_voz, controle_ir_controle_ir_servico_servico_buscar, controle_ir_controle_ir_servico_servico_pausar, controle_ir_controle_ir_servico_servico_retestar, controle_ir_controle_ir_servico_servico_confirmar [INFERRED 0.85]

## Communities (180 total, 85 thin omitted)

### Community 0 - "index.js"
Cohesion: 0.05
Nodes (82): CaoDeGuarda, Regressões: cada erro vira um teste, abrirCanal(), acaoDono(), ackCelular(), agora(), aleatorio(), aparelhoDoToken() (+74 more)

### Community 1 - "Descoberta"
Cohesion: 0.13
Nodes (3): agora(), Descoberta, ErroDescoberta

### Community 2 - "Segurança do controle-ir: administração externa, armação e auditoria"
Cohesion: 0.18
Nodes (11): 1. Diagnóstico (código da 1.0.22, auditoria de 19/11), 3. Etapa 1 — painel externo com passkey, 3a. Central de Controle (1.0.24, implementada) — `painel/`, 3b. Gateway OAuth na borda (1.0.26, implementada), 3c. Transparência: atividade, tela ao vivo e “em uso agora” (1.0.29), 3d. Canal direto celular ↔ Central (1.0.46 + PR da Central), 4. Etapa 2 — endurecer a execução (depois da Etapa 1), 5. Decisões do dono (+3 more)

### Community 5 - "package.json"
Cohesion: 0.13
Nodes (18): dependencies, @cloudflare/workers-oauth-provider@1.2.4, @simplewebauthn/server@14.1.0, description, devDependencies, playwright@1.62.1, @simplewebauthn/browser@14.0.0, wrangler@4.165.0 (+10 more)

### Community 6 - "Controlador"
Cohesion: 0.14
Nodes (8): hora_legivel(), Controlador, Etapa, executar(), Plano, normalizar_valor(), valores_equivalentes(), TestControle

### Community 7 - "agir"
Cohesion: 0.08
Nodes (13): achar(), achar_regra(), compactos(), eventos(), _Executor, els_fn(), relevantes(), _Falha (+5 more)

### Community 9 - "TestSonarFrequencia"
Cohesion: 0.06
Nodes (8): _carregar(), _Resposta, TestDescobrirRedeSemWifi, TestDiagnosticoRede, urlopen(), TestSonarFrequencia, testar(), TestTermometroSemResposta

### Community 10 - "aparelhos.py"
Cohesion: 0.13
Nodes (8): capacidades(), _curto(), _faixa_txt(), _linhas_aparelho(), resumo_aparelho(), resumo_compacto(), resumo_para_instrucoes(), TestResumoInstrucoes

### Community 11 - "steps"
Cohesion: 0.11
Nodes (20): runs-on, steps, jobs, central, servico, name, on, pull_request (+12 more)

### Community 12 - "execucao.py"
Cohesion: 0.09
Nodes (5): Autorizacao, classificar(), gerar_segredo(), totp(), TestExecucao

### Community 14 - "ligar"
Cohesion: 0.15
Nodes (12): CanalPC, desligar(), estado(), ligar(), reduzir(), log(), main(), manter_acordado() (+4 more)

### Community 15 - "json"
Cohesion: 0.14
Nodes (20): analisar_trecho(), comandar_ar(), gravar_json(), laco(), ler_json(), _linhas(), main(), _quadros_db() (+12 more)

### Community 16 - "Catalogo"
Cohesion: 0.10
Nodes (12): Catalogo, estado_representativo(), exportar_jsonl(), importar_flipper(), importar_jsonl(), importar_smartir(), metadados_flipper(), normalizar_marca() (+4 more)

### Community 17 - "protocolos.py"
Cohesion: 0.16
Nodes (15): _bits_bytes_lsb(), _bits_lsb(), codificar(), decodificar(), ErroProtocolo, EspecPDWM, _int_lsb(), _juntar_niveis() (+7 more)

### Community 18 - "test_objetivo.py"
Cohesion: 0.12
Nodes (9): CelularWeb, estado_da_captura(), decidir(), TestObjetivoVisaoEGrafo, dec(), jul(), olh(), olhar() (+1 more)

### Community 19 - "_extrair_imagens"
Cohesion: 0.40
Nodes (3): _extrair_imagens(), varrer(), TestImagensAninhadas

### Community 20 - "Instalador (instalar.sh)"
Cohesion: 0.70
Nodes (4): etapa(), falha(), ok(), instalar.sh script

### Community 21 - "Tela"
Cohesion: 0.07
Nodes (4): Tela, UiAutomation.OnAccessibilityEventListener, Thread, Thread

### Community 22 - "CLAUDE.md"
Cohesion: 0.27
Nodes (4): Contexto para o Claude Code, Skill graphify (query, explain, path, update), Pacote do celular dist/controle-ir.zip, empacotar.sh script

### Community 23 - "jogador.py"
Cohesion: 0.05
Nodes (13): centro_x(), Cerebro, Estados, fracao_cor(), Jogador, escrever(), mascara_cor(), medir() (+5 more)

### Community 24 - "objetivo.py"
Cohesion: 0.07
Nodes (28): area_cega(), assinatura(), busca(), concluido(), Executor, assinar(), cega_de(), fim() (+20 more)

### Community 25 - "e2e.cjs"
Cohesion: 0.12
Nodes (11): celular(), { chromium }, { execFileSync, spawn }, filhos, fs, nodeCrypto, os, PASTA (+3 more)

### Community 27 - "steps"
Cohesion: 0.11
Nodes (17): jobs, pacote, name, on, push, workflow_dispatch, runs-on, steps (+9 more)

### Community 28 - "re"
Cohesion: 0.11
Nodes (26): agir(), app_em_foco(), bloqueado(), bloqueados(), executar(), _executar(), escolher(), foco() (+18 more)

### Community 29 - "painel.py"
Cohesion: 0.15
Nodes (13): painel_cli(), _b64(), estado_valido(), _eventos_novos(), gravar(), _http(), ler(), _log_padrao() (+5 more)

### Community 31 - "descobrir_rede/principal.py"
Cohesion: 0.06
Nodes (33): agenda(), analisar(), extras(), percentil95(), Comparação do planejador de missões no POCO, Rodada, classificar(), ficha_upnp() (+25 more)

### Community 32 - "TestJogador"
Cohesion: 0.04
Nodes (9): ConexaoFalsa, Gravador, _mod(), TestComandos, TestCompatPyAV, TestConexaoLaco, TestJogador, TestPrincipal (+1 more)

### Community 33 - "Politica"
Cohesion: 0.20
Nodes (4): exec_cli(), Politica, registrar_auditoria(), fim_do_dia()

### Community 34 - "godmode-tracker.js"
Cohesion: 0.22
Nodes (4): flagPath, fs, os, path

### Community 35 - "Tarefas"
Cohesion: 0.14
Nodes (4): decodificar(), preparar(), _sem_janela(), Tarefas

### Community 36 - "normalizar"
Cohesion: 0.13
Nodes (24): adicionar_comando(), comando(), ErroFormato, _hex_le(), importar_texto(), indice_comandos(), ler_flipper(), ler_sinal_texto() (+16 more)

### Community 37 - "piloto.py"
Cohesion: 0.11
Nodes (9): caixa_da_pergunta(), calcular(), ev(), escolher_pela_conta(), fen(), gravar_memoria(), minha_cor(), quem_mexeu() (+1 more)

### Community 38 - "Conexao"
Cohesion: 0.10
Nodes (7): compat_av(), _flag(), video_codec(), Conexao, _ligar_log(), _Memoria, ultimas_linhas()

### Community 40 - "ouvir_bipe/principal.py"
Cohesion: 0.13
Nodes (11): analisar(), comparar(), comparar_ruido(), decodificar(), detectar_bipes(), filtrar_janela(), gravar(), gravar_json() (+3 more)

### Community 42 - "TestSegundoPlano"
Cohesion: 0.24
Nodes (3): TestSegundoPlano, abrir_console(), reiniciado()

### Community 43 - "test_god_mode.py"
Cohesion: 0.11
Nodes (5): _Base, _ComServidor, TestGodModeAprendizado, TestGodModeAutoTune, TestGodModeModelos

### Community 44 - "Registro"
Cohesion: 0.16
Nodes (5): ErroCapacidade, _hash(), _manifesto(), Registro, capacidade_cli()

### Community 45 - "webauthn.js"
Cohesion: 0.15
Nodes (9): a(), f(), g(), n(), o(), p(), r(), s (+1 more)

### Community 48 - "base64"
Cohesion: 0.06
Nodes (15): filtro(), ler_recortes(), main(), reduzir(), validar_recorte(), aplicar(), interpretar(), montar_pedido() (+7 more)

### Community 49 - "Modo deus — arquitetura evolutiva e mapa de oportunidades"
Cohesion: 0.11
Nodes (18): 10. Hipóteses de produto (a investigar), 1. O que mais surpreende (com fundamento), 2. Gargalo principal e o primeiro avanço (implementado), 3. Arquitetura evolutiva, 4. Mapa de oportunidades, 5. Conexões que mais aumentam a capacidade de criar conexões, 6. Limites reais (onde está a barreira), 7. Autonomia com responsabilidade (+10 more)

### Community 51 - "autorizar.js"
Cohesion: 0.73
Nodes (5): api(), decidir(), digital(), msg(), preparar()

### Community 52 - "app.js"
Cohesion: 0.26
Nodes (15): acao(), api(), aviso(), carregar(), comDigital(), conviteNaUrl, digital(), el() (+7 more)

### Community 53 - "Canal"
Cohesion: 0.08
Nodes (3): Canal, _mascarar(), WebSocket

### Community 56 - "modos/principal.py"
Cohesion: 0.09
Nodes (26): Android, aplicar_toque(), aplicar_volume(), atalho(), _avisar(), _chave(), _cond(), definir() (+18 more)

### Community 57 - "TestPiloto"
Cohesion: 0.10
Nodes (7): TestPiloto, do_POST(), local(), elementos(), mover(), tocar(), robo()

### Community 58 - "ver"
Cohesion: 0.14
Nodes (17): lembrar(), Ajudante, _apagar(), captura(), dump_ui(), foto_rapida(), _jar(), _jpeg() (+9 more)

### Community 59 - ".anotar"
Cohesion: 0.13
Nodes (4): ScanRecord, ScanResult, ParcelUuid, SparseArray

### Community 60 - "ErroEmissor"
Cohesion: 0.20
Nodes (3): Emissor, EmissorTermux, ErroEmissor

### Community 62 - "_objetivo"
Cohesion: 0.11
Nodes (16): _json_da_resposta(), _julgar(), julgar(), _modelo_do_nivel(), _objetivo(), abrir(), abrir_url(), aplicar_regras() (+8 more)

### Community 63 - "Passagem de bastão do Dialogue-flow"
Cohesion: 0.13
Nodes (15): Arquitetura, Central de Controle no Cloudflare, Configuração por instalação, Continuar em OUTRO repositório, Desenvolver e testar, Mapa do repositório, Missões, rotas e piloto, O que aconteceu até aqui (+7 more)

### Community 64 - "ps4/principal.py"
Cohesion: 0.14
Nodes (25): cmd_comando(), fundo(), cmd_habilidade(), cmd_jogador(), codificar(), Estado, executar(), _frente() (+17 more)

### Community 65 - "Servico"
Cohesion: 0.14
Nodes (5): EmissorSimulado, ErroUso, Servico, Macros de sequência (editar_aparelho(macro=...), 0,45 s entre teclas), TestDescoberta

### Community 66 - "CelularFalso"
Cohesion: 0.17
Nodes (3): _carregar(), CelularFalso, TestModos

### Community 67 - "local.cjs"
Cohesion: 0.13
Nodes (7): { mkdtemp, rm }, { once }, path, { randomBytes }, { spawn }, { tmpdir }, { unstable_dev }

### Community 68 - "TestAgentePC"
Cohesion: 0.17
Nodes (3): b64u(), CentralFalsa, TestAgentePC

### Community 70 - "_ajudante"
Cohesion: 0.06
Nodes (25): _abrir(), _ajudante(), aplicar_regras(), els_fn(), botao_fechar(), calma(), classe_janela(), dentro() (+17 more)

### Community 71 - "vigia.py"
Cohesion: 0.14
Nodes (8): _converter(), disparou(), norm(), numero(), satisfaz(), validar(), Vigias, laco()

### Community 72 - "Piloto"
Cohesion: 0.19
Nodes (3): ler_chave(), Piloto, p()

### Community 74 - "shutil"
Cohesion: 0.36
Nodes (6): carga_cpu_1min(), js(), ler(), ligado_ha_horas(), main(), rodar()

### Community 75 - "tela/principal.py"
Cohesion: 0.07
Nodes (27): analisar_web(), arvore(), andar(), _bloqueio_de_toque(), _caixa(), _carregar_objetivo(), _chave(), _conflitos() (+19 more)

### Community 78 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, deploy, dev, test:e2e

### Community 80 - "criar_servidor"
Cohesion: 0.27
Nodes (12): criar_servidor(), _corpo(), do_DELETE(), do_GET(), do_OPTIONS(), do_POST(), _json(), local_ok() (+4 more)

### Community 81 - "TestVigia"
Cohesion: 0.21
Nodes (3): _carregar(), Relogio, TestVigia

### Community 86 - "Problemas já resolvidos (para não repetir)"
Cohesion: 0.17
Nodes (16): Anúncio dos testes (v1.0.1), Catálogo instalado: base + ampliado (9.380 perfis), Celular, Conector Controle master (MCP sem login, URL com segredo), Conector no Claude, Correção do curl CANNOT LINK EXECUTABLE (apt update && apt full-upgrade), Emissor IR do celular (30, 33, 36, 38, 40 e 56 kHz), Estado atual da instalação (17/11/2026) (+8 more)

### Community 87 - ".main"
Cohesion: 0.17
Nodes (4): ScanSettings, Builder, Handler, Looper

### Community 88 - "observador.py"
Cohesion: 0.12
Nodes (10): relatar_uso(), sensores(), Amostra, apps_usando(), _capacidades_rodando(), em_uso(), quadro(), recursos_do_comando() (+2 more)

### Community 89 - "_iniciar"
Cohesion: 0.16
Nodes (13): avisar(), _aviso(), iniciar(), _iniciar(), ao_mudar_url(), encerrar(), gravar_estado(), reduzir() (+5 more)

### Community 90 - "bluetooth/principal.py"
Cohesion: 0.10
Nodes (21): buscar(), buscar_app(), buscar_shell(), classificar(), compilar(), distancia(), guardar(), _ler_marca() (+13 more)

### Community 92 - "modulo_embutido"
Cohesion: 0.22
Nodes (10): modulo_embutido(), _retomar_vigias(), abrir(), configurar(), estudar(), ler_preferencias(), mostrar(), piloto_local() (+2 more)

### Community 99 - "gree_variante.py"
Cohesion: 0.22
Nodes (10): checksum(), ErroGree, flipper(), gerar(), _indice_espaco(), ler_bytes(), main(), perfil() (+2 more)

### Community 104 - "armado"
Cohesion: 0.29
Nodes (3): armado(), permitido(), 2. Etapa 0 — armação diária local (1.0.23, implementada)

### Community 105 - "Contribuir com o Dialogue-flow"
Cohesion: 0.40
Nodes (5): Central de Controle em desenvolvimento, Contribuir com o Dialogue-flow, Fluxo de contribuição, Primeiro teste no computador ou na nuvem, Usar uma conta e um aparelho próprios

### Community 106 - "Bluetooth"
Cohesion: 0.14
Nodes (4): Busca, Runnable, Bluetooth, Runnable

### Community 107 - "tv do quarto (TV Samsung)"
Cohesion: 0.36
Nodes (7): Macro abrir Netflix (inicio_3 + ok), Macro abrir YouTube (pendente), Perfil Flipper-IRDB Samsung TV Full (catálogo nº 2331), Protocolo Samsung32, endereço 0x07, Smart Hub 0x79 (tecla inicio_3), tv do quarto (TV Samsung), Versão do servidor (celular 1.0.4, repositório 1.0.5)

### Community 110 - ".controlar"
Cohesion: 0.14
Nodes (16): ar do escritório (ar-condicionado Carrier), Perfil SmartIR Carrier Unknown (catálogo nº 94), ar condicionado laboratório (ar-condicionado Midea), Tecla de oscilação do perfil Ferroli/York (oscilacao_alternar), ar do quarto (ar-condicionado Gree GWH09KF), Extra modo_turbo: turbo + oscilação + visor apagado (quadro 49 00 10 50 01 20 00 50), Extra oscilacao_alternar do Gree (quadro 49 00 20 50 01 20 00 50), Extra x_luz: visor desligado (quadro 09 00 00 50 00 20 00 50) (+8 more)

### Community 111 - "sistema.py"
Cohesion: 0.20
Nodes (11): cpu_uso(), discos(), _em_cache(), ligado_ha(), memoria(), nvidia(), placas_windows(), processador() (+3 more)

### Community 113 - "Tela"
Cohesion: 0.14
Nodes (7): area_da_captura(), codificar(), gdi(), plano_montagem(), rodar_ps(), Tela, tirar_folha()

### Community 118 - "sonar/principal.py"
Cohesion: 0.23
Nodes (8): analisar_sonar(), escolher_e_testar(), frequencia_lembrada(), gerar_tom(), main(), sugestao_sem_tom(), testar(), volume_musica()

### Community 127 - "elementos"
Cohesion: 0.12
Nodes (12): atividade_no_topo(), casas_xadrez(), elementos(), escapar_input_text(), foto(), _ferramentas_piloto(), tabuleiro_local(), tela_chess() (+4 more)

### Community 128 - "schema.sql"
Cohesion: 0.11
Nodes (18): aparelhos, chamadas, config, convites, credenciais, desafios, efetivo, estado (+10 more)

### Community 131 - "Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude"
Cohesion: 0.12
Nodes (16): Botão Stockfish para estudos, Capacidades plugáveis (ferramentas novas sem mexer no núcleo), Cobertura dos testes, Como funciona, Conectar ao ChatGPT ou ao Claude, Descoberta, Desenvolvimento, Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude (+8 more)

### Community 133 - "TestStockfishLocal"
Cohesion: 0.15
Nodes (3): escrever(), TestStockfishLocal, linha()

### Community 136 - "tcl112.py"
Cohesion: 0.11
Nodes (18): RespostaDePlanoInvalida, Ar condicionado quarto 2 — Brastemp Clean (protocolo TCL112), Como foi identificado (22/11), Formato (TCL112, 2 quadros de 14 bytes, LSB primeiro, 38 kHz), Frases, Parâmetros do perfil, Regenerar o perfil no celular, Ressalvas (+10 more)

### Community 139 - "pacote.py"
Cohesion: 0.18
Nodes (6): arquivos_cc0(), main(), checksum(), empacotar(), fontes(), verificar()

### Community 140 - "controle_ir/cli.py"
Cohesion: 0.11
Nodes (31): ampliar_catalogo(), _api(), armar_cli(), arquivo_boot(), boot_ativado(), caminho_log(), _carimbo_catalogo(), carregar_config() (+23 more)

### Community 141 - "Sinal"
Cohesion: 0.09
Nodes (18): escrever_flipper(), exportar(), sinal(), sinais_pronto(), _sinal_smartir(), broadlink_para_pulsos(), _classes(), ErroSinal (+10 more)

### Community 142 - ".visao"
Cohesion: 0.25
Nodes (4): ao_texto(), _confianca(), corpo_api(), prompt_quiz()

### Community 145 - "Conexao"
Cohesion: 0.24
Nodes (3): carregar_memoria(), Conexao, _texto_do_evento()

### Community 147 - "TestLeitorJava"
Cohesion: 0.18
Nodes (3): _carregar(), TestCompilar, TestLeitorJava

### Community 149 - "Guardiao"
Cohesion: 0.08
Nodes (10): criar_servidor(), do_GET(), do_POST(), _json(), Guardiao, _resultado(), varrer(), ServidorMCP (+2 more)

### Community 150 - "HANDOFF.md"
Cohesion: 0.11
Nodes (13): Autonomia do planejador no POCO, Dados e reprodução, Próxima bateria, Revisões medidas, Robustez do componente, Licenças dos dados de controle, Ferramentas, Instalar no PC (+5 more)

### Community 151 - "os"
Cohesion: 0.08
Nodes (5): resumo_instrucoes(), main(), preparar(), TestApkAtualizado, TestManifesto

### Community 158 - "PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)"
Cohesion: 0.29
Nodes (6): Instalação no Termux (uma vez, com o sistema armado), Jogador que aprende (`acao=jogador`), Limites medidos/esperados, Preparo (uma vez), PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+), Uso

### Community 159 - "._laco"
Cohesion: 0.31
Nodes (3): chave_quiz(), norm(), quiz_da_tela()

### Community 171 - ".test_sincronizar_com_painel_falso"
Cohesion: 0.60
Nodes (3): do_GET(), do_POST(), _r()

## Knowledge Gaps
- **1 isolated node(s):** `Versão do servidor (celular 1.0.4, repositório 1.0.5)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1057 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **85 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Regressões: cada erro vira um teste` connect `index.js` to `TestParidadeDoBloqueio`, `_Gdi`, `Guardiao`, `ligar`?**
  _High betweenness centrality (0.100) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `Servico` (e.g. with `ServidorMCP` and `Controlador`) actually correct?**
  _`Servico` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Versão do servidor (celular 1.0.4, repositório 1.0.5)` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `index.js` be split into smaller, more focused modules?**
  _Cohesion score 0.05174190888476603 - nodes in this community are weakly interconnected._
- **Why does `CanalPC` connect `ligar` to `index.js`, `Canal`?**
  _High betweenness centrality (0.050) - this node is a cross-community bridge._
- **Should `Descoberta` be split into smaller, more focused modules?**
  _Cohesion score 0.1346153846153846 - nodes in this community are weakly interconnected._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.13450292397660818 - nodes in this community are weakly interconnected._