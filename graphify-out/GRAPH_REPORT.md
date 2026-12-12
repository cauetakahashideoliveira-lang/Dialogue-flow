# Graph Report - Dialogue-flow  (2026-12-12)

## Corpus Check
- 145 files · ~213,082 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 3, .ir 3, .jsonl 2)

## Summary
- 3130 nodes · 6979 edges · 174 communities (108 shown, 66 thin omitted)
- Extraction: 92% EXTRACTED · 8% INFERRED · 0% AMBIGUOUS · INFERRED: 530 edges (avg confidence: 0.86)
- Token cost: 157,587 input · 0 output

## Graph Freshness
- Built from commit: `ea34ffc2`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- index.js
- Descoberta
- TestPainel
- TestVocabulario
- Sinal
- package.json
- Controlador
- agir
- TestExecutorObjetivo
- TestDescobrirRedeSemWifi
- servico.py
- steps
- Execucao
- TestTelaPorArquivo
- ligar
- json
- Catalogo
- protocolos.py
- test_objetivo.py
- _extrair_imagens
- Instalador (instalar.sh)
- Tela
- HANDOFF.md
- jogador.py
- objetivo.py
- e2e.cjs
- nome_da_chamada
- steps
- tela/principal.py
- Politica
- Tunel
- descobrir_rede/principal.py
- TestJogador
- .servir_painel
- godmode-tracker.js
- Tarefas
- Servico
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
- schema.sql
- painel.py
- Modo deus — arquitetura evolutiva e mapa de oportunidades
- subprocess
- autorizar.js
- app.js
- WebSocket
- novo_servico
- Autonomia do planejador no POCO
- modos/principal.py
- TestPiloto
- ver
- .anotar
- observador.py
- TestSono
- _objetivo
- Passagem de bastão do Dialogue-flow
- ps4/principal.py
- Segurança do controle-ir: administração externa, armação e auditoria
- CelularFalso
- local.cjs
- TestAgentePC
- test_objetivo.py
- grade
- vigia.py
- Piloto
- BluetoothAdapter
- shutil
- _privado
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
- ps4/controle.py
- _iniciar
- bluetooth/principal.py
- BluetoothClass
- modulo_embutido
- Ferramentas
- Bluetooth.java
- normalizar
- test_consistencia.py
- atualizar_conhecimento.sh
- Autorizacao
- Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude
- TestPilotoVisao
- TestLigacaoNoServicoDaTela
- ambiente_missao.py
- Contribuir com o Dialogue-flow
- Bluetooth
- Pacote do celular dist/controle-ir.zip
- Notificador
- TestGodModeStmEPontuacao
- .controlar
- sistema.py
- TestResumoInstrucoes
- hashlib
- TestLeitorJava
- _Servidor
- .startScan
- sonar/principal.py
- Canal
- AttributionSource
- construir_app_bluetooth.sh script
- TestServidorMCP
- Process
- TestSonarFrequencia
- TestUnidades
- f
- termometro/principal.py
- TestStockfishLocal
- Cerebros
- atualizar
- gree_variante.py
- .test_memoria_guarda_so_o_caminho_certo_sem_desvios
- Motor
- _Resposta
- controle_ir/cli.py
- Sinal
- agente_pc/servidor.py
- .consultar
- Sincronizador
- Conexao
- analisar.py
- diagnostico_rede/principal.py
- ._laco
- criar_servidor
- PC na Central de Controle (agente do PC)
- test_controle_ir.py
- pasta
- .test_ping_sai_no_horario_mesmo_com_trafego
- resolver_grade
- PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)
- TestCanal
- calcular
- TestRepositorio
- Amostra
- catalogo_base
- .test_sincronizar_com_painel_falso
- 3. Etapa 1 — painel externo com passkey
- Guardiao
- nome_da_chamada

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
10. `criar_servidor()` - 34 edges

## Surprising Connections (you probably didn't know these)
- `Regressões: cada erro vira um teste` --references--> `start()`  [INFERRED]
  docs/regressoes.md → testes/test_agente_pc.py
- `3b. Gateway OAuth na borda (1.0.26, implementada)` --references--> `TestPainel`  [INFERRED]
  docs/seguranca.md → testes/test_controle_ir.py
- `Catálogo instalado: base + ampliado (9.380 perfis)` --conceptually_related_to--> `ampliar_catalogo()`  [INFERRED]
  docs/estado-atual.md → controle-ir/controle_ir/cli.py
- `PC na Central de Controle (agente do PC)` --references--> `verificar_requisicao()`  [INFERRED]
  docs/pc.md → controle-ir/controle_ir/painel.py
- `3a. Central de Controle (1.0.24, implementada) — `painel/`` --references--> `TestPainel`  [EXTRACTED]
  docs/seguranca.md → testes/test_controle_ir.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Regras para qualquer agente que opere os aparelhos** — docs_aparelhos_readme_regra_nome_exato_no_conector, docs_aparelhos_readme_regra_opcoes_antes_de_comandar, docs_aparelhos_readme_estado_completo, docs_aparelhos_readme_sinal_enviado_nao_e_confirmacao, docs_aparelhos_readme_regra_recurso_ausente_no_perfil, docs_aparelhos_readme_codigos_compartilhados_perfil_94 [EXTRACTED 1.00]
- **Criação de botão novo: gerar variante, testar com enviar_sinal, salvar com editar_aparelho** — docs_aparelhos_readme_criar_botao_novo, ferramentas_gree_variante, docs_aparelhos_quarto_ar_do_quarto_variante_gree_da_captura_real, controle_ir_controle_ir_servico_servico_enviar_sinal, controle_ir_controle_ir_servico_servico_editar_aparelho [INFERRED 0.85]
- **Fluxo de descoberta com número falado (buscar, pausar, retestar, confirmar)** — docs_estado_atual_anuncio_por_voz, controle_ir_controle_ir_servico_servico_buscar, controle_ir_controle_ir_servico_servico_pausar, controle_ir_controle_ir_servico_servico_retestar, controle_ir_controle_ir_servico_servico_confirmar [INFERRED 0.85]

## Communities (174 total, 66 thin omitted)

### Community 0 - "index.js"
Cohesion: 0.05
Nodes (82): CaoDeGuarda, Regressões: cada erro vira um teste, abrirCanal(), acaoDono(), ackCelular(), agora(), aleatorio(), aparelhoDoToken() (+74 more)

### Community 1 - "Descoberta"
Cohesion: 0.13
Nodes (3): agora(), Descoberta, ErroDescoberta

### Community 4 - "Sinal"
Cohesion: 0.14
Nodes (3): broadlink_para_pulsos(), TestGreeVariante, TestTcl112

### Community 5 - "package.json"
Cohesion: 0.13
Nodes (18): dependencies, @cloudflare/workers-oauth-provider@1.2.4, @simplewebauthn/server@14.1.0, description, devDependencies, playwright@1.62.1, @simplewebauthn/browser@14.0.0, wrangler@4.165.0 (+10 more)

### Community 6 - "Controlador"
Cohesion: 0.15
Nodes (9): hora_legivel(), Controlador, Etapa, executar(), Plano, EmissorSimulado, normalizar_valor(), valores_equivalentes() (+1 more)

### Community 7 - "agir"
Cohesion: 0.08
Nodes (16): achar(), achar_regra(), casas_xadrez(), classe_janela(), compactos(), elementos(), eventos(), _Executor (+8 more)

### Community 9 - "TestDescobrirRedeSemWifi"
Cohesion: 0.15
Nodes (3): _carregar(), TestDescobrirRedeSemWifi, TestTermometroSemResposta

### Community 10 - "servico.py"
Cohesion: 0.21
Nodes (6): capacidades(), _curto(), _faixa_txt(), _linhas_aparelho(), resumo_compacto(), resumo_para_instrucoes()

### Community 11 - "steps"
Cohesion: 0.11
Nodes (20): runs-on, steps, jobs, central, servico, name, on, pull_request (+12 more)

### Community 12 - "Execucao"
Cohesion: 0.11
Nodes (3): classificar(), Execucao, TestExecucao

### Community 14 - "ligar"
Cohesion: 0.16
Nodes (8): CanalPC, desligar(), ligar(), reduzir(), log(), main(), manter_acordado(), parear()

### Community 15 - "json"
Cohesion: 0.13
Nodes (16): aplicar(), interpretar(), montar_pedido(), perguntar(), analisar_trecho(), comandar_ar(), gravar_json(), laco() (+8 more)

### Community 16 - "Catalogo"
Cohesion: 0.10
Nodes (13): Catalogo, estado_representativo(), exportar_jsonl(), importar_flipper(), importar_jsonl(), importar_smartir(), metadados_flipper(), normalizar_marca() (+5 more)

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

### Community 22 - "HANDOFF.md"
Cohesion: 0.26
Nodes (3): Contexto para o Claude Code, Skill graphify (query, explain, path, update), Licenças dos dados de controle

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

### Community 28 - "tela/principal.py"
Cohesion: 0.06
Nodes (30): atividade_no_topo(), botao_fechar(), _carregar_objetivo(), _chave(), _contar(), curto(), dentro(), diferenca() (+22 more)

### Community 29 - "Politica"
Cohesion: 0.18
Nodes (5): armar_cli(), exec_cli(), Politica, registrar_auditoria(), fim_do_dia()

### Community 31 - "descobrir_rede/principal.py"
Cohesion: 0.16
Nodes (11): classificar(), ficha_upnp(), ip_do_wifi(), ler_inventarios(), main(), sondar(), ssdp(), tcp() (+3 more)

### Community 32 - "TestJogador"
Cohesion: 0.05
Nodes (9): ConexaoFalsa, Gravador, _mod(), TestComandos, TestCompatPyAV, TestConexaoLaco, TestJogador, TestPrincipal (+1 more)

### Community 34 - "godmode-tracker.js"
Cohesion: 0.22
Nodes (4): flagPath, fs, os, path

### Community 35 - "Tarefas"
Cohesion: 0.14
Nodes (5): decodificar(), matar_arvore(), preparar(), _sem_janela(), Tarefas

### Community 36 - "Servico"
Cohesion: 0.08
Nodes (10): Aparelhos, ErroAparelho, ErroUso, Servico, slug(), Macro abrir Netflix (inicio_3 + ok), Macro abrir YouTube (pendente), Smart Hub 0x79 (tecla inicio_3) (+2 more)

### Community 37 - "piloto.py"
Cohesion: 0.12
Nodes (7): caixa_da_pergunta(), corpo_api(), fen(), gravar_memoria(), minha_cor(), quem_mexeu(), tabuleiro_txt()

### Community 38 - "Conexao"
Cohesion: 0.10
Nodes (7): compat_av(), _flag(), video_codec(), Conexao, _ligar_log(), _Memoria, ultimas_linhas()

### Community 40 - "ouvir_bipe/principal.py"
Cohesion: 0.18
Nodes (10): analisar(), comparar(), comparar_ruido(), decodificar(), detectar_bipes(), filtrar_janela(), gravar(), gravar_json() (+2 more)

### Community 42 - "TestSegundoPlano"
Cohesion: 0.24
Nodes (3): TestSegundoPlano, abrir_console(), reiniciado()

### Community 43 - "test_god_mode.py"
Cohesion: 0.11
Nodes (5): _Base, _ComServidor, TestGodModeAprendizado, TestGodModeAutoTune, TestGodModeModelos

### Community 44 - "Registro"
Cohesion: 0.19
Nodes (5): ErroCapacidade, _hash(), _manifesto(), Registro, capacidade_cli()

### Community 45 - "webauthn.js"
Cohesion: 0.15
Nodes (9): a(), f(), g(), n(), o(), p(), r(), s (+1 more)

### Community 47 - "schema.sql"
Cohesion: 0.11
Nodes (18): aparelhos, chamadas, config, convites, credenciais, desafios, efetivo, estado (+10 more)

### Community 48 - "painel.py"
Cohesion: 0.15
Nodes (13): painel_cli(), _b64(), estado_valido(), _eventos_novos(), gravar(), _http(), ler(), _log_padrao() (+5 more)

### Community 49 - "Modo deus — arquitetura evolutiva e mapa de oportunidades"
Cohesion: 0.11
Nodes (18): 10. Hipóteses de produto (a investigar), 1. O que mais surpreende (com fundamento), 2. Gargalo principal e o primeiro avanço (implementado), 3. Arquitetura evolutiva, 4. Mapa de oportunidades, 5. Conexões que mais aumentam a capacidade de criar conexões, 6. Limites reais (onde está a barreira), 7. Autonomia com responsabilidade (+10 more)

### Community 50 - "subprocess"
Cohesion: 0.21
Nodes (6): filtro(), ler_recortes(), main(), reduzir(), validar_recorte(), rodar_ps()

### Community 51 - "autorizar.js"
Cohesion: 0.73
Nodes (5): api(), decidir(), digital(), msg(), preparar()

### Community 52 - "app.js"
Cohesion: 0.21
Nodes (22): acao(), api(), armar(), ativos(), aviso(), carregar(), celular(), comDigital() (+14 more)

### Community 54 - "novo_servico"
Cohesion: 0.06
Nodes (5): novo_servico(), TestCapacidades, TestImagemNoMcp, TestTela, TestTermometro

### Community 55 - "Autonomia do planejador no POCO"
Cohesion: 0.22
Nodes (7): Comparação do planejador de missões no POCO, Rodada, Autonomia do planejador no POCO, Dados e reprodução, Próxima bateria, Revisões medidas, Robustez do componente

### Community 56 - "modos/principal.py"
Cohesion: 0.09
Nodes (26): Android, aplicar_toque(), aplicar_volume(), atalho(), _avisar(), _chave(), _cond(), definir() (+18 more)

### Community 57 - "TestPiloto"
Cohesion: 0.10
Nodes (7): TestPiloto, do_POST(), local(), elementos(), mover(), tocar(), robo()

### Community 58 - "ver"
Cohesion: 0.14
Nodes (17): Ajudante, _ajudante(), _apagar(), captura(), dump_ui(), estado_rapido(), aguardar(), foto_rapida() (+9 more)

### Community 59 - ".anotar"
Cohesion: 0.11
Nodes (5): BluetoothDevice, ScanRecord, ScanResult, ParcelUuid, SparseArray

### Community 60 - "observador.py"
Cohesion: 0.09
Nodes (12): relatar_uso(), sensores(), Emissor, EmissorTermux, ErroEmissor, apps_usando(), _capacidades_rodando(), em_uso() (+4 more)

### Community 61 - "TestSono"
Cohesion: 0.16
Nodes (3): _carregar_cap(), TestSonar, TestSono

### Community 62 - "_objetivo"
Cohesion: 0.11
Nodes (16): _json_da_resposta(), _julgar(), julgar(), _modelo_do_nivel(), _objetivo(), abrir(), abrir_url(), aplicar_regras() (+8 more)

### Community 63 - "Passagem de bastão do Dialogue-flow"
Cohesion: 0.13
Nodes (15): Arquitetura, Central de Controle no Cloudflare, Configuração por instalação, Continuar em OUTRO repositório, Desenvolver e testar, Mapa do repositório, Missões, rotas e piloto, O que aconteceu até aqui (+7 more)

### Community 64 - "ps4/principal.py"
Cohesion: 0.14
Nodes (25): cmd_comando(), fundo(), cmd_habilidade(), cmd_jogador(), codificar(), Estado, executar(), _frente() (+17 more)

### Community 65 - "Segurança do controle-ir: administração externa, armação e auditoria"
Cohesion: 0.33
Nodes (6): 1. Diagnóstico (código da 1.0.22, auditoria de 19/11), 2. Etapa 0 — armação diária local (1.0.23, implementada), 4. Etapa 2 — endurecer a execução (depois da Etapa 1), 5. Decisões do dono, 6. Limites que nenhuma etapa remove, Segurança do controle-ir: administração externa, armação e auditoria

### Community 66 - "CelularFalso"
Cohesion: 0.17
Nodes (3): _carregar(), CelularFalso, TestModos

### Community 67 - "local.cjs"
Cohesion: 0.13
Nodes (7): { mkdtemp, rm }, { once }, path, { randomBytes }, { spawn }, { tmpdir }, { unstable_dev }

### Community 68 - "TestAgentePC"
Cohesion: 0.18
Nodes (3): b64u(), CentralFalsa, TestAgentePC

### Community 70 - "grade"
Cohesion: 0.09
Nodes (16): _abrir(), aplicar_regras(), els_fn(), calma(), els_fn(), fechar_anuncio(), tocar(), grade() (+8 more)

### Community 71 - "vigia.py"
Cohesion: 0.14
Nodes (8): _converter(), disparou(), norm(), numero(), satisfaz(), validar(), Vigias, laco()

### Community 72 - "Piloto"
Cohesion: 0.19
Nodes (3): ler_chave(), Piloto, p()

### Community 74 - "shutil"
Cohesion: 0.21
Nodes (6): carga_cpu_1min(), js(), ler(), ligado_ha_horas(), main(), rodar()

### Community 75 - "_privado"
Cohesion: 0.12
Nodes (11): analisar_web(), arvore(), andar(), historico(), _janela_curta(), ler_bounds(), _linha_do_tempo(), regioes() (+3 more)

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
Cohesion: 0.15
Nodes (17): Anúncio dos testes (v1.0.1), Catálogo instalado: base + ampliado (9.380 perfis), Celular, Conector Controle master (MCP sem login, URL com segredo), Conector no Claude, Correção do curl CANNOT LINK EXECUTABLE (apt update && apt full-upgrade), Emissor IR do celular (30, 33, 36, 38, 40 e 56 kHz), Estado atual da instalação (17/11/2026) (+9 more)

### Community 87 - ".main"
Cohesion: 0.17
Nodes (4): ScanSettings, Builder, Handler, Looper

### Community 88 - "ps4/controle.py"
Cohesion: 0.17
Nodes (8): botao(), ErroComando, executar(), lado(), _limitar(), normalizar(), ponto(), texto_para_passos()

### Community 89 - "_iniciar"
Cohesion: 0.18
Nodes (11): avisar(), _aviso(), _iniciar(), ao_mudar_url(), encerrar(), gravar_estado(), reduzir(), mostrar_url() (+3 more)

### Community 90 - "bluetooth/principal.py"
Cohesion: 0.12
Nodes (19): buscar(), buscar_app(), buscar_shell(), classificar(), compilar(), distancia(), guardar(), _ler_marca() (+11 more)

### Community 92 - "modulo_embutido"
Cohesion: 0.32
Nodes (8): abrir(), configurar(), estudar(), ler_preferencias(), mostrar(), piloto_local(), Preferencias, stockfish_local()

### Community 93 - "Ferramentas"
Cohesion: 0.12
Nodes (4): _caminho(), Ferramentas, escapar_sendkeys(), Tela

### Community 96 - "normalizar"
Cohesion: 0.25
Nodes (10): chaves_de_teste(), interpretar(), normalizar(), _por_regex(), _registrar(), sem_acentos(), _t(), Termo (+2 more)

### Community 97 - "test_consistencia.py"
Cohesion: 0.07
Nodes (7): _conjunto_js(), _estado_celular(), TestAtualizacaoRecompila, TestEstadoCelularSemProc, TestFerramentasDaMissao, TestParidadeDoBloqueio, TestResumoSemRepeticao

### Community 99 - "Autorizacao"
Cohesion: 0.17
Nodes (3): Autorizacao, gerar_segredo(), totp()

### Community 100 - "Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude"
Cohesion: 0.12
Nodes (16): Acesso com a digital e Termux:Widget, Botão Stockfish para estudos, Capacidades plugáveis (ferramentas novas sem mexer no núcleo), Cobertura dos testes, Como funciona, Conectar ao ChatGPT ou ao Claude, Descoberta, Desenvolvimento (+8 more)

### Community 104 - "ambiente_missao.py"
Cohesion: 0.15
Nodes (8): consultar_modelo(), contexto(), executar(), planejar(), RespostaDePlanoInvalida, modulo_embutido(), armado(), permitido()

### Community 105 - "Contribuir com o Dialogue-flow"
Cohesion: 0.40
Nodes (5): Central de Controle em desenvolvimento, Contribuir com o Dialogue-flow, Fluxo de contribuição, Primeiro teste no computador ou na nuvem, Usar uma conta e um aparelho próprios

### Community 106 - "Bluetooth"
Cohesion: 0.15
Nodes (4): Busca, Runnable, Bluetooth, Runnable

### Community 110 - ".controlar"
Cohesion: 0.13
Nodes (20): ar do escritório (ar-condicionado Carrier), Perfil SmartIR Carrier Unknown (catálogo nº 94), ar condicionado laboratório (ar-condicionado Midea), Tecla de oscilação do perfil Ferroli/York (oscilacao_alternar), ar do quarto (ar-condicionado Gree GWH09KF), Extra modo_turbo: turbo + oscilação + visor apagado (quadro 49 00 10 50 01 20 00 50), Extra oscilacao_alternar do Gree (quadro 49 00 20 50 01 20 00 50), Extra x_luz: visor desligado (quadro 09 00 00 50 00 20 00 50) (+12 more)

### Community 111 - "sistema.py"
Cohesion: 0.17
Nodes (11): cpu_uso(), discos(), _em_cache(), ligado_ha(), memoria(), nvidia(), placas_windows(), processador() (+3 more)

### Community 114 - "hashlib"
Cohesion: 0.19
Nodes (7): _jar(), fontes(), impressao(), checksum(), empacotar(), fontes(), verificar()

### Community 115 - "TestLeitorJava"
Cohesion: 0.05
Nodes (7): _carregar(), TestAppAuxiliar, TestBuscarNoCelular, TestClassificacao, TestCompilar, TestLeitorJava, TestTelaDicaDoCampo

### Community 118 - "sonar/principal.py"
Cohesion: 0.22
Nodes (9): analisar_sonar(), escolher_e_testar(), frequencia_lembrada(), gerar_tom(), lembrar(), main(), sugestao_sem_tom(), testar() (+1 more)

### Community 125 - "TestServidorMCP"
Cohesion: 0.12
Nodes (4): julgar_depois(), Origens, Reenvios, TestServidorMCP

### Community 128 - "TestUnidades"
Cohesion: 0.13
Nodes (4): TestUnidades, commit(), git(), start()

### Community 129 - "f"
Cohesion: 0.12
Nodes (23): agir(), app_em_foco(), bloqueado(), bloqueados(), _bloqueio_de_toque(), _executar(), escolher(), foco() (+15 more)

### Community 131 - "termometro/principal.py"
Cohesion: 0.29
Nodes (8): avaliar(), bateria(), gravar(), historico(), ler_conf(), main(), medir(), tendencia()

### Community 133 - "TestStockfishLocal"
Cohesion: 0.15
Nodes (3): escrever(), TestStockfishLocal, linha()

### Community 136 - "gree_variante.py"
Cohesion: 0.07
Nodes (29): Ar condicionado quarto 2 — Brastemp Clean (protocolo TCL112), Como foi identificado (22/11), Formato (TCL112, 2 quadros de 14 bytes, LSB primeiro, 38 kHz), Frases, Parâmetros do perfil, Regenerar o perfil no celular, Ressalvas, Testado no aparelho (+21 more)

### Community 139 - "_Resposta"
Cohesion: 0.17
Nodes (3): _Resposta, TestDiagnosticoRede, urlopen()

### Community 140 - "controle_ir/cli.py"
Cohesion: 0.11
Nodes (32): ampliar_catalogo(), _api(), arquivo_boot(), boot_ativado(), caminho_log(), _carimbo_catalogo(), carregar_config(), catalogo_atual() (+24 more)

### Community 141 - "Sinal"
Cohesion: 0.07
Nodes (29): adicionar_comando(), comando(), ErroFormato, escrever_flipper(), exportar(), _hex_le(), importar_texto(), indice_comandos() (+21 more)

### Community 142 - "agente_pc/servidor.py"
Cohesion: 0.21
Nodes (3): _resultado(), varrer(), ServidorMCP

### Community 145 - "Conexao"
Cohesion: 0.18
Nodes (5): carregar_memoria(), ao_texto(), Conexao, _confianca(), _texto_do_evento()

### Community 146 - "analisar.py"
Cohesion: 0.38
Nodes (4): agenda(), analisar(), extras(), percentil95()

### Community 147 - "diagnostico_rede/principal.py"
Cohesion: 0.40
Nodes (8): analisar(), dns(), download(), gateway(), main(), ping(), rodar(), wifi()

### Community 148 - "._laco"
Cohesion: 0.31
Nodes (3): chave_quiz(), norm(), quiz_da_tela()

### Community 149 - "criar_servidor"
Cohesion: 0.28
Nodes (4): criar_servidor(), do_GET(), do_POST(), _json()

### Community 150 - "PC na Central de Controle (agente do PC)"
Cohesion: 0.25
Nodes (7): Ferramentas, Instalar no PC, Limites, Manter ligado, PC na Central de Controle (agente do PC), Religar o PC e o botão "Ligar Agente PC", Testes

### Community 151 - "test_controle_ir.py"
Cohesion: 0.07
Nodes (4): main(), preparar(), TestApkAtualizado, TestManifesto

### Community 152 - "pasta"
Cohesion: 0.44
Nodes (4): estado(), gravar(), ler(), pasta()

### Community 154 - "resolver_grade"
Cohesion: 0.25
Nodes (5): _caixa(), _conflitos(), resolver_grade(), busca(), resolver_sudoku()

### Community 158 - "PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)"
Cohesion: 0.29
Nodes (6): Instalação no Termux (uma vez, com o sistema armado), Jogador que aprende (`acao=jogador`), Limites medidos/esperados, Preparo (uma vez), PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+), Uso

### Community 160 - "calcular"
Cohesion: 0.40
Nodes (3): calcular(), ev(), escolher_pela_conta()

### Community 165 - ".test_sincronizar_com_painel_falso"
Cohesion: 0.38
Nodes (5): do_GET(), do_POST(), do_GET(), do_POST(), _r()

### Community 166 - "3. Etapa 1 — painel externo com passkey"
Cohesion: 0.33
Nodes (6): 3. Etapa 1 — painel externo com passkey, 3a. Central de Controle (1.0.24, implementada) — `painel/`, 3b. Gateway OAuth na borda (1.0.26, implementada), 3c. Transparência: atividade, tela ao vivo e “em uso agora” (1.0.29), 3d. Canal direto celular ↔ Central (1.0.46 + PR da Central), Planejado (próximas etapas)

## Knowledge Gaps
- **1 isolated node(s):** `Versão do servidor (celular 1.0.4, repositório 1.0.5)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1037 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **66 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Regressões: cada erro vira um teste` connect `index.js` to `TestUnidades`, `test_consistencia.py`, `ligar`?**
  _High betweenness centrality (0.092) - this node is a cross-community bridge._
- **Are the 8 inferred relationships involving `Servico` (e.g. with `ServidorMCP` and `Controlador`) actually correct?**
  _`Servico` has 8 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Versão do servidor (celular 1.0.4, repositório 1.0.5)` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `index.js` be split into smaller, more focused modules?**
  _Cohesion score 0.05153576582148011 - nodes in this community are weakly interconnected._
- **Why does `CaoDeGuarda` connect `index.js` to `painel.py`?**
  _High betweenness centrality (0.051) - this node is a cross-community bridge._
- **Should `Descoberta` be split into smaller, more focused modules?**
  _Cohesion score 0.12926829268292683 - nodes in this community are weakly interconnected._
- **Should `Sinal` be split into smaller, more focused modules?**
  _Cohesion score 0.13970588235294118 - nodes in this community are weakly interconnected._