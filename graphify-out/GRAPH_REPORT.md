# Graph Report - Dialogue-flow  (2026-12-19)

## Corpus Check
- 177 files · ~253,520 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 3, .ir 3, .jsonl 2)

## Summary
- 3728 nodes · 8265 edges · 202 communities (117 shown, 85 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 594 edges (avg confidence: 0.87)
- Token cost: 157,587 input · 0 output

## Graph Freshness
- Built from commit: `a240ee67`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- index.js
- Descoberta
- .assinar_req
- TestVocabulario
- sinais.py
- package.json
- .planejar
- agir
- TestExecutorObjetivo
- TestSonarFrequencia
- test_controle_ir.py
- steps
- Execucao
- TestTelaPorArquivo
- subprocess
- json
- Catalogo
- protocolos.py
- test_objetivo.py
- video.py
- Instalador (instalar.sh)
- Tela
- HANDOFF.md
- jogador.py
- objetivo.py
- e2e.cjs
- os
- steps
- tela/principal.py
- Politica
- TestTunel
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
- time
- Modo deus — arquitetura evolutiva e mapa de oportunidades
- base64
- autorizar.js
- app.js
- numpy
- novo_servico
- Controlador
- modos/principal.py
- TestPiloto
- ver
- .anotar
- observador.py
- TestSono
- _objetivo
- Passagem de bastão do Dialogue-flow
- ps4/principal.py
- transcrever.py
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
- Tunel
- TestRegioesWeb
- scripts
- Celular
- criar_servidor
- TestVigia
- android.bluetooth.le.ScanResult
- TestProtocolos
- captura_pc.py
- TestObservador
- Problemas já resolvidos (para não repetir)
- .main
- tcl112.py
- _iniciar
- bluetooth/principal.py
- BluetoothClass
- gree_variante.py
- estudar.py
- Bluetooth.java
- Aparelhos
- TestEstadoCelularSemProc
- atualizar_conhecimento.sh
- Autorizacao
- Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude
- TestPilotoVisao
- TestLigacaoNoServicoDaTela
- audio.py
- Contribuir com o Dialogue-flow
- Bluetooth
- CLAUDE.md
- polaroid.py
- TestGodModeStmEPontuacao
- .controlar
- sistema.py
- ritmo.py
- hashlib
- TestLeitorJava
- _Servidor
- .startScan
- sonar/principal.py
- Canal
- AttributionSource
- construir_app_bluetooth.sh script
- comum.py
- Process
- EmissorTermux
- TestUnidades
- agir
- Ferramentas
- modulo_embutido
- Cerebros
- TestParidadeDoBloqueio
- argparse
- .test_memoria_guarda_so_o_caminho_certo_sem_desvios
- Motor
- skipUnless
- controle_ir/cli.py
- formatos.py
- abertura-cinematografica/SKILL.md
- fim
- Sincronizador
- Conexao
- Fluxo em etapas
- nome_da_chamada
- ._laco
- transcrever
- letreiro.py
- test_controle_ir.py
- agente_pc/cli.py
- .test_ping_sai_no_horario_mesmo_com_trafego
- Mídia: assistir e ouvir vídeo e áudio (capacidade `midia`, 1.0.143)
- PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)
- TestCanal
- Regressões: cada erro vira um teste
- .visao
- TestRepositorio
- Amostra
- catalogo_base
- .test_sincronizar_com_painel_falso
- Segurança do controle-ir: administração externa, armação e auditoria
- Guardiao
- TestRitmo
- FluxoNuvem
- tv do quarto (TV Samsung)
- gemini.py
- Grafo
- vigia.py
- TestLetreiro
- TestOuvir
- /assistir — ver, ouvir e estudar a fundo
- WebSocket
- camera.py
- /assistir — ver, ouvir e estudar a fundo (versão portátil)
- TestCor
- _Extrator
- TestCamadas
- TestGreeVariante
- TestTela
- TestTermometro
- TestLoteOpcoes
- CaoDeGuarda
- TestPolaroid
- .test_canal_repassa_chamada_e_aviso
- .test_modelo_whisper_baixa_sozinho_e_retoma_apos_queda
- TestEstudar
- TestResumoSemRepeticao
- TestAtualizacaoRecompila
- instalar_celular.sh

## God Nodes (most connected - your core abstractions)
1. `f()` - 57 edges
2. `Servico` - 55 edges
3. `Celular` - 47 edges
4. `main()` - 39 edges
5. `Tela` - 37 edges
6. `Descoberta` - 36 edges
7. `TestTelaPorArquivo` - 36 edges
8. `Sinal` - 36 edges
9. `_iniciar()` - 35 edges
10. `Catalogo` - 34 edges

## Surprising Connections (you probably didn't know these)
- `Regressões: cada erro vira um teste` --references--> `start()`  [INFERRED]
  docs/regressoes.md → testes/test_agente_pc.py
- `3b. Gateway OAuth na borda (1.0.26, implementada)` --references--> `TestPainel`  [INFERRED]
  docs/seguranca.md → testes/test_controle_ir.py
- `Regressões: cada erro vira um teste` --references--> `com_fala()`  [INFERRED]
  docs/regressoes.md → controle-ir/capacidades/midia/audio.py
- `Regressões: cada erro vira um teste` --references--> `fechar_navegadores_do_perfil()`  [INFERRED]
  docs/regressoes.md → controle-ir/capacidades/midia/captura_pc.py
- `Regressões: cada erro vira um teste` --references--> `juntar()`  [INFERRED]
  docs/regressoes.md → controle-ir/capacidades/midia/captura_pc.py

## Import Cycles
- None detected.

## Hyperedges (group relationships)
- **Regras para qualquer agente que opere os aparelhos** — docs_aparelhos_readme_regra_nome_exato_no_conector, docs_aparelhos_readme_regra_opcoes_antes_de_comandar, docs_aparelhos_readme_estado_completo, docs_aparelhos_readme_sinal_enviado_nao_e_confirmacao, docs_aparelhos_readme_regra_recurso_ausente_no_perfil, docs_aparelhos_readme_codigos_compartilhados_perfil_94 [EXTRACTED 1.00]
- **Criação de botão novo: gerar variante, testar com enviar_sinal, salvar com editar_aparelho** — docs_aparelhos_readme_criar_botao_novo, ferramentas_gree_variante, docs_aparelhos_quarto_ar_do_quarto_variante_gree_da_captura_real, controle_ir_controle_ir_servico_servico_enviar_sinal, controle_ir_controle_ir_servico_servico_editar_aparelho [INFERRED 0.85]
- **Fluxo de descoberta com número falado (buscar, pausar, retestar, confirmar)** — docs_estado_atual_anuncio_por_voz, controle_ir_controle_ir_servico_servico_buscar, controle_ir_controle_ir_servico_servico_pausar, controle_ir_controle_ir_servico_servico_retestar, controle_ir_controle_ir_servico_servico_confirmar [INFERRED 0.85]

## Communities (202 total, 85 thin omitted)

### Community 0 - "index.js"
Cohesion: 0.06
Nodes (80): abrirCanal(), acaoDono(), ackCelular(), agora(), aleatorio(), aparelhoDoToken(), assinar(), assinarRequisicao() (+72 more)

### Community 1 - "Descoberta"
Cohesion: 0.13
Nodes (3): agora(), Descoberta, ErroDescoberta

### Community 4 - "sinais.py"
Cohesion: 0.08
Nodes (10): ler_sinal_texto(), sinal(), broadlink_para_pulsos(), limitar_duracao(), normalizar_pulsos(), pronto_para_pulsos(), pulsos_para_broadlink(), Sinal (+2 more)

### Community 5 - "package.json"
Cohesion: 0.13
Nodes (18): dependencies, @cloudflare/workers-oauth-provider@1.2.4, @simplewebauthn/server@14.1.0, description, devDependencies, playwright@1.62.1, @simplewebauthn/browser@14.0.0, wrangler@4.165.0 (+10 more)

### Community 6 - ".planejar"
Cohesion: 0.22
Nodes (4): Etapa, Plano, normalizar_valor(), valores_equivalentes()

### Community 7 - "agir"
Cohesion: 0.08
Nodes (14): achar(), achar_regra(), casas_xadrez(), compactos(), escapar_input_text(), eventos(), _Executor, relevantes() (+6 more)

### Community 9 - "TestSonarFrequencia"
Cohesion: 0.06
Nodes (8): _carregar(), _Resposta, TestDescobrirRedeSemWifi, TestDiagnosticoRede, urlopen(), TestSonarFrequencia, testar(), TestTermometroSemResposta

### Community 10 - "test_controle_ir.py"
Cohesion: 0.08
Nodes (17): consultar_modelo(), contexto(), executar(), planejar(), capacidades(), p(), _curto(), ErroAparelho (+9 more)

### Community 11 - "steps"
Cohesion: 0.11
Nodes (20): runs-on, steps, jobs, central, servico, name, on, pull_request (+12 more)

### Community 14 - "subprocess"
Cohesion: 0.13
Nodes (29): carregar(), analisar(), _analisar_sem_midia(), baixar(), diagnostico(), dossie_md(), _duracao_pelo_link(), emitir() (+21 more)

### Community 15 - "json"
Cohesion: 0.09
Nodes (26): ler_legenda(), analisar_trecho(), comandar_ar(), gravar_json(), laco(), ler_json(), _linhas(), main() (+18 more)

### Community 16 - "Catalogo"
Cohesion: 0.09
Nodes (13): Catalogo, estado_representativo(), exportar_jsonl(), importar_flipper(), importar_jsonl(), importar_smartir(), metadados_flipper(), normalizar_marca() (+5 more)

### Community 17 - "protocolos.py"
Cohesion: 0.15
Nodes (16): _bits_bytes_lsb(), _bits_lsb(), codificar(), decodificar(), ErroProtocolo, EspecPDWM, _int_lsb(), _juntar_niveis() (+8 more)

### Community 18 - "test_objetivo.py"
Cohesion: 0.12
Nodes (9): CelularWeb, estado_da_captura(), decidir(), TestObjetivoVisaoEGrafo, dec(), jul(), olh(), olhar() (+1 more)

### Community 19 - "video.py"
Cohesion: 0.08
Nodes (19): _olhar(), _um(), _decodificadores(), dhash(), escolher_tempos(), extrair_quadro(), extrair_quadros_chave(), extrair_quadros_juntos() (+11 more)

### Community 20 - "Instalador (instalar.sh)"
Cohesion: 0.70
Nodes (4): etapa(), falha(), ok(), instalar.sh script

### Community 21 - "Tela"
Cohesion: 0.07
Nodes (4): Tela, UiAutomation.OnAccessibilityEventListener, Thread, Thread

### Community 22 - "HANDOFF.md"
Cohesion: 0.11
Nodes (13): Autonomia do planejador no POCO, Dados e reprodução, Próxima bateria, Revisões medidas, Robustez do componente, Licenças dos dados de controle, Ferramentas, Instalar no PC (+5 more)

### Community 23 - "jogador.py"
Cohesion: 0.06
Nodes (13): centro_x(), Cerebro, Estados, fracao_cor(), Jogador, escrever(), mascara_cor(), medir() (+5 more)

### Community 24 - "objetivo.py"
Cohesion: 0.13
Nodes (17): area_cega(), busca(), concluido(), inteiro(), interruptor(), melhor(), no_retangulo(), norm() (+9 more)

### Community 25 - "e2e.cjs"
Cohesion: 0.12
Nodes (11): celular(), { chromium }, { execFileSync, spawn }, filhos, fs, nodeCrypto, os, PASTA (+3 more)

### Community 26 - "os"
Cohesion: 0.10
Nodes (15): ler_pdf(), e_lista(), expandir(), _hms(), indice_md(), main(), paralelo_padrao(), rodar_lote() (+7 more)

### Community 27 - "steps"
Cohesion: 0.11
Nodes (17): jobs, pacote, name, on, push, workflow_dispatch, runs-on, steps (+9 more)

### Community 28 - "tela/principal.py"
Cohesion: 0.05
Nodes (31): botao_fechar(), _caixa(), _carregar_objetivo(), _chave(), classe_janela(), _conflitos(), _contar(), curto() (+23 more)

### Community 29 - "Politica"
Cohesion: 0.16
Nodes (7): armar_cli(), exec_cli(), painel_cli(), Politica, estado_valido(), ler(), fim_do_dia()

### Community 31 - "descobrir_rede/principal.py"
Cohesion: 0.17
Nodes (11): classificar(), ficha_upnp(), ip_do_wifi(), ler_inventarios(), main(), sondar(), ssdp(), tcp() (+3 more)

### Community 32 - "TestJogador"
Cohesion: 0.04
Nodes (9): ConexaoFalsa, Gravador, _mod(), TestComandos, TestCompatPyAV, TestConexaoLaco, TestJogador, TestPrincipal (+1 more)

### Community 33 - ".servir_painel"
Cohesion: 0.12
Nodes (4): TestPainel, do_POST(), aplicar(), aplicar()

### Community 34 - "godmode-tracker.js"
Cohesion: 0.22
Nodes (4): flagPath, fs, os, path

### Community 35 - "Tarefas"
Cohesion: 0.15
Nodes (3): decodificar(), _sem_janela(), Tarefas

### Community 36 - "Servico"
Cohesion: 0.14
Nodes (4): ErroUso, Servico, Macros de sequência (editar_aparelho(macro=...), 0,45 s entre teclas), TestDescoberta

### Community 37 - "piloto.py"
Cohesion: 0.12
Nodes (8): caixa_da_pergunta(), calcular(), ev(), escolher_pela_conta(), fen(), minha_cor(), quem_mexeu(), tabuleiro_txt()

### Community 38 - "Conexao"
Cohesion: 0.10
Nodes (7): compat_av(), _flag(), video_codec(), Conexao, _ligar_log(), _Memoria, ultimas_linhas()

### Community 40 - "ouvir_bipe/principal.py"
Cohesion: 0.18
Nodes (10): analisar(), comparar(), comparar_ruido(), decodificar(), detectar_bipes(), filtrar_janela(), gravar(), gravar_json() (+2 more)

### Community 41 - "ServidorMCP"
Cohesion: 0.05
Nodes (8): PlanoTest, resumo_para_instrucoes(), _extrair_imagens(), varrer(), ServidorMCP, TestCapacidades, TestImagensAninhadas, TestResumoInstrucoes

### Community 42 - "TestSegundoPlano"
Cohesion: 0.19
Nodes (3): TestSegundoPlano, abrir_console(), reiniciado()

### Community 43 - "test_god_mode.py"
Cohesion: 0.11
Nodes (5): _Base, _ComServidor, TestGodModeAprendizado, TestGodModeAutoTune, TestGodModeModelos

### Community 44 - "Registro"
Cohesion: 0.18
Nodes (6): ErroCapacidade, _hash(), _manifesto(), Registro, capacidade_cli(), TestRegistro

### Community 45 - "webauthn.js"
Cohesion: 0.15
Nodes (9): a(), f(), g(), n(), o(), p(), r(), s (+1 more)

### Community 46 - "session-start.sh"
Cohesion: 0.60
Nodes (4): grafo(), instalar_pip(), session-start.sh script, testes()

### Community 47 - "schema.sql"
Cohesion: 0.11
Nodes (18): aparelhos, chamadas, config, convites, credenciais, desafios, efetivo, estado (+10 more)

### Community 48 - "time"
Cohesion: 0.07
Nodes (23): analisar(), dns(), download(), gateway(), main(), ping(), rodar(), wifi() (+15 more)

### Community 49 - "Modo deus — arquitetura evolutiva e mapa de oportunidades"
Cohesion: 0.11
Nodes (18): 10. Hipóteses de produto (a investigar), 1. O que mais surpreende (com fundamento), 2. Gargalo principal e o primeiro avanço (implementado), 3. Arquitetura evolutiva, 4. Mapa de oportunidades, 5. Conexões que mais aumentam a capacidade de criar conexões, 6. Limites reais (onde está a barreira), 7. Autonomia com responsabilidade (+10 more)

### Community 50 - "base64"
Cohesion: 0.08
Nodes (9): filtro(), ler_recortes(), main(), reduzir(), validar_recorte(), _resultado(), varrer(), rodar_ps() (+1 more)

### Community 51 - "autorizar.js"
Cohesion: 0.73
Nodes (5): api(), decidir(), digital(), msg(), preparar()

### Community 52 - "app.js"
Cohesion: 0.21
Nodes (22): acao(), api(), armar(), ativos(), aviso(), carregar(), celular(), comDigital() (+14 more)

### Community 53 - "numpy"
Cohesion: 0.12
Nodes (21): 2. Cadeia por quadro (ordem importa), preencher_simples(), desfoque(), linear_para_srgb(), _nucleo(), smoothstep(), srgb_para_linear(), aplicar_cube() (+13 more)

### Community 55 - "Controlador"
Cohesion: 0.34
Nodes (3): Controlador, EmissorSimulado, TestControle

### Community 56 - "modos/principal.py"
Cohesion: 0.09
Nodes (26): Android, aplicar_toque(), aplicar_volume(), atalho(), _avisar(), _chave(), _cond(), definir() (+18 more)

### Community 57 - "TestPiloto"
Cohesion: 0.10
Nodes (7): TestPiloto, do_POST(), local(), elementos(), mover(), tocar(), robo()

### Community 58 - "ver"
Cohesion: 0.11
Nodes (20): _abrir(), Ajudante, _apagar(), _bloqueio_de_toque(), captura(), dump_ui(), estado_rapido(), foto_rapida() (+12 more)

### Community 59 - ".anotar"
Cohesion: 0.13
Nodes (4): ScanRecord, ScanResult, ParcelUuid, SparseArray

### Community 60 - "observador.py"
Cohesion: 0.13
Nodes (11): relatar_uso(), sensores(), EmissorTermux, ErroEmissor, apps_usando(), _capacidades_rodando(), em_uso(), quadro() (+3 more)

### Community 61 - "TestSono"
Cohesion: 0.16
Nodes (3): _carregar_cap(), TestSonar, TestSono

### Community 62 - "_objetivo"
Cohesion: 0.11
Nodes (18): escolher(), _json_da_resposta(), _julgar(), julgar(), _modelo_do_nivel(), _modulo_piloto(), _objetivo(), abrir() (+10 more)

### Community 63 - "Passagem de bastão do Dialogue-flow"
Cohesion: 0.13
Nodes (15): Arquitetura, Central de Controle no Cloudflare, Configuração por instalação, Continuar em OUTRO repositório, Desenvolver e testar, Mapa do repositório, Missões, rotas e piloto, O que aconteceu até aqui (+7 more)

### Community 64 - "ps4/principal.py"
Cohesion: 0.14
Nodes (25): cmd_comando(), fundo(), cmd_habilidade(), cmd_jogador(), codificar(), Estado, executar(), _frente() (+17 more)

### Community 65 - "transcrever.py"
Cohesion: 0.12
Nodes (19): _api_whisper(), _baixar_arquivo(), baixar_modelo(), _dlls_cuda_windows(), faster_whisper(), _faster_whisper(), groq(), _limpar() (+11 more)

### Community 66 - "CelularFalso"
Cohesion: 0.17
Nodes (3): _carregar(), CelularFalso, TestModos

### Community 67 - "local.cjs"
Cohesion: 0.13
Nodes (7): { mkdtemp, rm }, { once }, path, { randomBytes }, { spawn }, { tmpdir }, { unstable_dev }

### Community 70 - "grade"
Cohesion: 0.16
Nodes (8): aplicar_regras(), els_fn(), calma(), els_fn(), _modelos_do_teclado(), regra_vale(), teclado_da_grade(), _teclado_parado()

### Community 74 - "shutil"
Cohesion: 0.36
Nodes (6): carga_cpu_1min(), js(), ler(), ligado_ha_horas(), main(), rodar()

### Community 75 - "_privado"
Cohesion: 0.12
Nodes (11): analisar_web(), arvore(), andar(), historico(), _janela_curta(), ler_bounds(), _linha_do_tempo(), regioes() (+3 more)

### Community 76 - "Tunel"
Cohesion: 0.13
Nodes (3): classificar(), Tunel, TestArmacao

### Community 78 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, deploy, dev, test:e2e

### Community 80 - "criar_servidor"
Cohesion: 0.08
Nodes (17): julgar_depois(), criar_servidor(), _corpo(), do_DELETE(), do_GET(), do_OPTIONS(), do_POST(), _json() (+9 more)

### Community 81 - "TestVigia"
Cohesion: 0.21
Nodes (3): _carregar(), Relogio, TestVigia

### Community 84 - "captura_pc.py"
Cohesion: 0.11
Nodes (11): abrir(), do_perfil(), e_youtube(), fechar_navegadores_do_perfil(), gravar(), Janela, juntar(), navegador() (+3 more)

### Community 86 - "Problemas já resolvidos (para não repetir)"
Cohesion: 0.19
Nodes (15): Anúncio dos testes (v1.0.1), Celular, Conector Controle master (MCP sem login, URL com segredo), Conector no Claude, Correção do curl CANNOT LINK EXECUTABLE (apt update && apt full-upgrade), Emissor IR do celular (30, 33, 36, 38, 40 e 56 kHz), Estado atual da instalação (17/11/2026), Frases (+7 more)

### Community 87 - ".main"
Cohesion: 0.17
Nodes (4): ScanSettings, Builder, Handler, Looper

### Community 88 - "tcl112.py"
Cohesion: 0.06
Nodes (32): agenda(), analisar(), extras(), percentil95(), Comparação do planejador de missões no POCO, Rodada, botao(), ErroComando (+24 more)

### Community 89 - "_iniciar"
Cohesion: 0.14
Nodes (11): avisar(), _aviso(), _iniciar(), ao_mudar_url(), encerrar(), gravar_estado(), reduzir(), mostrar_url() (+3 more)

### Community 90 - "bluetooth/principal.py"
Cohesion: 0.11
Nodes (19): buscar(), buscar_app(), buscar_shell(), classificar(), compilar(), distancia(), guardar(), _ler_marca() (+11 more)

### Community 92 - "gree_variante.py"
Cohesion: 0.23
Nodes (10): checksum(), ErroGree, flipper(), gerar(), _indice_espaco(), ler_bytes(), main(), perfil() (+2 more)

### Community 93 - "estudar.py"
Cohesion: 0.12
Nodes (13): achar(), baixar_bytes(), estudar(), indice_md(), ler_documento(), main(), mesmo_escopo(), Navegador (+5 more)

### Community 99 - "Autorizacao"
Cohesion: 0.10
Nodes (4): Autorizacao, gerar_segredo(), totp(), TestExecucao

### Community 100 - "Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude"
Cohesion: 0.12
Nodes (16): Acesso com a digital e Termux:Widget, Botão Stockfish para estudos, Capacidades plugáveis (ferramentas novas sem mexer no núcleo), Cobertura dos testes, Como funciona, Conectar ao ChatGPT ou ao Claude, Descoberta, Desenvolvimento (+8 more)

### Community 104 - "audio.py"
Cohesion: 0.11
Nodes (13): caracteristicas(), com_fala(), energia_db(), eventos(), f0_yin(), _f0_yin(), _picos_silabicos(), _quadros() (+5 more)

### Community 105 - "Contribuir com o Dialogue-flow"
Cohesion: 0.40
Nodes (5): Central de Controle em desenvolvimento, Contribuir com o Dialogue-flow, Fluxo de contribuição, Primeiro teste no computador ou na nuvem, Usar uma conta e um aparelho próprios

### Community 106 - "Bluetooth"
Cohesion: 0.14
Nodes (4): Busca, Runnable, Bluetooth, Runnable

### Community 107 - "CLAUDE.md"
Cohesion: 0.27
Nodes (4): Contexto para o Claude Code, Skill graphify (query, explain, path, update), Pacote do celular dist/controle-ir.zip, empacotar.sh script

### Community 108 - "polaroid.py"
Cohesion: 0.12
Nodes (14): 1. A textura (`polaroid.textura`), 2. Principal × secundárias (`polaroid.planejar`), 3. Posição, 4. Conferir, Receita de Polaroids 3D, ev(), cascata(), main() (+6 more)

### Community 110 - ".controlar"
Cohesion: 0.15
Nodes (16): ar do escritório (ar-condicionado Carrier), Perfil SmartIR Carrier Unknown (catálogo nº 94), ar condicionado laboratório (ar-condicionado Midea), Tecla de oscilação do perfil Ferroli/York (oscilacao_alternar), ar do quarto (ar-condicionado Gree GWH09KF), Extra modo_turbo: turbo + oscilação + visor apagado (quadro 49 00 10 50 01 20 00 50), Extra oscilacao_alternar do Gree (quadro 49 00 20 50 01 20 00 50), Extra x_luz: visor desligado (quadro 09 00 00 50 00 20 00 50) (+8 more)

### Community 111 - "sistema.py"
Cohesion: 0.21
Nodes (11): cpu_uso(), discos(), _em_cache(), ligado_ha(), memoria(), nvidia(), placas_windows(), processador() (+3 more)

### Community 113 - "ritmo.py"
Cohesion: 0.13
Nodes (11): responder(), batidas_do_audio(), deslocar(), encaixar(), envelope_onset(), estimar_tempo(), ler_wav(), main() (+3 more)

### Community 114 - "hashlib"
Cohesion: 0.12
Nodes (13): _jar(), _classes(), impressao_bruta(), _quadros(), fontes(), impressao(), checksum(), empacotar() (+5 more)

### Community 115 - "TestLeitorJava"
Cohesion: 0.05
Nodes (7): _carregar(), TestAppAuxiliar, TestBuscarNoCelular, TestClassificacao, TestCompilar, TestLeitorJava, TestTelaDicaDoCampo

### Community 118 - "sonar/principal.py"
Cohesion: 0.22
Nodes (9): analisar_sonar(), escolher_e_testar(), frequencia_lembrada(), gerar_tom(), lembrar(), main(), sugestao_sem_tom(), testar() (+1 more)

### Community 125 - "comum.py"
Cohesion: 0.17
Nodes (11): gravar_imagem(), ler_imagem(), redimensionar(), comparacao(), contato(), extrair(), main(), montar() (+3 more)

### Community 128 - "TestUnidades"
Cohesion: 0.12
Nodes (5): escapar_sendkeys(), TestUnidades, commit(), git(), start()

### Community 129 - "agir"
Cohesion: 0.10
Nodes (31): agir(), _ajudante(), app_em_foco(), atividade_no_topo(), bloqueado(), bloqueados(), elementos(), em_anuncio() (+23 more)

### Community 131 - "Ferramentas"
Cohesion: 0.14
Nodes (3): _caminho(), Ferramentas, Tela

### Community 133 - "modulo_embutido"
Cohesion: 0.12
Nodes (11): escrever(), modulo_embutido(), abrir(), configurar(), estudar(), ler_preferencias(), mostrar(), piloto_local() (+3 more)

### Community 136 - "argparse"
Cohesion: 0.12
Nodes (12): Fotos, Montagem do set, Preparo no PC (GPU), por take, Receita de parallax 2.5D: pessoa à frente, fundo limpo em fatias, faixa_de_baixo(), fatias(), main(), misturar_ampliacao() (+4 more)

### Community 139 - "skipUnless"
Cohesion: 0.12
Nodes (3): TestLote, TestPontaAPonta, TestVideoVertical

### Community 140 - "controle_ir/cli.py"
Cohesion: 0.09
Nodes (35): ampliar_catalogo(), _api(), arquivo_boot(), atualizar(), boot_ativado(), caminho_log(), _carimbo_catalogo(), carregar_config() (+27 more)

### Community 141 - "formatos.py"
Cohesion: 0.12
Nodes (29): adicionar_comando(), comando(), ErroFormato, escrever_flipper(), exportar(), _hex_le(), importar_texto(), indice_comandos() (+21 more)

### Community 142 - "abertura-cinematografica/SKILL.md"
Cohesion: 0.12
Nodes (12): 1. Assar a LUT (uma vez por look, no PC), 3. Conferir, Receita de cor: película simulada (negativo → cópia), 1. Medir o conceito, não copiar a fonte, 2. Diagramar, 4. Folha obrigatória, Receita de letreiro: hierarquia de linhas encaixadas, 1. A música (+4 more)

### Community 143 - "fim"
Cohesion: 0.15
Nodes (10): assinatura(), Executor, assinar(), cega_de(), fim(), ler_resposta(), regioes(), sistema() (+2 more)

### Community 146 - "Fluxo em etapas"
Cohesion: 0.13
Nodes (14): visita(), 10. Montagem (ffmpeg), 11. Folhas de conferência (obrigatório), 12. Rodadas com o dono, 1. Estudo da referência, 2. Curadoria de takes, 3–8. Ver as receitas, 9. Entrada 3D (Blender, no PC) (+6 more)

### Community 148 - "._laco"
Cohesion: 0.31
Nodes (3): chave_quiz(), norm(), quiz_da_tela()

### Community 149 - "transcrever"
Cohesion: 0.13
Nodes (6): motores_disponiveis(), _norm(), sem_eco_da_dica(), transcrever(), TestLegendas, TestVagaGPU

### Community 150 - "letreiro.py"
Cohesion: 0.21
Nodes (8): 3. No filme, dilatar(), colide(), diagramar(), encaixar(), largura_no_quadro(), main(), mascara_texto()

### Community 151 - "test_controle_ir.py"
Cohesion: 0.06
Nodes (8): main(), preparar(), TestCamera, TestApkAtualizado, TestManifesto, TestFerramentasDaMissao, TestQuadros, TestSkillPortatil

### Community 152 - "agente_pc/cli.py"
Cohesion: 0.12
Nodes (13): CanalPC, desligar(), estado(), ligar(), reduzir(), log(), main(), manter_acordado() (+5 more)

### Community 154 - "Mídia: assistir e ouvir vídeo e áudio (capacidade `midia`, 1.0.143)"
Cohesion: 0.14
Nodes (13): Estudar página ou site (`estudar.py`), Instalação no celular (uma vez, com o ok do dono), Medições (contêiner x86, 4 CPUs, 16/12), Melhorias possíveis (pesquisa de 16/12), Mídia: assistir e ouvir vídeo e áudio (capacidade `midia`, 1.0.143), O que sai no dossiê (`~/.controle-ir/midia/<id>/`), Onde roda (detalhe por aparelho), Onde roda (sem depender do celular) (+5 more)

### Community 158 - "PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)"
Cohesion: 0.29
Nodes (6): Instalação no Termux (uma vez, com o sistema armado), Jogador que aprende (`acao=jogador`), Limites medidos/esperados, Preparo (uma vez), PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+), Uso

### Community 161 - ".visao"
Cohesion: 0.18
Nodes (5): ao_texto(), _confianca(), corpo_api(), ler_chave(), prompt_quiz()

### Community 165 - ".test_sincronizar_com_painel_falso"
Cohesion: 0.47
Nodes (4): do_GET(), do_GET(), do_POST(), _r()

### Community 166 - "Segurança do controle-ir: administração externa, armação e auditoria"
Cohesion: 0.17
Nodes (12): 1. Diagnóstico (código da 1.0.22, auditoria de 19/11), 2. Etapa 0 — armação diária local (1.0.23, implementada), 3. Etapa 1 — painel externo com passkey, 3a. Central de Controle (1.0.24, implementada) — `painel/`, 3b. Gateway OAuth na borda (1.0.26, implementada), 3c. Transparência: atividade, tela ao vivo e “em uso agora” (1.0.29), 3d. Canal direto celular ↔ Central (1.0.46 + PR da Central), 4. Etapa 2 — endurecer a execução (depois da Etapa 1) (+4 more)

### Community 167 - "Guardiao"
Cohesion: 0.12
Nodes (7): criar_servidor(), do_GET(), do_POST(), _json(), Guardiao, ServidorMCP, CentralFalsa

### Community 174 - "tv do quarto (TV Samsung)"
Cohesion: 0.26
Nodes (8): Macro abrir Netflix (inicio_3 + ok), Macro abrir YouTube (pendente), Perfil Flipper-IRDB Samsung TV Full (catálogo nº 2331), Protocolo Samsung32, endereço 0x07, Smart Hub 0x79 (tecla inicio_3), tv do quarto (TV Samsung), Catálogo instalado: base + ampliado (9.380 perfis), Versão do servidor (celular 1.0.4, repositório 1.0.5)

### Community 175 - "gemini.py"
Cohesion: 0.31
Nodes (7): aceita_url(), analisar(), analisar_url(), disponivel(), _gerar(), _pedir(), chave()

### Community 177 - "vigia.py"
Cohesion: 0.25
Nodes (6): _converter(), disparou(), norm(), numero(), satisfaz(), validar()

### Community 180 - "/assistir — ver, ouvir e estudar a fundo"
Cohesion: 0.22
Nodes (8): 1. Escolha a máquina (nesta ordem), 2. Aqui (nuvem do Claude Code), 3. No PC (Windows, conector Controle Geral), 3b. Muitos vídeos / pesquisa longa (RÁPIDO: paralelo nas duas pontas), 4. No celular (conector, sistema ARMADO), 5. Como assistir de verdade (obrigatório), /assistir — ver, ouvir e estudar a fundo, Regras

### Community 182 - "camera.py"
Cohesion: 0.39
Nodes (5): camera_em(), catmull(), ease(), main(), verificar()

### Community 183 - "/assistir — ver, ouvir e estudar a fundo (versão portátil)"
Cohesion: 0.25
Nodes (7): 1. Escolha a máquina (nesta ordem), 2. Aqui (nuvem: Claude Code ou claude.ai), 3. No PC (Windows, conector Controle Geral), 3b. Muitos vídeos / pesquisa longa (paralelo nas duas pontas), 4. Como assistir de verdade (obrigatório), /assistir — ver, ouvir e estudar a fundo (versão portátil), Regras

## Knowledge Gaps
- **1 isolated node(s):** `Versão do servidor (celular 1.0.4, repositório 1.0.5)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1301 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **85 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Regressões: cada erro vira um teste` connect `Regressões: cada erro vira um teste` to `CaoDeGuarda`, `transcrever.py`, `index.js`, `TestUnidades`, `.test_modelo_whisper_baixa_sozinho_e_retoma_apos_queda`, `TestParidadeDoBloqueio`, `audio.py`, `skipUnless`, `video.py`, `captura_pc.py`, `transcrever`, `TestOuvir`, `agente_pc/cli.py`, `TestLoteOpcoes`?**
  _High betweenness centrality (0.098) - this node is a cross-community bridge._
- **What connects `Versão do servidor (celular 1.0.4, repositório 1.0.5)` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `index.js` be split into smaller, more focused modules?**
  _Cohesion score 0.058363858363858365 - nodes in this community are weakly interconnected._
- **Why does `mudarEstado()` connect `index.js` to `Regressões: cada erro vira um teste`?**
  _High betweenness centrality (0.049) - this node is a cross-community bridge._
- **Should `Descoberta` be split into smaller, more focused modules?**
  _Cohesion score 0.1346153846153846 - nodes in this community are weakly interconnected._
- **Why does `repassarCelular()` connect `index.js` to `Regressões: cada erro vira um teste`?**
  _High betweenness centrality (0.044) - this node is a cross-community bridge._
- **Should `sinais.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07557354925775979 - nodes in this community are weakly interconnected._