# Graph Report - Dialogue-flow  (2026-12-07)

## Corpus Check
- 149 files · ~214,079 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 3, .ir 3, .jsonl 2)

## Summary
- 3123 nodes · 6903 edges · 184 communities (104 shown, 80 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 516 edges (avg confidence: 0.86)
- Token cost: 157,587 input · 0 output

## Graph Freshness
- Built from commit: `cfcc867f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- index.js
- Descoberta
- TestPainel
- TestVocabulario
- sinais.py
- package.json
- Controlador
- agir
- TestExecutorObjetivo
- TestSonarFrequencia
- mcp.py
- steps
- exec_cli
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
- Jogador
- objetivo.py
- e2e.cjs
- nome_da_chamada
- steps
- tela/principal.py
- time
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
- subprocess
- ServidorMCP
- TestSegundoPlano
- test_god_mode.py
- Registro
- webauthn.js
- session-start.sh
- TestEstadoCelularSemProc
- painel.py
- Modo deus — arquitetura evolutiva e mapa de oportunidades
- test_agente_pc.py
- autorizar.js
- app.js
- Canal
- catalogo_base
- analisar.py
- modos/principal.py
- TestPiloto
- ver
- .anotar
- Execucao
- TestSonar
- _objetivo
- Passagem de bastão do Dialogue-flow
- ps4/principal.py
- Servico
- CelularFalso
- local.cjs
- TestAgentePC
- test_objetivo.py
- .aplicar_reflexo
- vigia.py
- Piloto
- BluetoothAdapter
- schema.sql
- _privado
- ps4/controle.py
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
- jogador.py
- _iniciar
- bluetooth/principal.py
- BluetoothClass
- modulo_embutido
- Ferramentas
- Bluetooth.java
- TestResumoSemRepeticao
- TestParidadeDoBloqueio
- atualizar_conhecimento.sh
- gree_variante.py
- TestAtualizacaoRecompila
- TestPilotoVisao
- TestLigacaoNoServicoDaTela
- ambiente_missao.py
- Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude
- Bluetooth
- CLAUDE.md
- Notificador
- TestGodModeStmEPontuacao
- .controlar
- sistema.py
- pacote.py
- TestCapacidades
- TestLeitorJava
- _Servidor
- .startScan
- sonar/principal.py
- AttributionSource
- construir_app_bluetooth.sh script
- TestServidorMCP
- Process
- _ferramentas_piloto
- TestUnidades
- f
- TestStockfishLocal
- Cerebros
- atualizar
- tcl112.py
- .test_memoria_guarda_so_o_caminho_certo_sem_desvios
- Motor
- ErroUso
- controle_ir/cli.py
- Sinal
- ._responder_por_visao
- .editar_aparelho
- Sincronizador
- Conexao
- Estudo do ecossistema (onboarding do Fable, 06/12/2026)
- vigia.py
- Ambiente do Fable no PC e na nuvem (06/12/2026)
- criar_servidor
- PC na Central de Controle (agente do PC)
- test_controle_ir.py
- Cerebro
- fim
- novo_servico
- PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)
- Grafo
- ._laco
- tv do quarto (TV Samsung)
- TestRepositorio
- .servir_painel
- .test_ping_sai_no_horario_mesmo_com_trafego
- TestTcl112
- .__init__
- Executor
- TestCanal
- TestGreeVariante
- TestTela
- TestTermometro
- Convivência entre agentes no PC
- Segurança do controle-ir: administração externa, armação e auditoria
- 3. Etapa 1 — painel externo com passkey
- TestSono
- .test_sincronizar_com_painel_falso
- _rodar_bloco
- TestFerramentasDaMissao

## God Nodes (most connected - your core abstractions)
1. `Servico` - 54 edges
2. `f()` - 47 edges
3. `Celular` - 47 edges
4. `main()` - 38 edges
5. `Tela` - 37 edges
6. `TestTelaPorArquivo` - 36 edges
7. `Descoberta` - 36 edges
8. `Sinal` - 36 edges
9. `Catalogo` - 34 edges
10. `_iniciar()` - 32 edges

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

## Communities (184 total, 80 thin omitted)

### Community 0 - "index.js"
Cohesion: 0.05
Nodes (82): CaoDeGuarda, Regressões: cada erro vira um teste, abrirCanal(), acaoDono(), ackCelular(), agora(), aleatorio(), aparelhoDoToken() (+74 more)

### Community 1 - "Descoberta"
Cohesion: 0.12
Nodes (3): agora(), Descoberta, ErroDescoberta

### Community 4 - "sinais.py"
Cohesion: 0.13
Nodes (10): broadlink_para_pulsos(), _classes(), ErroSinal, impressao_bruta(), limitar_duracao(), normalizar_pulsos(), pronto_para_pulsos(), pulsos_para_broadlink() (+2 more)

### Community 5 - "package.json"
Cohesion: 0.13
Nodes (18): dependencies, @cloudflare/workers-oauth-provider@1.2.4, @simplewebauthn/server@14.1.0, description, devDependencies, playwright@1.62.1, @simplewebauthn/browser@14.0.0, wrangler@4.165.0 (+10 more)

### Community 6 - "Controlador"
Cohesion: 0.06
Nodes (20): hora_legivel(), relatar_uso(), Controlador, Etapa, executar(), Plano, Emissor, EmissorSimulado (+12 more)

### Community 7 - "agir"
Cohesion: 0.08
Nodes (14): achar(), achar_regra(), casas_xadrez(), compactos(), escapar_input_text(), eventos(), _Executor, relevantes() (+6 more)

### Community 9 - "TestSonarFrequencia"
Cohesion: 0.06
Nodes (8): _carregar(), _Resposta, TestDescobrirRedeSemWifi, TestDiagnosticoRede, urlopen(), TestSonarFrequencia, testar(), TestTermometroSemResposta

### Community 10 - "mcp.py"
Cohesion: 0.17
Nodes (6): _curto(), _faixa_txt(), _linhas_aparelho(), resumo_compacto(), resumo_para_instrucoes(), resumo_instrucoes()

### Community 11 - "steps"
Cohesion: 0.11
Nodes (20): runs-on, steps, jobs, central, servico, name, on, pull_request (+12 more)

### Community 12 - "exec_cli"
Cohesion: 0.11
Nodes (5): exec_cli(), Autorizacao, gerar_segredo(), totp(), TestExecucao

### Community 14 - "ligar"
Cohesion: 0.14
Nodes (12): CanalPC, desligar(), estado(), ligar(), reduzir(), log(), main(), manter_acordado() (+4 more)

### Community 15 - "json"
Cohesion: 0.12
Nodes (23): analisar_trecho(), comandar_ar(), gravar_json(), laco(), ler_json(), _linhas(), main(), _quadros_db() (+15 more)

### Community 16 - "Catalogo"
Cohesion: 0.14
Nodes (11): Catalogo, estado_representativo(), exportar_jsonl(), importar_flipper(), importar_jsonl(), importar_smartir(), metadados_flipper(), _unzip() (+3 more)

### Community 17 - "protocolos.py"
Cohesion: 0.13
Nodes (16): _bits_bytes_lsb(), _bits_lsb(), codificar(), decodificar(), ErroProtocolo, EspecPDWM, _int_lsb(), _juntar_niveis() (+8 more)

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
Cohesion: 0.13
Nodes (11): Autonomia do planejador no POCO, Dados e reprodução, Próxima bateria, Revisões medidas, Robustez do componente, Central de Controle em desenvolvimento, Contribuir com o Dialogue-flow, Fluxo de contribuição (+3 more)

### Community 23 - "Jogador"
Cohesion: 0.11
Nodes (3): Jogador, escrever(), reduzir()

### Community 24 - "objetivo.py"
Cohesion: 0.13
Nodes (17): area_cega(), busca(), concluido(), inteiro(), interruptor(), melhor(), no_retangulo(), norm() (+9 more)

### Community 25 - "e2e.cjs"
Cohesion: 0.12
Nodes (11): celular(), { chromium }, { execFileSync, spawn }, filhos, fs, nodeCrypto, os, PASTA (+3 more)

### Community 27 - "steps"
Cohesion: 0.11
Nodes (17): jobs, pacote, name, on, push, workflow_dispatch, runs-on, steps (+9 more)

### Community 28 - "tela/principal.py"
Cohesion: 0.05
Nodes (31): botao_fechar(), _caixa(), _carregar_objetivo(), _chave(), classe_janela(), _conflitos(), _contar(), curto() (+23 more)

### Community 29 - "time"
Cohesion: 0.14
Nodes (11): analisar(), dns(), download(), gateway(), main(), ping(), rodar(), wifi() (+3 more)

### Community 30 - "Tunel"
Cohesion: 0.09
Nodes (4): classificar(), Tunel, TestArmacao, TestTunel

### Community 31 - "descobrir_rede/principal.py"
Cohesion: 0.16
Nodes (11): classificar(), ficha_upnp(), ip_do_wifi(), ler_inventarios(), main(), sondar(), ssdp(), tcp() (+3 more)

### Community 32 - "TestJogador"
Cohesion: 0.04
Nodes (9): ConexaoFalsa, Gravador, _mod(), TestComandos, TestCompatPyAV, TestConexaoLaco, TestJogador, TestPrincipal (+1 more)

### Community 33 - "Politica"
Cohesion: 0.18
Nodes (3): Politica, registrar_auditoria(), fim_do_dia()

### Community 34 - "godmode-tracker.js"
Cohesion: 0.22
Nodes (4): flagPath, fs, os, path

### Community 35 - "Tarefas"
Cohesion: 0.14
Nodes (4): decodificar(), preparar(), _sem_janela(), Tarefas

### Community 36 - "normalizar"
Cohesion: 0.15
Nodes (11): normalizar_marca(), categoria_canonica(), chaves_de_teste(), interpretar(), normalizar(), _por_regex(), _registrar(), _t() (+3 more)

### Community 37 - "piloto.py"
Cohesion: 0.12
Nodes (8): calcular(), ev(), corpo_api(), escolher_pela_conta(), fen(), minha_cor(), quem_mexeu(), tabuleiro_txt()

### Community 38 - "Conexao"
Cohesion: 0.10
Nodes (7): compat_av(), _flag(), video_codec(), Conexao, _ligar_log(), _Memoria, ultimas_linhas()

### Community 40 - "subprocess"
Cohesion: 0.10
Nodes (17): carga_cpu_1min(), js(), ler(), ligado_ha_horas(), main(), rodar(), analisar(), comparar() (+9 more)

### Community 42 - "TestSegundoPlano"
Cohesion: 0.24
Nodes (3): TestSegundoPlano, abrir_console(), reiniciado()

### Community 43 - "test_god_mode.py"
Cohesion: 0.11
Nodes (5): _Base, _ComServidor, TestGodModeAprendizado, TestGodModeAutoTune, TestGodModeModelos

### Community 44 - "Registro"
Cohesion: 0.20
Nodes (4): ErroCapacidade, _hash(), _manifesto(), Registro

### Community 45 - "webauthn.js"
Cohesion: 0.15
Nodes (9): a(), f(), g(), n(), o(), p(), r(), s (+1 more)

### Community 48 - "painel.py"
Cohesion: 0.17
Nodes (12): painel_cli(), _b64(), estado_valido(), _eventos_novos(), gravar(), _http(), ler(), _log_padrao() (+4 more)

### Community 49 - "Modo deus — arquitetura evolutiva e mapa de oportunidades"
Cohesion: 0.11
Nodes (18): 10. Hipóteses de produto (a investigar), 1. O que mais surpreende (com fundamento), 2. Gargalo principal e o primeiro avanço (implementado), 3. Arquitetura evolutiva, 4. Mapa de oportunidades, 5. Conexões que mais aumentam a capacidade de criar conexões, 6. Limites reais (onde está a barreira), 7. Autonomia com responsabilidade (+10 more)

### Community 50 - "test_agente_pc.py"
Cohesion: 0.09
Nodes (8): filtro(), ler_recortes(), main(), reduzir(), validar_recorte(), montar_pedido(), rodar_ps(), b64u()

### Community 51 - "autorizar.js"
Cohesion: 0.73
Nodes (5): api(), decidir(), digital(), msg(), preparar()

### Community 52 - "app.js"
Cohesion: 0.26
Nodes (15): acao(), api(), aviso(), carregar(), comDigital(), conviteNaUrl, digital(), el() (+7 more)

### Community 53 - "Canal"
Cohesion: 0.07
Nodes (4): Canal, _mascarar(), nome_da_chamada(), WebSocket

### Community 55 - "analisar.py"
Cohesion: 0.31
Nodes (6): agenda(), analisar(), extras(), percentil95(), Comparação do planejador de missões no POCO, Rodada

### Community 56 - "modos/principal.py"
Cohesion: 0.09
Nodes (26): Android, aplicar_toque(), aplicar_volume(), atalho(), _avisar(), _chave(), _cond(), definir() (+18 more)

### Community 57 - "TestPiloto"
Cohesion: 0.10
Nodes (7): TestPiloto, do_POST(), local(), elementos(), mover(), tocar(), robo()

### Community 58 - "ver"
Cohesion: 0.14
Nodes (19): _abrir(), Ajudante, _ajudante(), _apagar(), captura(), dump_ui(), estado_rapido(), foto_rapida() (+11 more)

### Community 59 - ".anotar"
Cohesion: 0.13
Nodes (4): ScanRecord, ScanResult, ParcelUuid, SparseArray

### Community 62 - "_objetivo"
Cohesion: 0.12
Nodes (15): _json_da_resposta(), _julgar(), julgar(), _modelo_do_nivel(), _objetivo(), abrir(), abrir_url(), aplicar_regras() (+7 more)

### Community 63 - "Passagem de bastão do Dialogue-flow"
Cohesion: 0.13
Nodes (15): Arquitetura, Central de Controle no Cloudflare, Configuração por instalação, Continuar em OUTRO repositório, Desenvolver e testar, Mapa do repositório, Missões, rotas e piloto, O que aconteceu até aqui (+7 more)

### Community 64 - "ps4/principal.py"
Cohesion: 0.14
Nodes (25): cmd_comando(), fundo(), cmd_habilidade(), cmd_jogador(), codificar(), Estado, executar(), _frente() (+17 more)

### Community 66 - "CelularFalso"
Cohesion: 0.17
Nodes (3): _carregar(), CelularFalso, TestModos

### Community 67 - "local.cjs"
Cohesion: 0.13
Nodes (7): { mkdtemp, rm }, { once }, path, { randomBytes }, { spawn }, { tmpdir }, { unstable_dev }

### Community 70 - ".aplicar_reflexo"
Cohesion: 0.13
Nodes (11): aplicar_regras(), els_fn(), calma(), els_fn(), tocar(), _injetar(), _modelos_do_teclado(), injetar() (+3 more)

### Community 74 - "schema.sql"
Cohesion: 0.11
Nodes (18): aparelhos, chamadas, config, convites, credenciais, desafios, efetivo, estado (+10 more)

### Community 75 - "_privado"
Cohesion: 0.12
Nodes (11): analisar_web(), arvore(), andar(), historico(), _janela_curta(), ler_bounds(), _linha_do_tempo(), regioes() (+3 more)

### Community 76 - "ps4/controle.py"
Cohesion: 0.17
Nodes (8): botao(), ErroComando, executar(), lado(), _limitar(), normalizar(), ponto(), texto_para_passos()

### Community 78 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, deploy, dev, test:e2e

### Community 80 - "criar_servidor"
Cohesion: 0.24
Nodes (13): criar_servidor(), _corpo(), do_DELETE(), do_GET(), do_OPTIONS(), do_POST(), _json(), local_ok() (+5 more)

### Community 81 - "TestVigia"
Cohesion: 0.21
Nodes (3): _carregar(), Relogio, TestVigia

### Community 86 - "Problemas já resolvidos (para não repetir)"
Cohesion: 0.16
Nodes (16): Anúncio dos testes (v1.0.1), Celular, Conector Controle master (MCP sem login, URL com segredo), Conector no Claude, Correção do curl CANNOT LINK EXECUTABLE (apt update && apt full-upgrade), Emissor IR do celular (30, 33, 36, 38, 40 e 56 kHz), Estado atual da instalação (17/11/2026), Frases (+8 more)

### Community 87 - ".main"
Cohesion: 0.17
Nodes (4): ScanSettings, Builder, Handler, Looper

### Community 88 - "jogador.py"
Cohesion: 0.18
Nodes (7): centro_x(), fracao_cor(), mascara_cor(), medir(), perceber(), recompensa(), regiao()

### Community 89 - "_iniciar"
Cohesion: 0.14
Nodes (15): avisar(), armar_cli(), _aviso(), capacidade_cli(), iniciar(), _iniciar(), ao_mudar_url(), encerrar() (+7 more)

### Community 90 - "bluetooth/principal.py"
Cohesion: 0.09
Nodes (22): buscar(), buscar_app(), buscar_shell(), classificar(), compilar(), distancia(), guardar(), _ler_marca() (+14 more)

### Community 92 - "modulo_embutido"
Cohesion: 0.42
Nodes (7): abrir(), configurar(), estudar(), ler_preferencias(), mostrar(), piloto_local(), Preferencias

### Community 93 - "Ferramentas"
Cohesion: 0.14
Nodes (3): _caminho(), Ferramentas, Tela

### Community 99 - "gree_variante.py"
Cohesion: 0.23
Nodes (10): checksum(), ErroGree, flipper(), gerar(), _indice_espaco(), ler_bytes(), main(), perfil() (+2 more)

### Community 104 - "ambiente_missao.py"
Cohesion: 0.17
Nodes (7): consultar_modelo(), contexto(), executar(), planejar(), RespostaDePlanoInvalida, armado(), permitido()

### Community 105 - "Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude"
Cohesion: 0.12
Nodes (16): Botão Stockfish para estudos, Capacidades plugáveis (ferramentas novas sem mexer no núcleo), Cobertura dos testes, Como funciona, Conectar ao ChatGPT ou ao Claude, Descoberta, Desenvolvimento, Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude (+8 more)

### Community 106 - "Bluetooth"
Cohesion: 0.14
Nodes (4): Busca, Runnable, Bluetooth, Runnable

### Community 107 - "CLAUDE.md"
Cohesion: 0.27
Nodes (4): Contexto para o Claude Code, Skill graphify (query, explain, path, update), Pacote do celular dist/controle-ir.zip, empacotar.sh script

### Community 110 - ".controlar"
Cohesion: 0.15
Nodes (16): ar do escritório (ar-condicionado Carrier), Perfil SmartIR Carrier Unknown (catálogo nº 94), ar condicionado laboratório (ar-condicionado Midea), Tecla de oscilação do perfil Ferroli/York (oscilacao_alternar), ar do quarto (ar-condicionado Gree GWH09KF), Extra modo_turbo: turbo + oscilação + visor apagado (quadro 49 00 10 50 01 20 00 50), Extra oscilacao_alternar do Gree (quadro 49 00 20 50 01 20 00 50), Extra x_luz: visor desligado (quadro 09 00 00 50 00 20 00 50) (+8 more)

### Community 111 - "sistema.py"
Cohesion: 0.20
Nodes (11): cpu_uso(), discos(), _em_cache(), ligado_ha(), memoria(), nvidia(), placas_windows(), processador() (+3 more)

### Community 113 - "pacote.py"
Cohesion: 0.18
Nodes (6): arquivos_cc0(), main(), checksum(), empacotar(), fontes(), verificar()

### Community 115 - "TestLeitorJava"
Cohesion: 0.05
Nodes (7): _carregar(), TestAppAuxiliar, TestBuscarNoCelular, TestClassificacao, TestCompilar, TestLeitorJava, TestTelaDicaDoCampo

### Community 118 - "sonar/principal.py"
Cohesion: 0.22
Nodes (9): analisar_sonar(), escolher_e_testar(), frequencia_lembrada(), gerar_tom(), lembrar(), main(), sugestao_sem_tom(), testar() (+1 more)

### Community 125 - "TestServidorMCP"
Cohesion: 0.17
Nodes (3): julgar_depois(), Reenvios, TestServidorMCP

### Community 127 - "_ferramentas_piloto"
Cohesion: 0.24
Nodes (7): atividade_no_topo(), _ferramentas_piloto(), aguardar(), tabuleiro_local(), tela_chess(), partida_contra_robo(), vez_no_historico()

### Community 128 - "TestUnidades"
Cohesion: 0.12
Nodes (5): escapar_sendkeys(), TestUnidades, commit(), git(), start()

### Community 129 - "f"
Cohesion: 0.13
Nodes (24): agir(), app_em_foco(), bloqueado(), bloqueados(), elementos(), em_anuncio(), _executar(), escolher() (+16 more)

### Community 133 - "TestStockfishLocal"
Cohesion: 0.13
Nodes (4): escrever(), modulo_embutido(), TestStockfishLocal, linha()

### Community 136 - "tcl112.py"
Cohesion: 0.13
Nodes (17): Ar condicionado quarto 2 — Brastemp Clean (protocolo TCL112), Como foi identificado (22/11), Formato (TCL112, 2 quadros de 14 bytes, LSB primeiro, 38 kHz), Frases, Parâmetros do perfil, Regenerar o perfil no celular, Ressalvas, Testado no aparelho (+9 more)

### Community 140 - "controle_ir/cli.py"
Cohesion: 0.10
Nodes (30): ampliar_catalogo(), _api(), arquivo_boot(), boot_ativado(), caminho_log(), _carimbo_catalogo(), carregar_config(), catalogo_atual() (+22 more)

### Community 141 - "Sinal"
Cohesion: 0.14
Nodes (19): adicionar_comando(), comando(), ErroFormato, escrever_flipper(), exportar(), _hex_le(), importar_texto(), indice_comandos() (+11 more)

### Community 142 - "._responder_por_visao"
Cohesion: 0.22
Nodes (3): caixa_da_pergunta(), ler_chave(), p()

### Community 143 - ".editar_aparelho"
Cohesion: 0.20
Nodes (4): Aparelhos, ErroAparelho, slug(), Arquivos .ir com os sinais adicionados pelo usuário (formato Flipper)

### Community 145 - "Conexao"
Cohesion: 0.18
Nodes (5): carregar_memoria(), ao_texto(), Conexao, _confianca(), _texto_do_evento()

### Community 146 - "Estudo do ecossistema (onboarding do Fable, 06/12/2026)"
Cohesion: 0.14
Nodes (13): Base Roblox (`Roblox-profissional-developer`, privado), Contradições entre documento e código (o código vale), dialogue-flow (este repositório, público), Estudo do ecossistema (onboarding do Fable, 06/12/2026), Fluxos, jogo-oficina (arte no Blender, fora do Git), Mapa por frente, Medições desta sessão (+5 more)

### Community 147 - "vigia.py"
Cohesion: 0.22
Nodes (7): _converter(), disparou(), norm(), numero(), satisfaz(), validar(), sem_acentos()

### Community 148 - "Ambiente do Fable no PC e na nuvem (06/12/2026)"
Cohesion: 0.18
Nodes (10): Ambiente da nuvem, Ambiente do Fable no PC e na nuvem (06/12/2026), Conectores da conta (recomendação; nada foi ativado), Custo: chave de API contra assinatura, O que existe hoje, O que falhou e por quê, Pendências dos donos, Proposta: o jogo no Git (não executada; depende do OK dos donos) (+2 more)

### Community 149 - "criar_servidor"
Cohesion: 0.15
Nodes (6): criar_servidor(), do_GET(), do_POST(), _json(), Guardiao, ServidorMCP

### Community 150 - "PC na Central de Controle (agente do PC)"
Cohesion: 0.25
Nodes (7): Ferramentas, Instalar no PC, Limites, Manter ligado, PC na Central de Controle (agente do PC), Religar o PC e o botão "Ligar Agente PC", Testes

### Community 151 - "test_controle_ir.py"
Cohesion: 0.07
Nodes (6): capacidades(), resumo_aparelho(), main(), preparar(), TestApkAtualizado, TestManifesto

### Community 153 - "fim"
Cohesion: 0.27
Nodes (8): assinatura(), assinar(), cega_de(), fim(), ler_resposta(), regioes(), textos_da_tela(), titulo()

### Community 158 - "PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)"
Cohesion: 0.29
Nodes (6): Instalação no Termux (uma vez, com o sistema armado), Jogador que aprende (`acao=jogador`), Limites medidos/esperados, Preparo (uma vez), PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+), Uso

### Community 160 - "._laco"
Cohesion: 0.31
Nodes (3): chave_quiz(), norm(), quiz_da_tela()

### Community 161 - "tv do quarto (TV Samsung)"
Cohesion: 0.31
Nodes (7): Macro abrir Netflix (inicio_3 + ok), Macro abrir YouTube (pendente), Perfil Flipper-IRDB Samsung TV Full (catálogo nº 2331), Protocolo Samsung32, endereço 0x07, Smart Hub 0x79 (tecla inicio_3), tv do quarto (TV Samsung), Catálogo instalado: base + ampliado (9.380 perfis)

### Community 172 - "Convivência entre agentes no PC"
Cohesion: 0.33
Nodes (5): Convivência entre agentes no PC, Passagem de trabalho, Quem é dono de quê, Travas de recursos exclusivos, Um branch por agente

### Community 173 - "Segurança do controle-ir: administração externa, armação e auditoria"
Cohesion: 0.33
Nodes (6): 1. Diagnóstico (código da 1.0.22, auditoria de 19/11), 2. Etapa 0 — armação diária local (1.0.23, implementada), 4. Etapa 2 — endurecer a execução (depois da Etapa 1), 5. Decisões do dono, 6. Limites que nenhuma etapa remove, Segurança do controle-ir: administração externa, armação e auditoria

### Community 174 - "3. Etapa 1 — painel externo com passkey"
Cohesion: 0.33
Nodes (6): 3. Etapa 1 — painel externo com passkey, 3a. Central de Controle (1.0.24, implementada) — `painel/`, 3b. Gateway OAuth na borda (1.0.26, implementada), 3c. Transparência: atividade, tela ao vivo e “em uso agora” (1.0.29), 3d. Canal direto celular ↔ Central (1.0.46 + PR da Central), Planejado (próximas etapas)

### Community 176 - ".test_sincronizar_com_painel_falso"
Cohesion: 0.47
Nodes (4): do_POST(), do_GET(), do_POST(), _r()

## Knowledge Gaps
- **1 isolated node(s):** `Versão do servidor (celular 1.0.4, repositório 1.0.5)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1054 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **80 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Regressões: cada erro vira um teste` connect `index.js` to `TestUnidades`, `TestParidadeDoBloqueio`, `ligar`?**
  _High betweenness centrality (0.105) - this node is a cross-community bridge._
- **Are the 6 inferred relationships involving `Servico` (e.g. with `ServidorMCP` and `Execucao`) actually correct?**
  _`Servico` has 6 INFERRED edges - model-reasoned connections that need verification._
- **What connects `Versão do servidor (celular 1.0.4, repositório 1.0.5)` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `index.js` be split into smaller, more focused modules?**
  _Cohesion score 0.05174190888476603 - nodes in this community are weakly interconnected._
- **Why does `CaoDeGuarda` connect `index.js` to `painel.py`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Should `Descoberta` be split into smaller, more focused modules?**
  _Cohesion score 0.12427409988385599 - nodes in this community are weakly interconnected._
- **Should `sinais.py` be split into smaller, more focused modules?**
  _Cohesion score 0.13 - nodes in this community are weakly interconnected._