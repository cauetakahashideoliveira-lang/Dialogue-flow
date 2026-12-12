# Graph Report - Dialogue-flow  (2026-12-12)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 4168 nodes · 9180 edges · 228 communities (138 shown, 90 thin omitted)
- Extraction: 94% EXTRACTED · 6% INFERRED · 0% AMBIGUOUS · INFERRED: 586 edges (avg confidence: 0.86)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `33ff420c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- index.js
- Descoberta
- geometria.py
- poses.py
- sinais.py
- package.json
- Controlador
- .passo
- TestExecutorObjetivo
- TestSonarFrequencia
- servico.py
- steps
- Execucao
- TestTelaPorArquivo
- sala/principal.py
- json
- Catalogo
- protocolos.py
- TestObjetivoVisaoEGrafo
- _extrair_imagens
- Instalador (instalar.sh)
- Tela
- HANDOFF.md
- jogador.py
- objetivo.py
- e2e.cjs
- math
- steps
- tela/principal.py
- Politica
- Tunel
- descobrir_rede/principal.py
- TestJogador
- TestPainel
- godmode-tracker.js
- Tarefas
- Servico
- piloto.py
- Conexao
- TestOuvirBipe
- subprocess
- ServidorMCP
- .cli
- TestGodModeAutoTune
- Registro
- modelo3d.py
- session-start.sh
- schema.sql
- TestSalaSimulada
- Modo deus — arquitetura evolutiva e mapa de oportunidades
- base64
- autorizar.js
- app.js
- numpy
- TestCapacidades
- Regressões: cada erro vira um teste
- modos/principal.py
- TestPiloto
- _apagar
- .anotar
- observador.py
- TestSono
- _json_da_resposta
- Passagem de bastão do Dialogue-flow
- ps4/principal.py
- varredura.py
- CelularFalso
- local.cjs
- TestAgentePC
- test_objetivo.py
- grade
- Vigias
- Piloto
- BluetoothAdapter
- tcl112.py
- arvore
- armado
- TestRegioesWeb
- scripts
- Celular
- criar_servidor
- TestVigia
- android.bluetooth.le.ScanResult
- TestProtocolos
- TestMudancas
- TestObservador
- Problemas já resolvidos (para não repetir)
- achar_pasta
- ps4/controle.py
- test_controle_ir.py
- shutil
- BluetoothClass
- gree_variante.py
- _melhor_caixa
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
- CLAUDE.md
- _iniciar
- TestGodModeStmEPontuacao
- ar do quarto (ar-condicionado Gree GWH09KF)
- sistema.py
- TestResumoInstrucoes
- TestJogador
- TestLeitorJava
- _Servidor
- test_sala_poses.py
- sonar/principal.py
- Canal
- AttributionSource
- construir_app_bluetooth.sh script
- TestServidorMCP
- Process
- emissor.py
- TestUnidades
- f
- analisar_faixas
- EmissorSimulado
- modulo_embutido
- Cerebros
- TestParidadeDoBloqueio
- mapa_mcp.py
- .test_memoria_guarda_so_o_caminho_certo_sem_desvios
- Motor
- Sincronizador
- controle_ir/cli.py
- Sinal
- tela.py
- TestVerATela
- painel.py
- Conexao
- random
- nome_da_chamada
- ._laco
- disparos.py
- PC na Central de Controle (agente do PC)
- pathlib
- agente_pc/cli.py
- .test_ping_sai_no_horario_mesmo_com_trafego
- Eco
- json
- TestCanal
- re
- _prever_parede
- Ar condicionado quarto 2 — Brastemp Clean (protocolo TCL112)
- _Gdi
- catalogo_base
- .test_sincronizar_com_painel_falso
- Segurança do controle-ir: administração externa, armação e auditoria
- TestServidorMCP
- PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)
- fundir
- Autonomia do planejador no POCO
- tv do quarto (TV Samsung)
- test_agente_pc.py
- .assinar_req
- Sala
- TestCasoReal20261211
- caixa
- TestRepositorio
- Grafo
- sala_cenas.py
- TestGabarito
- TestEfeitoDoUltimo
- retornos
- exemplo
- Base
- TestValidade
- Sonar da sala (capacidade `sala`)
- .startScan
- PlanoTest
- WebSocket
- _caminhos
- TestSessao
- Executor
- .main
- calibrar
- _concluir
- mudancas
- Varredura de 5 disparos
- assinatura
- fim
- novo_servico
- TestStockfishLocal
- .test_canal_repassa_chamada_e_aviso
- TestResolucao
- TestCalibracao
- Origens
- coleta.sh
- _carregar
- Relogio
- fundir_simples
- CaoDeGuarda
- 3. Etapa 1 — painel externo com passkey
- Looper
- associar
- .onAccessibilityEvent
- TestVocabulario
- TestGeometria
- TestSinal

## God Nodes (most connected - your core abstractions)
1. `Servico` - 56 edges
2. `permitido()` - 51 edges
3. `Celular` - 47 edges
4. `f()` - 45 edges
5. `main()` - 39 edges
6. `Tela` - 37 edges
7. `combinar()` - 37 edges
8. `Descoberta` - 36 edges
9. `TestTelaPorArquivo` - 36 edges
10. `Sinal` - 36 edges

## Surprising Connections (you probably didn't know these)
- `3b. Gateway OAuth na borda (1.0.26, implementada)` --references--> `TestPainel`  [INFERRED]
  docs/seguranca.md → testes/test_controle_ir.py
- `Regressões: cada erro vira um teste` --references--> `start()`  [INFERRED]
  docs/regressoes.md → testes/test_agente_pc.py
- `Resolução (`disparos.resolucao`)` --references--> `resolucao()`  [INFERRED]
  docs/sala.md → controle-ir/capacidades/sala/disparos.py
- `Junto com as outras capacidades` --references--> `resumo_bluetooth()`  [INFERRED]
  docs/sala.md → controle-ir/capacidades/sala/principal.py
- `Várias posições (sessão)` --references--> `combinar()`  [INFERRED]
  docs/sala.md → controle-ir/capacidades/sala/poses.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Regras para qualquer agente que opere os aparelhos** — docs_aparelhos_readme_regra_nome_exato_no_conector, docs_aparelhos_readme_regra_opcoes_antes_de_comandar, docs_aparelhos_readme_estado_completo, docs_aparelhos_readme_sinal_enviado_nao_e_confirmacao, docs_aparelhos_readme_regra_recurso_ausente_no_perfil, docs_aparelhos_readme_codigos_compartilhados_perfil_94 [EXTRACTED 1.00]
- **Criação de botão novo: gerar variante, testar com enviar_sinal, salvar com editar_aparelho** — docs_aparelhos_readme_criar_botao_novo, ferramentas_gree_variante, docs_aparelhos_quarto_ar_do_quarto_variante_gree_da_captura_real, controle_ir_controle_ir_servico_servico_enviar_sinal, controle_ir_controle_ir_servico_servico_editar_aparelho [INFERRED 0.85]
- **Fluxo de descoberta com número falado (buscar, pausar, retestar, confirmar)** — docs_estado_atual_anuncio_por_voz, controle_ir_controle_ir_servico_servico_buscar, controle_ir_controle_ir_servico_servico_pausar, controle_ir_controle_ir_servico_servico_retestar, controle_ir_controle_ir_servico_servico_confirmar [INFERRED 0.85]

## Communities (228 total, 90 thin omitted)

### Community 0 - "index.js"
Cohesion: 0.06
Nodes (80): abrirCanal(), acaoDono(), ackCelular(), agora(), aleatorio(), aparelhoDoToken(), assinar(), assinarRequisicao() (+72 more)

### Community 1 - "Descoberta"
Cohesion: 0.13
Nodes (3): agora(), Descoberta, ErroDescoberta

### Community 2 - "geometria.py"
Cohesion: 0.06
Nodes (27): achar_teto(), ajustar(), _caixas(), candidatos(), casar(), combinar(), _contam(), direcao() (+19 more)

### Community 3 - "poses.py"
Cohesion: 0.08
Nodes (23): _ambiguidade(), _categoria(), combinar(), _contexto(), _descrever_hip(), _eco_saida(), _ecos(), _espelho() (+15 more)

### Community 4 - "sinais.py"
Cohesion: 0.07
Nodes (12): broadlink_para_pulsos(), _classes(), ErroSinal, impressao_bruta(), limitar_duracao(), normalizar_pulsos(), pronto_para_pulsos(), pulsos_para_broadlink() (+4 more)

### Community 5 - "package.json"
Cohesion: 0.13
Nodes (18): dependencies, @cloudflare/workers-oauth-provider@1.2.4, @simplewebauthn/server@14.1.0, description, devDependencies, playwright@1.62.1, @simplewebauthn/browser@14.0.0, wrangler@4.165.0 (+10 more)

### Community 6 - "Controlador"
Cohesion: 0.13
Nodes (10): executar(), hora_legivel(), Controlador, Etapa, executar(), Plano, normalizar_valor(), valores_equivalentes() (+2 more)

### Community 7 - ".passo"
Cohesion: 0.10
Nodes (9): compactos(), eventos(), _Executor, els_fn(), relevantes(), _Falha, _Interrompido, _janela_curta() (+1 more)

### Community 9 - "TestSonarFrequencia"
Cohesion: 0.06
Nodes (8): _carregar(), _Resposta, TestDescobrirRedeSemWifi, TestDiagnosticoRede, urlopen(), TestSonarFrequencia, testar(), TestTermometroSemResposta

### Community 11 - "steps"
Cohesion: 0.11
Nodes (20): runs-on, steps, jobs, central, servico, name, on, pull_request (+12 more)

### Community 12 - "Execucao"
Cohesion: 0.20
Nodes (4): classificar(), Execucao, autorizar, tarefa

### Community 14 - "sala/principal.py"
Cohesion: 0.09
Nodes (26): f(), acao_modelo3d(), anteriores(), buscar_bluetooth(), compilar(), _duas_bandas(), _eu(), fundir() (+18 more)

### Community 15 - "json"
Cohesion: 0.19
Nodes (13): analisar_trecho(), comandar_ar(), gravar_json(), laco(), ler_json(), _linhas(), main(), _quadros_db() (+5 more)

### Community 16 - "Catalogo"
Cohesion: 0.10
Nodes (13): Catalogo, estado_representativo(), exportar_jsonl(), importar_flipper(), importar_jsonl(), importar_smartir(), metadados_flipper(), normalizar_marca() (+5 more)

### Community 17 - "protocolos.py"
Cohesion: 0.16
Nodes (16): _bits_bytes_lsb(), _bits_lsb(), codificar(), decodificar(), ErroProtocolo, EspecPDWM, _int_lsb(), _juntar_niveis() (+8 more)

### Community 18 - "TestObjetivoVisaoEGrafo"
Cohesion: 0.12
Nodes (9): CelularWeb, estado_da_captura(), decidir(), TestObjetivoVisaoEGrafo, dec(), jul(), olh(), olhar() (+1 more)

### Community 19 - "_extrair_imagens"
Cohesion: 0.40
Nodes (3): _extrair_imagens(), varrer(), TestImagensAninhadas

### Community 20 - "Instalador (instalar.sh)"
Cohesion: 0.70
Nodes (4): etapa(), falha(), ok(), instalar.sh script

### Community 22 - "HANDOFF.md"
Cohesion: 0.16
Nodes (7): Consultas pequenas, Controle Geral, Qual ferramenta escolher, Segurança e recuperação, Comparação do planejador de missões no POCO, Rodada, Licenças dos dados de controle

### Community 23 - "jogador.py"
Cohesion: 0.06
Nodes (13): centro_x(), Cerebro, Estados, fracao_cor(), Jogador, escrever(), mascara_cor(), medir() (+5 more)

### Community 24 - "objetivo.py"
Cohesion: 0.16
Nodes (14): busca(), concluido(), inteiro(), interruptor(), melhor(), no_retangulo(), norm(), proibido() (+6 more)

### Community 25 - "e2e.cjs"
Cohesion: 0.12
Nodes (11): celular(), { chromium }, { execFileSync, spawn }, filhos, fs, nodeCrypto, os, PASTA (+3 more)

### Community 26 - "math"
Cohesion: 0.09
Nodes (19): _apoio(), _candidatos(), _casar(), _chave(), _comparar(), _dentro(), _escolher_objetos(), _faltas() (+11 more)

### Community 27 - "steps"
Cohesion: 0.11
Nodes (17): jobs, pacote, name, on, push, workflow_dispatch, runs-on, steps (+9 more)

### Community 28 - "tela/principal.py"
Cohesion: 0.06
Nodes (32): _caixa(), _carregar_objetivo(), _chave(), classe_janela(), _conflitos(), _contar(), curto(), dentro() (+24 more)

### Community 29 - "Politica"
Cohesion: 0.18
Nodes (5): armar_cli(), exec_cli(), Politica, registrar_auditoria(), fim_do_dia()

### Community 31 - "descobrir_rede/principal.py"
Cohesion: 0.12
Nodes (21): classificar(), ficha_upnp(), ip_do_wifi(), ler_inventarios(), main(), sondar(), ssdp(), tcp() (+13 more)

### Community 32 - "TestJogador"
Cohesion: 0.08
Nodes (7): ConexaoFalsa, Gravador, _mod(), TestComandos, TestCompatPyAV, TestConexaoLaco, TestTecnico

### Community 33 - "TestPainel"
Cohesion: 0.11
Nodes (4): TestPainel, do_GET(), aplicar(), aplicar()

### Community 34 - "godmode-tracker.js"
Cohesion: 0.22
Nodes (4): flagPath, fs, os, path

### Community 35 - "Tarefas"
Cohesion: 0.13
Nodes (4): decodificar(), preparar(), _sem_janela(), Tarefas

### Community 36 - "Servico"
Cohesion: 0.14
Nodes (4): ErroUso, Servico, Perfil SmartIR climate/1184 Gree GWH09KF (catálogo nº 105), Perfil Gree Unknown (catálogo nº 102), descartado

### Community 37 - "piloto.py"
Cohesion: 0.11
Nodes (10): calcular(), ev(), _confianca(), escolher_pela_conta(), fen(), gravar_memoria(), minha_cor(), quem_mexeu() (+2 more)

### Community 38 - "Conexao"
Cohesion: 0.10
Nodes (7): compat_av(), _flag(), video_codec(), Conexao, _ligar_log(), _Memoria, ultimas_linhas()

### Community 40 - "subprocess"
Cohesion: 0.09
Nodes (19): carga_cpu_1min(), js(), ler(), ligado_ha_horas(), main(), rodar(), analisar(), comparar() (+11 more)

### Community 41 - "ServidorMCP"
Cohesion: 0.17
Nodes (3): resumo_instrucoes(), mapa_curto(), ServidorMCP

### Community 42 - ".cli"
Cohesion: 0.19
Nodes (3): TestSegundoPlano, abrir_console(), reiniciado()

### Community 43 - "TestGodModeAutoTune"
Cohesion: 0.11
Nodes (5): _Base, _ComServidor, TestGodModeAprendizado, TestGodModeAutoTune, TestGodModeModelos

### Community 44 - "Registro"
Cohesion: 0.21
Nodes (5): ErroCapacidade, _hash(), _manifesto(), Registro, capacidade_cli()

### Community 45 - "modelo3d.py"
Cohesion: 0.09
Nodes (21): _caixa(), cena(), dentro(), sala(), data_br(), _dot(), frase(), _girar() (+13 more)

### Community 47 - "schema.sql"
Cohesion: 0.11
Nodes (18): aparelhos, chamadas, config, convites, credenciais, desafios, efetivo, estado (+10 more)

### Community 48 - "TestSalaSimulada"
Cohesion: 0.06
Nodes (7): _mod(), _simular(), TestCapacidade, gravar(), run(), TestRegressoes, TestSalaSimulada

### Community 49 - "Modo deus — arquitetura evolutiva e mapa de oportunidades"
Cohesion: 0.11
Nodes (18): 10. Hipóteses de produto (a investigar), 1. O que mais surpreende (com fundamento), 2. Gargalo principal e o primeiro avanço (implementado), 3. Arquitetura evolutiva, 4. Mapa de oportunidades, 5. Conexões que mais aumentam a capacidade de criar conexões, 6. Limites reais (onde está a barreira), 7. Autonomia com responsabilidade (+10 more)

### Community 50 - "base64"
Cohesion: 0.08
Nodes (10): filtro(), ler_recortes(), main(), reduzir(), validar_recorte(), aplicar(), interpretar(), montar_pedido() (+2 more)

### Community 51 - "autorizar.js"
Cohesion: 0.73
Nodes (5): api(), decidir(), digital(), msg(), preparar()

### Community 52 - "app.js"
Cohesion: 0.21
Nodes (22): acao(), api(), armar(), ativos(), aviso(), carregar(), celular(), comDigital() (+14 more)

### Community 53 - "numpy"
Cohesion: 0.08
Nodes (23): achar_deslocamento(), analisar(), hs_de(), _atraso_mics(), coerencia(), deconv_analitico(), deslocamento_blocos(), ecos_banda() (+15 more)

### Community 55 - "Regressões: cada erro vira um teste"
Cohesion: 0.12
Nodes (16): _cm(), _de_cima(), _explorar(), _grade(), _instrucao(), _media_teto(), _novo_id(), _num() (+8 more)

### Community 56 - "modos/principal.py"
Cohesion: 0.09
Nodes (27): Android, aplicar_toque(), aplicar_volume(), atalho(), _avisar(), _chave(), _cond(), definir() (+19 more)

### Community 57 - "TestPiloto"
Cohesion: 0.09
Nodes (7): TestPiloto, do_POST(), local(), elementos(), mover(), tocar(), robo()

### Community 58 - "_apagar"
Cohesion: 0.21
Nodes (8): Ajudante, _apagar(), captura(), foto_rapida(), _jar(), _jpeg(), capturar(), _pasta_troca()

### Community 59 - ".anotar"
Cohesion: 0.10
Nodes (5): BluetoothDevice, ScanRecord, ScanResult, ParcelUuid, SparseArray

### Community 60 - "observador.py"
Cohesion: 0.12
Nodes (9): relatar_uso(), Amostra, apps_usando(), _capacidades_rodando(), em_uso(), quadro(), recursos_do_comando(), _tarefas() (+1 more)

### Community 61 - "TestSono"
Cohesion: 0.16
Nodes (3): _carregar_cap(), TestSonar, TestSono

### Community 62 - "_json_da_resposta"
Cohesion: 0.11
Nodes (16): _json_da_resposta(), _julgar(), julgar(), _modelo_do_nivel(), _objetivo(), abrir(), abrir_url(), aplicar_regras() (+8 more)

### Community 63 - "Passagem de bastão do Dialogue-flow"
Cohesion: 0.13
Nodes (15): Arquitetura, Central de Controle no Cloudflare, Configuração por instalação, Continuar em OUTRO repositório, Desenvolver e testar, Mapa do repositório, Missões, rotas e piloto, O que aconteceu até aqui (+7 more)

### Community 64 - "ps4/principal.py"
Cohesion: 0.13
Nodes (26): cmd_comando(), fundo(), cmd_habilidade(), cmd_jogador(), codificar(), Estado, executar(), _frente() (+18 more)

### Community 65 - "varredura.py"
Cohesion: 0.04
Nodes (64): acumulado(), aguardar(), analisar_ruido(), _arq_parar(), _arq_trava(), avaliar(), banda_principal(), blocos_da_sessao() (+56 more)

### Community 66 - "CelularFalso"
Cohesion: 0.17
Nodes (3): _carregar(), CelularFalso, TestModos

### Community 67 - "local.cjs"
Cohesion: 0.13
Nodes (7): { mkdtemp, rm }, { once }, path, { randomBytes }, { spawn }, { tmpdir }, { unstable_dev }

### Community 68 - "TestAgentePC"
Cohesion: 0.17
Nodes (3): b64u(), CentralFalsa, TestAgentePC

### Community 70 - "grade"
Cohesion: 0.10
Nodes (16): _abrir(), aplicar_regras(), els_fn(), calma(), elementos(), fechar_anuncio(), tocar(), grade() (+8 more)

### Community 71 - "Vigias"
Cohesion: 0.14
Nodes (8): _converter(), disparou(), norm(), numero(), satisfaz(), validar(), Vigias, laco()

### Community 72 - "Piloto"
Cohesion: 0.14
Nodes (4): caixa_da_pergunta(), ler_chave(), Piloto, p()

### Community 74 - "tcl112.py"
Cohesion: 0.17
Nodes (11): arquivos_cc0(), main(), broadlink(), ErroTcl, estado(), _hex(), main(), perfil() (+3 more)

### Community 75 - "arvore"
Cohesion: 0.17
Nodes (8): analisar_web(), arvore(), andar(), ler_bounds(), regioes(), _privado(), regioes_visuais(), regioes_web()

### Community 78 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, deploy, dev, test:e2e

### Community 80 - "criar_servidor"
Cohesion: 0.22
Nodes (13): criar_servidor(), _corpo(), do_DELETE(), do_GET(), do_OPTIONS(), do_POST(), _json(), local_ok() (+5 more)

### Community 84 - "TestMudancas"
Cohesion: 0.13
Nodes (5): Audio, _blocos(), _passa_baixa(), TestFaixas, TestMudancas

### Community 86 - "Problemas já resolvidos (para não repetir)"
Cohesion: 0.17
Nodes (16): Anúncio dos testes (v1.0.1), Catálogo instalado: base + ampliado (9.380 perfis), Celular, Conector Controle master (MCP sem login, URL com segredo), Conector no Claude, Correção do curl CANNOT LINK EXECUTABLE (apt update && apt full-upgrade), Emissor IR do celular (30, 33, 36, 38, 40 e 56 kHz), Estado atual da instalação (17/11/2026) (+8 more)

### Community 87 - "achar_pasta"
Cohesion: 0.18
Nodes (10): achar_pasta(), blocos(), estado(), pasta_pose(), _pose(), preparar(), raiz(), relatorio_sessao() (+2 more)

### Community 88 - "ps4/controle.py"
Cohesion: 0.16
Nodes (8): botao(), ErroComando, executar(), lado(), _limitar(), normalizar(), ponto(), texto_para_passos()

### Community 89 - "test_controle_ir.py"
Cohesion: 0.10
Nodes (45): atualizar_sistema, buscar, capacidades, confirmar, consultar, controlar, distinguir, editar_aparelho (+37 more)

### Community 90 - "shutil"
Cohesion: 0.08
Nodes (26): buscar(), buscar_app(), buscar_shell(), classificar(), compilar(), distancia(), guardar(), _ler_marca() (+18 more)

### Community 92 - "gree_variante.py"
Cohesion: 0.21
Nodes (10): checksum(), ErroGree, flipper(), gerar(), _indice_espaco(), ler_bytes(), main(), perfil() (+2 more)

### Community 93 - "_melhor_caixa"
Cohesion: 0.11
Nodes (16): _aceitavel(), _ajuste_fino(), _ang(), _atribuir(), _distinto(), _escolhidas(), _exclusivas(), _giro_caixa() (+8 more)

### Community 96 - "normalizar"
Cohesion: 0.09
Nodes (21): Aparelhos, capacidades(), _curto(), ErroAparelho, _faixa_txt(), _linhas_aparelho(), resumo_aparelho(), resumo_compacto() (+13 more)

### Community 97 - "test_consistencia.py"
Cohesion: 0.11
Nodes (5): _estado_celular(), TestAtualizacaoRecompila, TestEstadoCelularSemProc, TestFerramentasDaMissao, TestResumoSemRepeticao

### Community 99 - "Autorizacao"
Cohesion: 0.17
Nodes (3): Autorizacao, gerar_segredo(), totp()

### Community 100 - "Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude"
Cohesion: 0.12
Nodes (16): Acesso com a digital e Termux:Widget, Botão Stockfish para estudos, Capacidades plugáveis (ferramentas novas sem mexer no núcleo), Cobertura dos testes, Como funciona, Conectar ao ChatGPT ou ao Claude, Descoberta, Desenvolvimento (+8 more)

### Community 104 - "ambiente_missao.py"
Cohesion: 0.23
Nodes (8): consultar_modelo(), contexto(), palavras(), relevancia(), escolher(), executar(), planejar(), RespostaDePlanoInvalida

### Community 105 - "Contribuir com o Dialogue-flow"
Cohesion: 0.40
Nodes (5): Central de Controle em desenvolvimento, Contribuir com o Dialogue-flow, Fluxo de contribuição, Primeiro teste no computador ou na nuvem, Usar uma conta e um aparelho próprios

### Community 106 - "Bluetooth"
Cohesion: 0.15
Nodes (5): Runnable, Bluetooth, Runnable, ScanSettings, Builder

### Community 107 - "CLAUDE.md"
Cohesion: 0.27
Nodes (4): Contexto para o Claude Code, Skill graphify (query, explain, path, update), Pacote do celular dist/controle-ir.zip, empacotar.sh script

### Community 108 - "_iniciar"
Cohesion: 0.14
Nodes (11): avisar(), _aviso(), _iniciar(), ao_mudar_url(), encerrar(), gravar_estado(), reduzir(), mostrar_url() (+3 more)

### Community 110 - "ar do quarto (ar-condicionado Gree GWH09KF)"
Cohesion: 0.16
Nodes (14): ar do escritório (ar-condicionado Carrier), Perfil SmartIR Carrier Unknown (catálogo nº 94), ar condicionado laboratório (ar-condicionado Midea), Tecla de oscilação do perfil Ferroli/York (oscilacao_alternar), ar do quarto (ar-condicionado Gree GWH09KF), Extra modo_turbo: turbo + oscilação + visor apagado (quadro 49 00 10 50 01 20 00 50), Extra oscilacao_alternar do Gree (quadro 49 00 20 50 01 20 00 50), Extra x_luz: visor desligado (quadro 09 00 00 50 00 20 00 50) (+6 more)

### Community 111 - "sistema.py"
Cohesion: 0.21
Nodes (11): cpu_uso(), discos(), _em_cache(), ligado_ha(), memoria(), nvidia(), placas_windows(), processador() (+3 more)

### Community 115 - "TestLeitorJava"
Cohesion: 0.05
Nodes (7): _carregar(), TestAppAuxiliar, TestBuscarNoCelular, TestClassificacao, TestCompilar, TestLeitorJava, TestTelaDicaDoCampo

### Community 117 - "test_sala_poses.py"
Cohesion: 0.05
Nodes (20): _amb_teto(), _ang(), _bloco_celular(), _bloco_livre(), _caixa(), _caso_real(), _dono(), _ecos_reais() (+12 more)

### Community 118 - "sonar/principal.py"
Cohesion: 0.21
Nodes (10): analisar_sonar(), escolher_e_testar(), frequencia_lembrada(), gerar_tom(), lembrar(), main(), sugestao_sem_tom(), testar() (+2 more)

### Community 127 - "emissor.py"
Cohesion: 0.18
Nodes (4): sensores(), Emissor, EmissorTermux, ErroEmissor

### Community 128 - "TestUnidades"
Cohesion: 0.12
Nodes (5): escapar_sendkeys(), TestUnidades, commit(), git(), start()

### Community 129 - "f"
Cohesion: 0.12
Nodes (26): agir(), _ajudante(), app_em_foco(), bloqueado(), bloqueados(), _bloqueio_de_toque(), dump_ui(), estado_rapido() (+18 more)

### Community 130 - "analisar_faixas"
Cohesion: 0.13
Nodes (9): analisar_faixas(), _dois(), _eco(), _janelas(), _leitura_pia(), _nome(), _pulso(), resolucao() (+1 more)

### Community 131 - "EmissorSimulado"
Cohesion: 0.20
Nodes (3): EmissorSimulado, TestDescoberta, TestMapaMCP

### Community 133 - "modulo_embutido"
Cohesion: 0.26
Nodes (9): modulo_embutido(), _retomar_vigias(), abrir(), configurar(), estudar(), ler_preferencias(), mostrar(), piloto_local() (+1 more)

### Community 134 - "Cerebros"
Cohesion: 0.14
Nodes (5): Cerebros, ao_texto(), julgar_depois(), corpo_api(), prompt_quiz()

### Community 136 - "mapa_mcp.py"
Cohesion: 0.22
Nodes (6): camada(), catalogo(), escrever(), guia(), id_ferramenta(), verificar()

### Community 140 - "controle_ir/cli.py"
Cohesion: 0.09
Nodes (34): ampliar_catalogo(), _api(), arquivo_boot(), atualizar(), boot_ativado(), caminho_log(), _carimbo_catalogo(), carregar_config() (+26 more)

### Community 141 - "Sinal"
Cohesion: 0.12
Nodes (19): adicionar_comando(), comando(), ErroFormato, escrever_flipper(), exportar(), _hex_le(), importar_texto(), indice_comandos() (+11 more)

### Community 142 - "tela.py"
Cohesion: 0.09
Nodes (9): _caminho(), Ferramentas, area_da_captura(), codificar(), gdi(), plano_montagem(), rodar_ps(), Tela (+1 more)

### Community 144 - "painel.py"
Cohesion: 0.15
Nodes (13): painel_cli(), _b64(), estado_valido(), _eventos_novos(), gravar(), _http(), ler(), _log_padrao() (+5 more)

### Community 146 - "random"
Cohesion: 0.46
Nodes (4): agenda(), analisar(), extras(), percentil95()

### Community 148 - "._laco"
Cohesion: 0.31
Nodes (3): chave_quiz(), norm(), quiz_da_tela()

### Community 149 - "disparos.py"
Cohesion: 0.18
Nodes (7): _db(), _env_grade(), _faixa(), _faixa_de(), ler_resposta(), resumo_faixas(), salvar_resposta()

### Community 150 - "PC na Central de Controle (agente do PC)"
Cohesion: 0.25
Nodes (7): Ferramentas, Instalar no PC, Limites, Manter ligado, PC na Central de Controle (agente do PC), Religar o PC e o botão "Ligar Agente PC", Testes

### Community 151 - "pathlib"
Cohesion: 0.09
Nodes (10): cena_disparos(), _girar(), gravar(), _imagens(), pessoa_respirando(), resposta(), simular(), _sinc_frac() (+2 more)

### Community 152 - "agente_pc/cli.py"
Cohesion: 0.08
Nodes (20): CanalPC, desligar(), estado(), ligar(), reduzir(), log(), main(), manter_acordado() (+12 more)

### Community 158 - "json"
Cohesion: 0.29
Nodes (9): avaliar(), bateria(), gravar(), historico(), ler_conf(), main(), medir(), tendencia() (+1 more)

### Community 160 - "re"
Cohesion: 0.08
Nodes (19): achar(), achar_regra(), atividade_no_topo(), botao_fechar(), casas_xadrez(), escapar_input_text(), foto(), _ferramentas_piloto() (+11 more)

### Community 161 - "_prever_parede"
Cohesion: 0.18
Nodes (7): _completar(), _imagens(), _mq(), jac(), normal(), _prever_parede(), _previsoes()

### Community 162 - "Ar condicionado quarto 2 — Brastemp Clean (protocolo TCL112)"
Cohesion: 0.22
Nodes (8): Ar condicionado quarto 2 — Brastemp Clean (protocolo TCL112), Como foi identificado (22/11), Formato (TCL112, 2 quadros de 14 bytes, LSB primeiro, 38 kHz), Frases, Parâmetros do perfil, Regenerar o perfil no celular, Ressalvas, Testado no aparelho

### Community 165 - ".test_sincronizar_com_painel_falso"
Cohesion: 0.47
Nodes (4): do_POST(), do_GET(), do_POST(), _r()

### Community 166 - "Segurança do controle-ir: administração externa, armação e auditoria"
Cohesion: 0.33
Nodes (6): 1. Diagnóstico (código da 1.0.22, auditoria de 19/11), 2. Etapa 0 — armação diária local (1.0.23, implementada), 4. Etapa 2 — endurecer a execução (depois da Etapa 1), 5. Decisões do dono, 6. Limites que nenhuma etapa remove, Segurança do controle-ir: administração externa, armação e auditoria

### Community 168 - "PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)"
Cohesion: 0.33
Nodes (6): Instalação no Termux (uma vez, com o sistema armado), Jogador que aprende (`acao=jogador`), Limites medidos/esperados, Preparo (uma vez), PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+), Uso

### Community 170 - "fundir"
Cohesion: 0.16
Nodes (9): _br(), estatisticas(), fundir(), _fundir_trilha(), _mediana_ou(), _qualidade(), _r(), _tardios() (+1 more)

### Community 172 - "Autonomia do planejador no POCO"
Cohesion: 0.40
Nodes (5): Autonomia do planejador no POCO, Dados e reprodução, Próxima bateria, Revisões medidas, Robustez do componente

### Community 174 - "tv do quarto (TV Samsung)"
Cohesion: 0.27
Nodes (8): Macro abrir Netflix (inicio_3 + ok), Macro abrir YouTube (pendente), Perfil Flipper-IRDB Samsung TV Full (catálogo nº 2331), Protocolo Samsung32, endereço 0x07, Smart Hub 0x79 (tecla inicio_3), tv do quarto (TV Samsung), Macros de sequência (editar_aparelho(macro=...), 0,45 s entre teclas), Versão do servidor (celular 1.0.4, repositório 1.0.5)

### Community 175 - "test_agente_pc.py"
Cohesion: 0.24
Nodes (12): Computador, pc_atualizar, pc_consultar, pc_editar_arquivo, pc_entrada, pc_escrever_arquivo, pc_executar, pc_ler_arquivo (+4 more)

### Community 179 - "caixa"
Cohesion: 0.16
Nodes (8): caixa(), com_divisoria(), com_movel(), em_l(), _girar(), _girar_cena(), f(), seg()

### Community 182 - "sala_cenas.py"
Cohesion: 0.23
Nodes (6): avaliar(), certa(), _dentro(), _geometria(), _objetos(), _ponto_dentro()

### Community 183 - "TestGabarito"
Cohesion: 0.29
Nodes (3): eco(), r_de(), TestGabarito

### Community 185 - "retornos"
Cohesion: 0.20
Nodes (6): _bloqueado(), disparos(), _dobra(), _juntar(), retornos(), topo()

### Community 186 - "exemplo"
Cohesion: 0.22
Nodes (6): cena(), com_pontos(), ecos(), exemplo(), lixo(), vazia()

### Community 187 - "Base"
Cohesion: 0.18
Nodes (4): Base, TestModelo3D, TestTrabalhador, TestTravaEParada

### Community 190 - "Sonar da sala (capacidade `sala`)"
Cohesion: 0.20
Nodes (10): Como funciona, Como subir a precisão, Como usar, Junto com as outras capacidades, Limites, Pesquisa que embasou, Privacidade, Quanto acerta (+2 more)

### Community 195 - "_caminhos"
Cohesion: 0.22
Nodes (4): _caminhos(), _corte(), _quina_concava(), _refletir()

### Community 199 - "calibrar"
Cohesion: 0.29
Nodes (4): calibrar(), custo_limiar(), _melhor_corte(), taxas()

### Community 200 - "_concluir"
Cohesion: 0.29
Nodes (4): _br1(), _concluir(), _espalhado(), _lugares()

### Community 201 - "mudancas"
Cohesion: 0.29
Nodes (4): _envs(), _grupos(), mudancas(), O que mudou entre os disparos (`disparos.mudancas`)

### Community 202 - "Varredura de 5 disparos"
Cohesion: 0.25
Nodes (7): parametros_fusao(), Aquisição, Associação e fusão dos ecos (`disparos.fundir`), Registros e coleta, Resolução (`disparos.resolucao`), Varredura de 5 disparos, Várias posições (sessão)

### Community 203 - "assinatura"
Cohesion: 0.29
Nodes (5): area_cega(), assinatura(), assinar(), cega_de(), regioes()

### Community 204 - "fim"
Cohesion: 0.38
Nodes (5): fim(), ler_resposta(), numerico(), textos_da_tela(), titulo()

### Community 206 - "novo_servico"
Cohesion: 0.06
Nodes (5): novo_servico(), TestExecucao, TestImagemNoMcp, TestTela, TestTermometro

### Community 208 - "TestStockfishLocal"
Cohesion: 0.15
Nodes (3): escrever(), TestStockfishLocal, linha()

### Community 215 - "coleta.sh"
Cohesion: 0.70
Nodes (4): cap(), esperar(), numero(), coleta.sh script

### Community 227 - "3. Etapa 1 — painel externo com passkey"
Cohesion: 0.33
Nodes (6): 3. Etapa 1 — painel externo com passkey, 3a. Central de Controle (1.0.24, implementada) — `painel/`, 3b. Gateway OAuth na borda (1.0.26, implementada), 3c. Transparência: atividade, tela ao vivo e “em uso agora” (1.0.29), 3d. Canal direto celular ↔ Central (1.0.46 + PR da Central), Planejado (próximas etapas)

### Community 230 - "associar"
Cohesion: 0.40
Nodes (3): associar(), _atualizar(), _veto_kappa()

## Knowledge Gaps
- **1 isolated node(s):** `Versão do servidor (celular 1.0.4, repositório 1.0.5)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1446 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **90 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Regressões: cada erro vira um teste` connect `Regressões: cada erro vira um teste` to `index.js`, `varredura.py`, `analisar_faixas`, `geometria.py`, `poses.py`, `CaoDeGuarda`, `TestUnidades`, `TestParidadeDoBloqueio`, `TestSessao`, `Varredura de 5 disparos`, `TestCasoReal20261211`, `numpy`, `HANDOFF.md`, `test_sala_poses.py`, `agente_pc/cli.py`?**
  _High betweenness centrality (0.059) - this node is a cross-community bridge._
- **What connects `Versão do servidor (celular 1.0.4, repositório 1.0.5)` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `index.js` be split into smaller, more focused modules?**
  _Cohesion score 0.058363858363858365 - nodes in this community are weakly interconnected._
- **Why does `combinar()` connect `poses.py` to `_prever_parede`, `Varredura de 5 disparos`, `Regressões: cada erro vira um teste`, `math`, `_melhor_caixa`, `json`?**
  _High betweenness centrality (0.030) - this node is a cross-community bridge._
- **Should `Descoberta` be split into smaller, more focused modules?**
  _Cohesion score 0.12926829268292683 - nodes in this community are weakly interconnected._
- **Why does `mudarEstado()` connect `index.js` to `Regressões: cada erro vira um teste`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Should `geometria.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05925925925925926 - nodes in this community are weakly interconnected._