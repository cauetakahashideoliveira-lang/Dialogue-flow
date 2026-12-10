# Graph Report - Dialogue-flow  (2026-12-10)

## Corpus Check
- 161 files · ~252,298 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 3, .ir 3, .jsonl 2)

## Summary
- 3590 nodes · 7929 edges · 197 communities (116 shown, 81 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 557 edges (avg confidence: 0.86)
- Token cost: 157,587 input · 0 output

## Graph Freshness
- Built from commit: `f11acd75`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- index.js
- Descoberta
- TestPainel
- TestVocabulario
- broadlink_para_pulsos
- package.json
- Controlador
- agir
- TestExecutorObjetivo
- TestSonarFrequencia
- test_controle_ir.py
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
- jogador.py
- objetivo.py
- e2e.cjs
- nome_da_chamada
- steps
- tela/principal.py
- sala/principal.py
- Tunel
- descobrir_rede/principal.py
- TestJogador
- TestCapacidade
- godmode-tracker.js
- Tarefas
- vocabulario.py
- ._laco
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
- painel.py
- Modo deus — arquitetura evolutiva e mapa de oportunidades
- base64
- autorizar.js
- app.js
- Canal
- TestTela
- Autonomia do planejador no POCO
- modos/principal.py
- TestPiloto
- ver
- .anotar
- ErroEmissor
- TestSono
- _objetivo
- Passagem de bastão do Dialogue-flow
- ps4/principal.py
- Servico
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
- math
- observador.py
- _iniciar
- bluetooth/principal.py
- .pareados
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
- Contribuir com o Dialogue-flow
- Bluetooth
- tv do quarto (TV Samsung)
- Notificador
- TestGodModeStmEPontuacao
- .controlar
- sistema.py
- Sala
- TestCapacidades
- TestBuscarNoCelular
- _Servidor
- executar
- sonar/principal.py
- geometria.py
- AttributionSource
- construir_app_bluetooth.sh script
- TestServidorMCP
- Process
- eventos
- TestUnidades
- agir
- Politica
- TestStockfishLocal
- varredura.py
- modelo3d.py
- tcl112.py
- .test_memoria_guarda_so_o_caminho_certo_sem_desvios
- Motor
- numpy
- controle_ir/cli.py
- Sinal
- .visao
- Execucao
- Sincronizador
- Conexao
- TestTunel
- TestLeitorJava
- TestAppAuxiliar
- hashlib
- PC na Central de Controle (agente do PC)
- Variante Gree a partir da captura real (troca só os bits)
- carregar_config
- TestClassificacao
- TestImagemNoMcp
- PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)
- Eco
- piloto.py
- TestSalaSimulada
- TestRepositorio
- Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude
- candidatos
- main
- analisar.py
- servico.py
- Sonar da sala (capacidade `sala`)
- .servir_painel
- .test_ping_sai_no_horario_mesmo_com_trafego
- TestCanal
- _explicados
- combinar
- conexao.py
- catalogo_base
- 3. Etapa 1 — painel externo com passkey
- .test_sincronizar_com_painel_falso
- gravar
- medidas
- ._responder_por_visao
- Aprimorar o mapeamento acústico de ambientes com o celular
- Tela
- .pedir
- veredito
- Regressões: cada erro vira um teste
- calibrar
- TestTermometro
- _simular
- _carregar
- TestGreeVariante
- coleta.sh
- interpretar
- fundir_simples
- abrir_console

## God Nodes (most connected - your core abstractions)
1. `Servico` - 54 edges
2. `Celular` - 47 edges
3. `f()` - 47 edges
4. `main()` - 38 edges
5. `Tela` - 37 edges
6. `Descoberta` - 36 edges
7. `TestTelaPorArquivo` - 36 edges
8. `Sinal` - 36 edges
9. `Catalogo` - 34 edges
10. `_iniciar()` - 34 edges

## Surprising Connections (you probably didn't know these)
- `Junto com as outras capacidades` --references--> `resumo_bluetooth()`  [INFERRED]
  docs/sala.md → controle-ir/capacidades/sala/principal.py
- `Regressões: cada erro vira um teste` --references--> `start()`  [INFERRED]
  docs/regressoes.md → testes/test_agente_pc.py
- `3b. Gateway OAuth na borda (1.0.26, implementada)` --references--> `TestPainel`  [INFERRED]
  docs/seguranca.md → testes/test_controle_ir.py
- `Regressões: cada erro vira um teste` --references--> `casar()`  [INFERRED]
  docs/regressoes.md → controle-ir/capacidades/sala/geometria.py
- `Regressões: cada erro vira um teste` --references--> `ajustar()`  [INFERRED]
  docs/regressoes.md → controle-ir/capacidades/sala/geometria.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Regras para qualquer agente que opere os aparelhos** — docs_aparelhos_readme_regra_nome_exato_no_conector, docs_aparelhos_readme_regra_opcoes_antes_de_comandar, docs_aparelhos_readme_estado_completo, docs_aparelhos_readme_sinal_enviado_nao_e_confirmacao, docs_aparelhos_readme_regra_recurso_ausente_no_perfil, docs_aparelhos_readme_codigos_compartilhados_perfil_94 [EXTRACTED 1.00]
- **Criação de botão novo: gerar variante, testar com enviar_sinal, salvar com editar_aparelho** — docs_aparelhos_readme_criar_botao_novo, ferramentas_gree_variante, docs_aparelhos_quarto_ar_do_quarto_variante_gree_da_captura_real, controle_ir_controle_ir_servico_servico_enviar_sinal, controle_ir_controle_ir_servico_servico_editar_aparelho [INFERRED 0.85]
- **Fluxo de descoberta com número falado (buscar, pausar, retestar, confirmar)** — docs_estado_atual_anuncio_por_voz, controle_ir_controle_ir_servico_servico_buscar, controle_ir_controle_ir_servico_servico_pausar, controle_ir_controle_ir_servico_servico_retestar, controle_ir_controle_ir_servico_servico_confirmar [INFERRED 0.85]

## Communities (197 total, 81 thin omitted)

### Community 0 - "index.js"
Cohesion: 0.06
Nodes (80): abrirCanal(), acaoDono(), ackCelular(), agora(), aleatorio(), aparelhoDoToken(), assinar(), assinarRequisicao() (+72 more)

### Community 1 - "Descoberta"
Cohesion: 0.13
Nodes (3): agora(), Descoberta, ErroDescoberta

### Community 5 - "package.json"
Cohesion: 0.13
Nodes (18): dependencies, @cloudflare/workers-oauth-provider@1.2.4, @simplewebauthn/server@14.1.0, description, devDependencies, playwright@1.62.1, @simplewebauthn/browser@14.0.0, wrangler@4.165.0 (+10 more)

### Community 6 - "Controlador"
Cohesion: 0.12
Nodes (11): normalizar_marca(), Controlador, Etapa, executar(), Plano, EmissorSimulado, categoria_canonica(), normalizar() (+3 more)

### Community 7 - "agir"
Cohesion: 0.10
Nodes (16): achar(), achar_regra(), casas_xadrez(), compactos(), elementos(), escapar_input_text(), _Executor, relevantes() (+8 more)

### Community 9 - "TestSonarFrequencia"
Cohesion: 0.06
Nodes (8): _carregar(), _Resposta, TestDescobrirRedeSemWifi, TestDiagnosticoRede, urlopen(), TestSonarFrequencia, testar(), TestTermometroSemResposta

### Community 10 - "test_controle_ir.py"
Cohesion: 0.06
Nodes (7): main(), preparar(), TestApkAtualizado, TestManifesto, TestFerramentasDaMissao, TestGeometria, TestSinal

### Community 11 - "steps"
Cohesion: 0.11
Nodes (20): runs-on, steps, jobs, central, servico, name, on, pull_request (+12 more)

### Community 12 - "exec_cli"
Cohesion: 0.09
Nodes (6): exec_cli(), Autorizacao, classificar(), gerar_segredo(), totp(), TestExecucao

### Community 14 - "ligar"
Cohesion: 0.07
Nodes (20): CanalPC, desligar(), estado(), ligar(), reduzir(), log(), main(), manter_acordado() (+12 more)

### Community 15 - "json"
Cohesion: 0.12
Nodes (22): pagina(), salvar(), analisar_trecho(), comandar_ar(), gravar_json(), laco(), ler_json(), _linhas() (+14 more)

### Community 16 - "Catalogo"
Cohesion: 0.11
Nodes (9): Catalogo, estado_representativo(), exportar_jsonl(), importar_flipper(), importar_jsonl(), importar_smartir(), metadados_flipper(), _unzip() (+1 more)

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
Cohesion: 0.15
Nodes (9): Contexto para o Claude Code, Skill graphify (query, explain, path, update), Licenças dos dados de controle, 1. Diagnóstico (código da 1.0.22, auditoria de 19/11), 2. Etapa 0 — armação diária local (1.0.23, implementada), 4. Etapa 2 — endurecer a execução (depois da Etapa 1), 5. Decisões do dono, 6. Limites que nenhuma etapa remove (+1 more)

### Community 23 - "jogador.py"
Cohesion: 0.06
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
Nodes (29): atividade_no_topo(), botao_fechar(), _caixa(), _carregar_objetivo(), _chave(), _conflitos(), _contar(), curto() (+21 more)

### Community 29 - "sala/principal.py"
Cohesion: 0.18
Nodes (11): buscar_bluetooth(), fundir(), guardar(), ler_termometro(), _medir(), modelo3d(), resumo_ecos(), _tela() (+3 more)

### Community 31 - "descobrir_rede/principal.py"
Cohesion: 0.13
Nodes (19): classificar(), ficha_upnp(), ip_do_wifi(), ler_inventarios(), main(), sondar(), ssdp(), tcp() (+11 more)

### Community 32 - "TestJogador"
Cohesion: 0.04
Nodes (9): ConexaoFalsa, Gravador, _mod(), TestComandos, TestCompatPyAV, TestConexaoLaco, TestJogador, TestPrincipal (+1 more)

### Community 33 - "TestCapacidade"
Cohesion: 0.15
Nodes (4): _mod(), TestCapacidade, gravar(), run()

### Community 34 - "godmode-tracker.js"
Cohesion: 0.22
Nodes (4): flagPath, fs, os, path

### Community 36 - "vocabulario.py"
Cohesion: 0.23
Nodes (10): chaves_de_teste(), interpretar(), _por_regex(), _registrar(), sem_acentos(), slug(), _t(), Termo (+2 more)

### Community 37 - "._laco"
Cohesion: 0.31
Nodes (3): chave_quiz(), norm(), quiz_da_tela()

### Community 38 - "Conexao"
Cohesion: 0.14
Nodes (4): compat_av(), _flag(), video_codec(), Conexao

### Community 40 - "ouvir_bipe/principal.py"
Cohesion: 0.10
Nodes (19): analisar(), comparar(), comparar_ruido(), decodificar(), detectar_bipes(), filtrar_janela(), gravar(), gravar_json() (+11 more)

### Community 41 - "ServidorMCP"
Cohesion: 0.13
Nodes (3): resumo_instrucoes(), ServidorMCP, TestResumoInstrucoes

### Community 43 - "test_god_mode.py"
Cohesion: 0.11
Nodes (5): _Base, _ComServidor, TestGodModeAprendizado, TestGodModeAutoTune, TestGodModeModelos

### Community 44 - "Registro"
Cohesion: 0.16
Nodes (5): ErroCapacidade, _hash(), _manifesto(), Registro, capacidade_cli()

### Community 45 - "webauthn.js"
Cohesion: 0.15
Nodes (9): a(), f(), g(), n(), o(), p(), r(), s (+1 more)

### Community 48 - "painel.py"
Cohesion: 0.18
Nodes (11): _b64(), estado_valido(), _eventos_novos(), gravar(), _http(), ler(), _log_padrao(), parear() (+3 more)

### Community 49 - "Modo deus — arquitetura evolutiva e mapa de oportunidades"
Cohesion: 0.11
Nodes (18): 10. Hipóteses de produto (a investigar), 1. O que mais surpreende (com fundamento), 2. Gargalo principal e o primeiro avanço (implementado), 3. Arquitetura evolutiva, 4. Mapa de oportunidades, 5. Conexões que mais aumentam a capacidade de criar conexões, 6. Limites reais (onde está a barreira), 7. Autonomia com responsabilidade (+10 more)

### Community 50 - "base64"
Cohesion: 0.08
Nodes (6): aplicar(), interpretar(), montar_pedido(), perguntar(), rodar_ps(), b64u()

### Community 51 - "autorizar.js"
Cohesion: 0.73
Nodes (5): api(), decidir(), digital(), msg(), preparar()

### Community 52 - "app.js"
Cohesion: 0.26
Nodes (15): acao(), api(), aviso(), carregar(), comDigital(), conviteNaUrl, digital(), el() (+7 more)

### Community 53 - "Canal"
Cohesion: 0.07
Nodes (4): Canal, _mascarar(), nome_da_chamada(), WebSocket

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
Cohesion: 0.15
Nodes (17): Ajudante, _ajudante(), _apagar(), captura(), dentro(), dump_ui(), estado_rapido(), foto_rapida() (+9 more)

### Community 59 - ".anotar"
Cohesion: 0.12
Nodes (5): BluetoothDevice, ScanRecord, ScanResult, ParcelUuid, SparseArray

### Community 60 - "ErroEmissor"
Cohesion: 0.20
Nodes (3): Emissor, EmissorTermux, ErroEmissor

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

### Community 65 - "Servico"
Cohesion: 0.12
Nodes (5): hora_legivel(), ErroUso, Servico, Macros de sequência (editar_aparelho(macro=...), 0,45 s entre teclas), TestDescoberta

### Community 66 - "CelularFalso"
Cohesion: 0.17
Nodes (3): _carregar(), CelularFalso, TestModos

### Community 67 - "local.cjs"
Cohesion: 0.13
Nodes (7): { mkdtemp, rm }, { once }, path, { randomBytes }, { spawn }, { tmpdir }, { unstable_dev }

### Community 70 - "grade"
Cohesion: 0.09
Nodes (16): _abrir(), aplicar_regras(), els_fn(), calma(), els_fn(), fechar_anuncio(), tocar(), grade() (+8 more)

### Community 71 - "vigia.py"
Cohesion: 0.14
Nodes (8): _converter(), disparou(), norm(), numero(), satisfaz(), validar(), Vigias, laco()

### Community 73 - "BluetoothAdapter"
Cohesion: 0.13
Nodes (3): BluetoothAdapter, BluetoothLeScanner, ScanCallback

### Community 74 - "shutil"
Cohesion: 0.11
Nodes (13): carga_cpu_1min(), js(), ler(), ligado_ha_horas(), main(), rodar(), filtro(), ler_recortes() (+5 more)

### Community 75 - "_privado"
Cohesion: 0.17
Nodes (8): analisar_web(), arvore(), andar(), ler_bounds(), regioes(), _privado(), regioes_visuais(), regioes_web()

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
Cohesion: 0.19
Nodes (14): Anúncio dos testes (v1.0.1), Celular, Conector Controle master (MCP sem login, URL com segredo), Conector no Claude, Correção do curl CANNOT LINK EXECUTABLE (apt update && apt full-upgrade), Emissor IR do celular (30, 33, 36, 38, 40 e 56 kHz), Estado atual da instalação (17/11/2026), Frases (+6 more)

### Community 87 - "math"
Cohesion: 0.07
Nodes (29): avaliar(), _bloqueado(), caixa(), _caminhos(), cena(), certa(), com_divisoria(), com_movel() (+21 more)

### Community 88 - "observador.py"
Cohesion: 0.19
Nodes (8): relatar_uso(), apps_usando(), _capacidades_rodando(), em_uso(), quadro(), recursos_do_comando(), _tarefas(), _tela()

### Community 89 - "_iniciar"
Cohesion: 0.22
Nodes (10): avisar(), _aviso(), _iniciar(), ao_mudar_url(), encerrar(), gravar_estado(), reduzir(), mostrar_url() (+2 more)

### Community 90 - "bluetooth/principal.py"
Cohesion: 0.11
Nodes (19): buscar(), buscar_app(), buscar_shell(), classificar(), compilar(), distancia(), guardar(), _ler_marca() (+11 more)

### Community 92 - "modulo_embutido"
Cohesion: 0.42
Nodes (7): abrir(), configurar(), estudar(), ler_preferencias(), mostrar(), piloto_local(), Preferencias

### Community 95 - "Bluetooth.java"
Cohesion: 0.11
Nodes (3): Busca, ScanFilter, Handler

### Community 99 - "gree_variante.py"
Cohesion: 0.23
Nodes (10): checksum(), ErroGree, flipper(), gerar(), _indice_espaco(), ler_bytes(), main(), perfil() (+2 more)

### Community 104 - "ambiente_missao.py"
Cohesion: 0.16
Nodes (8): consultar_modelo(), contexto(), executar(), planejar(), RespostaDePlanoInvalida, modulo_embutido(), armado(), permitido()

### Community 105 - "Contribuir com o Dialogue-flow"
Cohesion: 0.40
Nodes (5): Central de Controle em desenvolvimento, Contribuir com o Dialogue-flow, Fluxo de contribuição, Primeiro teste no computador ou na nuvem, Usar uma conta e um aparelho próprios

### Community 106 - "Bluetooth"
Cohesion: 0.10
Nodes (6): Runnable, Bluetooth, Runnable, ScanSettings, Builder, Looper

### Community 107 - "tv do quarto (TV Samsung)"
Cohesion: 0.43
Nodes (7): Macro abrir Netflix (inicio_3 + ok), Macro abrir YouTube (pendente), Perfil Flipper-IRDB Samsung TV Full (catálogo nº 2331), Protocolo Samsung32, endereço 0x07, Smart Hub 0x79 (tecla inicio_3), tv do quarto (TV Samsung), Catálogo instalado: base + ampliado (9.380 perfis)

### Community 110 - ".controlar"
Cohesion: 0.19
Nodes (13): ar do escritório (ar-condicionado Carrier), Perfil SmartIR Carrier Unknown (catálogo nº 94), ar condicionado laboratório (ar-condicionado Midea), Tecla de oscilação do perfil Ferroli/York (oscilacao_alternar), ar do quarto (ar-condicionado Gree GWH09KF), Extra oscilacao_alternar do Gree (quadro 49 00 20 50 01 20 00 50), Extra x_luz: visor desligado (quadro 09 00 00 50 00 20 00 50), Ligar/desligar diretos (energia_ligar 0x99, energia_desligar 0x98) (+5 more)

### Community 111 - "sistema.py"
Cohesion: 0.21
Nodes (11): cpu_uso(), discos(), _em_cache(), ligado_ha(), memoria(), nvidia(), placas_windows(), processador() (+3 more)

### Community 113 - "Sala"
Cohesion: 0.05
Nodes (10): Base, _carregar(), Sala, TestCalibracao, TestEfeitoDoUltimo, TestModelo3D, TestTrabalhador, TestTravaEParada (+2 more)

### Community 117 - "executar"
Cohesion: 0.06
Nodes (27): acumulado(), _arq_parar(), calibrar(), _candidato(), copia(), _ctx(), deve_parar(), disparo() (+19 more)

### Community 118 - "sonar/principal.py"
Cohesion: 0.22
Nodes (9): analisar_sonar(), escolher_e_testar(), frequencia_lembrada(), gerar_tom(), lembrar(), main(), sugestao_sem_tom(), testar() (+1 more)

### Community 119 - "geometria.py"
Cohesion: 0.15
Nodes (13): ajustar(), _caixas(), casar(), _forca(), hipoteses(), objetos(), _onde(), paredes() (+5 more)

### Community 125 - "TestServidorMCP"
Cohesion: 0.17
Nodes (3): julgar_depois(), Reenvios, TestServidorMCP

### Community 127 - "eventos"
Cohesion: 0.11
Nodes (8): classe_janela(), em_anuncio(), eventos(), historico(), _Interrompido, _janela_curta(), janela_nova(), _linha_do_tempo()

### Community 128 - "TestUnidades"
Cohesion: 0.13
Nodes (4): TestUnidades, commit(), git(), start()

### Community 129 - "agir"
Cohesion: 0.10
Nodes (24): agir(), app_em_foco(), bloqueado(), bloqueados(), _bloqueio_de_toque(), _executar(), escolher(), foco() (+16 more)

### Community 131 - "Politica"
Cohesion: 0.16
Nodes (5): armar_cli(), painel_cli(), Politica, registrar_auditoria(), fim_do_dia()

### Community 133 - "TestStockfishLocal"
Cohesion: 0.15
Nodes (3): escrever(), TestStockfishLocal, linha()

### Community 134 - "varredura.py"
Cohesion: 0.08
Nodes (28): achar_pasta(), aguardar(), analisar_ruido(), avaliar(), blocos(), calcular_estados(), _cm(), _concordaram_e_erraram() (+20 more)

### Community 135 - "modelo3d.py"
Cohesion: 0.09
Nodes (19): _caixa(), cena(), dentro(), sala(), data_br(), _dot(), frase(), _girar() (+11 more)

### Community 136 - "tcl112.py"
Cohesion: 0.07
Nodes (25): botao(), ErroComando, executar(), lado(), _limitar(), normalizar(), ponto(), texto_para_passos() (+17 more)

### Community 139 - "numpy"
Cohesion: 0.08
Nodes (26): achar_deslocamento(), analisar(), _atraso_mics(), coerencia(), deconv_analitico(), ecos_banda(), _feixe(), _janela() (+18 more)

### Community 140 - "controle_ir/cli.py"
Cohesion: 0.08
Nodes (27): ampliar_catalogo(), arquivo_boot(), atualizar(), boot_ativado(), caminho_log(), _carimbo_catalogo(), catalogo_atual(), _cfg_caminho() (+19 more)

### Community 141 - "Sinal"
Cohesion: 0.07
Nodes (30): adicionar_comando(), comando(), ErroFormato, escrever_flipper(), exportar(), _hex_le(), importar_texto(), indice_comandos() (+22 more)

### Community 145 - "Conexao"
Cohesion: 0.18
Nodes (5): carregar_memoria(), ao_texto(), Conexao, _confianca(), _texto_do_evento()

### Community 149 - "hashlib"
Cohesion: 0.15
Nodes (8): fontes(), impressao(), arquivos_cc0(), main(), checksum(), empacotar(), fontes(), verificar()

### Community 150 - "PC na Central de Controle (agente do PC)"
Cohesion: 0.25
Nodes (7): Ferramentas, Instalar no PC, Limites, Manter ligado, PC na Central de Controle (agente do PC), Religar o PC e o botão "Ligar Agente PC", Testes

### Community 151 - "Variante Gree a partir da captura real (troca só os bits)"
Cohesion: 0.16
Nodes (7): Pacote do celular dist/controle-ir.zip, Extra modo_turbo: turbo + oscilação + visor apagado (quadro 49 00 10 50 01 20 00 50), Perfil SmartIR climate/1184 Gree GWH09KF (catálogo nº 105), Perfil Gree Unknown (catálogo nº 102), descartado, Problemas já resolvidos (para não repetir), Versão do servidor (celular 1.0.4, repositório 1.0.5), empacotar.sh script

### Community 152 - "carregar_config"
Cohesion: 0.29
Nodes (10): _api(), carregar_config(), console(), url_quando_pronta(), estado_servidor(), parar_servico(), _porta_ativa(), _saude() (+2 more)

### Community 158 - "PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)"
Cohesion: 0.29
Nodes (6): Instalação no Termux (uma vez, com o sistema armado), Jogador que aprende (`acao=jogador`), Limites medidos/esperados, Preparo (uma vez), PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+), Uso

### Community 160 - "piloto.py"
Cohesion: 0.12
Nodes (8): calcular(), ev(), corpo_api(), escolher_pela_conta(), fen(), minha_cor(), quem_mexeu(), tabuleiro_txt()

### Community 163 - "Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude"
Cohesion: 0.12
Nodes (16): Botão Stockfish para estudos, Capacidades plugáveis (ferramentas novas sem mexer no núcleo), Cobertura dos testes, Como funciona, Conectar ao ChatGPT ou ao Claude, Descoberta, Desenvolvimento, Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude (+8 more)

### Community 165 - "candidatos"
Cohesion: 0.18
Nodes (5): candidatos(), _contam(), _mesma_caixa(), prever(), _quanto_explica()

### Community 166 - "main"
Cohesion: 0.27
Nodes (7): acao_modelo3d(), anteriores(), _eu(), main(), medir(), resumo_bluetooth(), f()

### Community 167 - "analisar.py"
Cohesion: 0.31
Nodes (5): agenda(), analisar(), extras(), percentil95(), validar()

### Community 168 - "servico.py"
Cohesion: 0.10
Nodes (9): Aparelhos, capacidades(), _curto(), ErroAparelho, _faixa_txt(), _linhas_aparelho(), resumo_aparelho(), resumo_compacto() (+1 more)

### Community 169 - "Sonar da sala (capacidade `sala`)"
Cohesion: 0.18
Nodes (11): Como funciona, Como subir a precisão, Como usar, Junto com as outras capacidades, Limites, Pesquisa que embasou, Privacidade, Quanto acerta (+3 more)

### Community 173 - "_explicados"
Cohesion: 0.20
Nodes (5): achar_teto(), _explicados(), _imagens_1d(), _perto(), _prever_ordem3()

### Community 175 - "conexao.py"
Cohesion: 0.28
Nodes (3): _ligar_log(), _Memoria, ultimas_linhas()

### Community 177 - "3. Etapa 1 — painel externo com passkey"
Cohesion: 0.33
Nodes (6): 3. Etapa 1 — painel externo com passkey, 3a. Central de Controle (1.0.24, implementada) — `painel/`, 3b. Gateway OAuth na borda (1.0.26, implementada), 3c. Transparência: atividade, tela ao vivo e “em uso agora” (1.0.29), 3d. Canal direto celular ↔ Central (1.0.46 + PR da Central), Planejado (próximas etapas)

### Community 178 - ".test_sincronizar_com_painel_falso"
Cohesion: 0.47
Nodes (4): do_POST(), do_GET(), do_POST(), _r()

### Community 179 - "gravar"
Cohesion: 0.22
Nodes (5): compilar(), gravar(), _jsons(), orientacao(), quaternio_para_giro()

### Community 182 - "._responder_por_visao"
Cohesion: 0.22
Nodes (3): caixa_da_pergunta(), ler_chave(), p()

### Community 183 - "Aprimorar o mapeamento acústico de ambientes com o celular"
Cohesion: 0.22
Nodes (9): 1. Medir o ponto de partida e calibrar o telefone, 2. Implementar cinco disparos e cinco previsões por posição, 3. Estimar o que retorna em cada faixa de frequência, 4. Localizar superfícies em 3D usando várias posições, 5. Comparar com o catálogo e testar movimento e objetos, 6. Demonstrar o ganho sobre a ferramenta atual, Aprimorar o mapeamento acústico de ambientes com o celular, Execução e entrega (+1 more)

### Community 186 - "veredito"
Cohesion: 0.25
Nodes (3): veredito(), Continuação: varredura de 5 disparos do sonar da sala, Onde parou (10/12/2026)

### Community 188 - "calibrar"
Cohesion: 0.29
Nodes (4): calibrar(), custo_limiar(), _melhor_corte(), taxas()

### Community 193 - "coleta.sh"
Cohesion: 0.70
Nodes (4): cap(), esperar(), numero(), coleta.sh script

## Knowledge Gaps
- **1 isolated node(s):** `Versão do servidor (celular 1.0.4, repositório 1.0.5)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1231 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **81 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Regressões: cada erro vira um teste` connect `Regressões: cada erro vira um teste` to `index.js`, `TestParidadeDoBloqueio`, `TestUnidades`, `ligar`, `geometria.py`?**
  _High betweenness centrality (0.059) - this node is a cross-community bridge._
- **What connects `Versão do servidor (celular 1.0.4, repositório 1.0.5)` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `index.js` be split into smaller, more focused modules?**
  _Cohesion score 0.05860805860805861 - nodes in this community are weakly interconnected._
- **Why does `TestPainel` connect `TestPainel` to `.servir_painel`, `test_controle_ir.py`, `exec_cli`, `.test_ping_sai_no_horario_mesmo_com_trafego`, `3. Etapa 1 — painel externo com passkey`, `.test_sincronizar_com_painel_falso`, `.test_servidor_aceita_painel_e_recusa_direto_quando_so_pelo_painel`, `TestImagemNoMcp`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Should `Descoberta` be split into smaller, more focused modules?**
  _Cohesion score 0.1346153846153846 - nodes in this community are weakly interconnected._
- **Why does `mudarEstado()` connect `index.js` to `Regressões: cada erro vira um teste`?**
  _High betweenness centrality (0.028) - this node is a cross-community bridge._
- **Should `package.json` be split into smaller, more focused modules?**
  _Cohesion score 0.13450292397660818 - nodes in this community are weakly interconnected._