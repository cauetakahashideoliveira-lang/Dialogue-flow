# Graph Report - Dialogue-flow  (2026-12-12)

## Corpus Check
- 166 files · ~286,672 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 15 file(s) not represented in the graph (top: (none) 3, .ir 3, .jsonl 2)

## Summary
- 4035 nodes · 8846 edges · 228 communities (138 shown, 90 thin omitted)
- Extraction: 93% EXTRACTED · 7% INFERRED · 0% AMBIGUOUS · INFERRED: 599 edges (avg confidence: 0.87)
- Token cost: 157,587 input · 0 output

## Graph Freshness
- Built from commit: `01ee7638`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- index.js
- Descoberta
- TestPainel
- TestVocabulario
- poses.py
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
- TestSalaSimulada
- godmode-tracker.js
- Tarefas
- normalizar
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
- math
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
- _modelos_do_teclado
- vigia.py
- Piloto
- BluetoothAdapter
- estado_celular/principal.py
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
- caixa
- observador.py
- _iniciar
- bluetooth/principal.py
- .pareados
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
- Regressões: cada erro vira um teste
- _Servidor
- executar
- sonar/principal.py
- geometria.py
- AttributionSource
- construir_app_bluetooth.sh script
- julgar_depois
- Process
- re
- TestUnidades
- rish
- painel.py
- acumulado
- varredura.py
- modelo3d.py
- tcl112.py
- .test_memoria_guarda_so_o_caminho_certo_sem_desvios
- _melhor_caixa
- numpy
- controle_ir/cli.py
- Sinal
- .visao
- Execucao
- Sincronizador
- Conexao
- elementos
- TestLeitorJava
- TestMudancas
- finalizar
- PC na Central de Controle (agente do PC)
- analisar_faixas
- schema.sql
- sala_simulada.py
- TestImagemNoMcp
- PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)
- Eco
- calcular
- time
- TestRepositorio
- Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude
- ps4/controle.py
- _caixa
- statistics
- servico.py
- fundir
- criar_servidor
- .test_ping_sai_no_horario_mesmo_com_trafego
- TestCanal
- TestCasoReal20261211
- disparos.py
- conexao.py
- catalogo_base
- 3. Etapa 1 — painel externo com passkey
- .test_sincronizar_com_painel_falso
- _dono
- .test_servidor_aceita_painel_e_recusa_direto_quando_so_pelo_painel
- Grafo
- ._responder_por_visao
- TestTetoOuParede
- ler_json
- sala_cenas.py
- TestSessao
- Regressões: cada erro vira um teste
- calibrar
- TestTermometro
- TestGabarito
- TestEfeitoDoUltimo
- retornos
- coleta.sh
- exemplo
- fundir_simples
- TestValidade
- avaliar
- WebSocket
- ServidorMCP
- _caminhos
- Busca
- Varredura de 5 disparos
- Executor
- Base
- _concluir
- mudancas
- assinatura
- fim
- Amostra
- TestAmbiguidadeDoDono
- Segurança do controle-ir: administração externa, armação e auditoria
- TestResolucao
- TestCasoRealDaSessao
- TestCalibracao
- associar
- nome_da_chamada
- _teto_como_no_celular
- _carregar
- Relogio
- TestSalaCaixa
- TestGeometria
- TestSinal

## God Nodes (most connected - your core abstractions)
1. `Servico` - 55 edges
2. `f()` - 47 edges
3. `Celular` - 47 edges
4. `main()` - 39 edges
5. `combinar()` - 37 edges
6. `Tela` - 37 edges
7. `TestTelaPorArquivo` - 36 edges
8. `Descoberta` - 36 edges
9. `Sinal` - 36 edges
10. `_iniciar()` - 35 edges

## Surprising Connections (you probably didn't know these)
- `Resolução (`disparos.resolucao`)` --references--> `resolucao()`  [INFERRED]
  docs/sala.md → controle-ir/capacidades/sala/disparos.py
- `Várias posições (sessão)` --references--> `combinar()`  [INFERRED]
  docs/sala.md → controle-ir/capacidades/sala/poses.py
- `3b. Gateway OAuth na borda (1.0.26, implementada)` --references--> `TestPainel`  [INFERRED]
  docs/seguranca.md → testes/test_controle_ir.py
- `Regressões: cada erro vira um teste` --references--> `start()`  [INFERRED]
  docs/regressoes.md → testes/test_agente_pc.py
- `Regressões: cada erro vira um teste` --references--> `parametros_fusao()`  [INFERRED]
  docs/regressoes.md → controle-ir/capacidades/sala/disparos.py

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

### Community 2 - "TestPainel"
Cohesion: 0.13
Nodes (3): TestPainel, aplicar(), aplicar()

### Community 4 - "poses.py"
Cohesion: 0.07
Nodes (30): _ambiguidade(), _ang(), _categoria(), combinar(), _completar(), _contexto(), _descrever_hip(), _distinto() (+22 more)

### Community 5 - "package.json"
Cohesion: 0.13
Nodes (18): dependencies, @cloudflare/workers-oauth-provider@1.2.4, @simplewebauthn/server@14.1.0, description, devDependencies, playwright@1.62.1, @simplewebauthn/browser@14.0.0, wrangler@4.165.0 (+10 more)

### Community 6 - "Controlador"
Cohesion: 0.16
Nodes (7): Controlador, Etapa, Plano, EmissorSimulado, normalizar_valor(), valores_equivalentes(), TestControle

### Community 7 - "agir"
Cohesion: 0.10
Nodes (10): achar(), achar_regra(), compactos(), eventos(), _Executor, els_fn(), relevantes(), _Falha (+2 more)

### Community 9 - "TestSonarFrequencia"
Cohesion: 0.06
Nodes (8): _carregar(), _Resposta, TestDescobrirRedeSemWifi, TestDiagnosticoRede, urlopen(), TestSonarFrequencia, testar(), TestTermometroSemResposta

### Community 10 - "test_controle_ir.py"
Cohesion: 0.07
Nodes (4): main(), preparar(), TestApkAtualizado, TestManifesto

### Community 11 - "steps"
Cohesion: 0.11
Nodes (20): runs-on, steps, jobs, central, servico, name, on, pull_request (+12 more)

### Community 12 - "exec_cli"
Cohesion: 0.10
Nodes (4): Autorizacao, gerar_segredo(), totp(), TestExecucao

### Community 14 - "ligar"
Cohesion: 0.11
Nodes (14): arquivos_cc0(), main(), CanalPC, desligar(), estado(), ligar(), reduzir(), log() (+6 more)

### Community 15 - "json"
Cohesion: 0.14
Nodes (20): analisar_trecho(), comandar_ar(), gravar_json(), laco(), ler_json(), _linhas(), main(), _quadros_db() (+12 more)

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
Cohesion: 0.08
Nodes (4): Tela, UiAutomation.OnAccessibilityEventListener, Thread, Thread

### Community 22 - "HANDOFF.md"
Cohesion: 0.18
Nodes (5): Comparação do planejador de missões no POCO, Rodada, Contexto para o Claude Code, Skill graphify (query, explain, path, update), Licenças dos dados de controle

### Community 23 - "jogador.py"
Cohesion: 0.06
Nodes (13): centro_x(), Cerebro, Estados, fracao_cor(), Jogador, escrever(), mascara_cor(), medir() (+5 more)

### Community 24 - "objetivo.py"
Cohesion: 0.16
Nodes (14): busca(), concluido(), inteiro(), interruptor(), melhor(), no_retangulo(), norm(), proibido() (+6 more)

### Community 25 - "e2e.cjs"
Cohesion: 0.12
Nodes (11): celular(), { chromium }, { execFileSync, spawn }, filhos, fs, nodeCrypto, os, PASTA (+3 more)

### Community 27 - "steps"
Cohesion: 0.11
Nodes (17): jobs, pacote, name, on, push, workflow_dispatch, runs-on, steps (+9 more)

### Community 28 - "tela/principal.py"
Cohesion: 0.06
Nodes (28): _caixa(), _carregar_objetivo(), _chave(), classe_janela(), _conflitos(), _contar(), dentro(), diferenca() (+20 more)

### Community 29 - "sala/principal.py"
Cohesion: 0.05
Nodes (44): f(), acao_modelo3d(), anteriores(), buscar_bluetooth(), compilar(), _duas_bandas(), _eu(), fundir() (+36 more)

### Community 31 - "descobrir_rede/principal.py"
Cohesion: 0.16
Nodes (11): classificar(), ficha_upnp(), ip_do_wifi(), ler_inventarios(), main(), sondar(), ssdp(), tcp() (+3 more)

### Community 32 - "TestJogador"
Cohesion: 0.04
Nodes (9): ConexaoFalsa, Gravador, _mod(), TestComandos, TestCompatPyAV, TestConexaoLaco, TestJogador, TestPrincipal (+1 more)

### Community 33 - "TestSalaSimulada"
Cohesion: 0.06
Nodes (7): _mod(), _simular(), TestCapacidade, gravar(), run(), TestRegressoes, TestSalaSimulada

### Community 34 - "godmode-tracker.js"
Cohesion: 0.22
Nodes (4): flagPath, fs, os, path

### Community 35 - "Tarefas"
Cohesion: 0.14
Nodes (4): decodificar(), preparar(), _sem_janela(), Tarefas

### Community 36 - "normalizar"
Cohesion: 0.10
Nodes (23): Aparelhos, normalizar_marca(), adicionar_comando(), comando(), importar_texto(), indice_comandos(), ler_flipper(), ler_smartir() (+15 more)

### Community 37 - "._laco"
Cohesion: 0.31
Nodes (3): chave_quiz(), norm(), quiz_da_tela()

### Community 38 - "Conexao"
Cohesion: 0.14
Nodes (4): compat_av(), _flag(), video_codec(), Conexao

### Community 40 - "ouvir_bipe/principal.py"
Cohesion: 0.12
Nodes (15): filtro(), ler_recortes(), main(), reduzir(), validar_recorte(), analisar(), comparar(), comparar_ruido() (+7 more)

### Community 41 - "ServidorMCP"
Cohesion: 0.13
Nodes (3): resumo_instrucoes(), ServidorMCP, TestResumoInstrucoes

### Community 42 - "TestSegundoPlano"
Cohesion: 0.19
Nodes (3): TestSegundoPlano, abrir_console(), reiniciado()

### Community 43 - "test_god_mode.py"
Cohesion: 0.11
Nodes (5): _Base, _ComServidor, TestGodModeAprendizado, TestGodModeAutoTune, TestGodModeModelos

### Community 44 - "Registro"
Cohesion: 0.09
Nodes (11): escrever(), ErroCapacidade, _hash(), _manifesto(), modulo_embutido(), Registro, capacidade_cli(), quadro() (+3 more)

### Community 45 - "webauthn.js"
Cohesion: 0.15
Nodes (9): a(), f(), g(), n(), o(), p(), r(), s (+1 more)

### Community 48 - "math"
Cohesion: 0.09
Nodes (21): velocidade_som(), _apoio(), _candidatos(), _casar(), _chave(), _comparar(), _dentro(), _escolher_objetos() (+13 more)

### Community 49 - "Modo deus — arquitetura evolutiva e mapa de oportunidades"
Cohesion: 0.11
Nodes (18): 10. Hipóteses de produto (a investigar), 1. O que mais surpreende (com fundamento), 2. Gargalo principal e o primeiro avanço (implementado), 3. Arquitetura evolutiva, 4. Mapa de oportunidades, 5. Conexões que mais aumentam a capacidade de criar conexões, 6. Limites reais (onde está a barreira), 7. Autonomia com responsabilidade (+10 more)

### Community 50 - "base64"
Cohesion: 0.07
Nodes (8): aplicar(), interpretar(), montar_pedido(), perguntar(), _resultado(), varrer(), rodar_ps(), b64u()

### Community 51 - "autorizar.js"
Cohesion: 0.73
Nodes (5): api(), decidir(), digital(), msg(), preparar()

### Community 52 - "app.js"
Cohesion: 0.26
Nodes (15): acao(), api(), aviso(), carregar(), comDigital(), conviteNaUrl, digital(), el() (+7 more)

### Community 55 - "Autonomia do planejador no POCO"
Cohesion: 0.40
Nodes (5): Autonomia do planejador no POCO, Dados e reprodução, Próxima bateria, Revisões medidas, Robustez do componente

### Community 56 - "modos/principal.py"
Cohesion: 0.09
Nodes (26): Android, aplicar_toque(), aplicar_volume(), atalho(), _avisar(), _chave(), _cond(), definir() (+18 more)

### Community 57 - "TestPiloto"
Cohesion: 0.06
Nodes (12): fen(), minha_cor(), Motor, quem_mexeu(), tabuleiro_txt(), TestPiloto, do_POST(), local() (+4 more)

### Community 58 - "ver"
Cohesion: 0.18
Nodes (11): Ajudante, _apagar(), captura(), curto(), diferenca_curta(), foto_rapida(), _jpeg(), capturar() (+3 more)

### Community 59 - ".anotar"
Cohesion: 0.11
Nodes (6): BluetoothDevice, ScanCallback, ScanRecord, ScanResult, ParcelUuid, SparseArray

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

### Community 65 - "Servico"
Cohesion: 0.12
Nodes (3): ErroUso, Servico, TestDescoberta

### Community 66 - "CelularFalso"
Cohesion: 0.17
Nodes (3): _carregar(), CelularFalso, TestModos

### Community 67 - "local.cjs"
Cohesion: 0.13
Nodes (7): { mkdtemp, rm }, { once }, path, { randomBytes }, { spawn }, { tmpdir }, { unstable_dev }

### Community 70 - "_modelos_do_teclado"
Cohesion: 0.40
Nodes (3): _modelos_do_teclado(), teclado_da_grade(), _teclado_parado()

### Community 71 - "vigia.py"
Cohesion: 0.14
Nodes (8): _converter(), disparou(), norm(), numero(), satisfaz(), validar(), Vigias, laco()

### Community 74 - "estado_celular/principal.py"
Cohesion: 0.36
Nodes (6): carga_cpu_1min(), js(), ler(), ligado_ha_horas(), main(), rodar()

### Community 75 - "_privado"
Cohesion: 0.12
Nodes (11): analisar_web(), arvore(), andar(), historico(), _janela_curta(), ler_bounds(), _linha_do_tempo(), regioes() (+3 more)

### Community 78 - "scripts"
Cohesion: 0.40
Nodes (5): scripts, build, deploy, dev, test:e2e

### Community 80 - "criar_servidor"
Cohesion: 0.09
Nodes (16): criar_servidor(), _corpo(), do_DELETE(), do_GET(), do_OPTIONS(), do_POST(), _json(), local_ok() (+8 more)

### Community 86 - "Problemas já resolvidos (para não repetir)"
Cohesion: 0.13
Nodes (18): Pacote do celular dist/controle-ir.zip, Anúncio dos testes (v1.0.1), Catálogo instalado: base + ampliado (9.380 perfis), Celular, Conector Controle master (MCP sem login, URL com segredo), Conector no Claude, Correção do curl CANNOT LINK EXECUTABLE (apt update && apt full-upgrade), Emissor IR do celular (30, 33, 36, 38, 40 e 56 kHz) (+10 more)

### Community 87 - "caixa"
Cohesion: 0.16
Nodes (8): caixa(), com_divisoria(), com_movel(), em_l(), _girar(), _girar_cena(), f(), seg()

### Community 89 - "_iniciar"
Cohesion: 0.11
Nodes (17): avisar(), _aviso(), _iniciar(), ao_mudar_url(), encerrar(), gravar_estado(), reduzir(), relatar_uso() (+9 more)

### Community 90 - "bluetooth/principal.py"
Cohesion: 0.08
Nodes (26): buscar(), buscar_app(), buscar_shell(), classificar(), compilar(), distancia(), guardar(), _ler_marca() (+18 more)

### Community 92 - "modulo_embutido"
Cohesion: 0.47
Nodes (6): abrir(), configurar(), estudar(), ler_preferencias(), mostrar(), Preferencias

### Community 93 - "Ferramentas"
Cohesion: 0.14
Nodes (3): _caminho(), Ferramentas, Tela

### Community 99 - "gree_variante.py"
Cohesion: 0.23
Nodes (10): checksum(), ErroGree, flipper(), gerar(), _indice_espaco(), ler_bytes(), main(), perfil() (+2 more)

### Community 104 - "ambiente_missao.py"
Cohesion: 0.16
Nodes (6): consultar_modelo(), contexto(), executar(), planejar(), RespostaDePlanoInvalida, permitido()

### Community 105 - "Contribuir com o Dialogue-flow"
Cohesion: 0.40
Nodes (5): Central de Controle em desenvolvimento, Contribuir com o Dialogue-flow, Fluxo de contribuição, Primeiro teste no computador ou na nuvem, Usar uma conta e um aparelho próprios

### Community 106 - "Bluetooth"
Cohesion: 0.11
Nodes (6): Runnable, Bluetooth, Runnable, ScanSettings, Builder, Looper

### Community 107 - "tv do quarto (TV Samsung)"
Cohesion: 0.26
Nodes (8): Macro abrir Netflix (inicio_3 + ok), Macro abrir YouTube (pendente), Perfil Flipper-IRDB Samsung TV Full (catálogo nº 2331), Protocolo Samsung32, endereço 0x07, Smart Hub 0x79 (tecla inicio_3), tv do quarto (TV Samsung), Macros de sequência (editar_aparelho(macro=...), 0,45 s entre teclas), Versão do servidor (celular 1.0.4, repositório 1.0.5)

### Community 110 - ".controlar"
Cohesion: 0.15
Nodes (16): ar do escritório (ar-condicionado Carrier), Perfil SmartIR Carrier Unknown (catálogo nº 94), ar condicionado laboratório (ar-condicionado Midea), Tecla de oscilação do perfil Ferroli/York (oscilacao_alternar), ar do quarto (ar-condicionado Gree GWH09KF), Extra modo_turbo: turbo + oscilação + visor apagado (quadro 49 00 10 50 01 20 00 50), Extra oscilacao_alternar do Gree (quadro 49 00 20 50 01 20 00 50), Extra x_luz: visor desligado (quadro 09 00 00 50 00 20 00 50) (+8 more)

### Community 111 - "sistema.py"
Cohesion: 0.21
Nodes (11): cpu_uso(), discos(), _em_cache(), ligado_ha(), memoria(), nvidia(), placas_windows(), processador() (+3 more)

### Community 113 - "Sala"
Cohesion: 0.18
Nodes (3): Sala, TestTravaEParada, TestVarredura

### Community 115 - "Regressões: cada erro vira um teste"
Cohesion: 0.10
Nodes (18): _cm(), _de_cima(), _explorar(), _grade(), _instrucao(), _media_teto(), _novo_id(), _num() (+10 more)

### Community 117 - "executar"
Cohesion: 0.13
Nodes (16): _arq_parar(), _arq_trava(), calibrar(), _ctx(), deve_parar(), _estado(), executar(), gravar_json() (+8 more)

### Community 118 - "sonar/principal.py"
Cohesion: 0.14
Nodes (12): analisar_sonar(), escolher_e_testar(), frequencia_lembrada(), gerar_tom(), lembrar(), main(), sugestao_sem_tom(), testar() (+4 more)

### Community 119 - "geometria.py"
Cohesion: 0.06
Nodes (27): achar_teto(), ajustar(), _caixas(), candidatos(), casar(), combinar(), _contam(), direcao() (+19 more)

### Community 127 - "re"
Cohesion: 0.11
Nodes (9): botao_fechar(), escapar_input_text(), janela_nova(), _linhas_do_passo(), reflexos(), _regex_bloqueados(), _regras(), tabuleiro_curto() (+1 more)

### Community 128 - "TestUnidades"
Cohesion: 0.12
Nodes (5): escapar_sendkeys(), TestUnidades, commit(), git(), start()

### Community 129 - "rish"
Cohesion: 0.12
Nodes (25): _abrir(), agir(), _ajudante(), app_em_foco(), _bloqueio_de_toque(), calma(), dump_ui(), em_anuncio() (+17 more)

### Community 131 - "painel.py"
Cohesion: 0.09
Nodes (19): armar_cli(), exec_cli(), painel_cli(), Politica, registrar_auditoria(), _b64(), estado_valido(), _eventos_novos() (+11 more)

### Community 133 - "acumulado"
Cohesion: 0.09
Nodes (15): acumulado(), banda_principal(), calcular_estados(), _candidato(), copia(), _faixa_util(), _fundir_bandas(), individual() (+7 more)

### Community 134 - "varredura.py"
Cohesion: 0.15
Nodes (14): achar_pasta(), analisar_ruido(), blocos(), blocos_da_sessao(), _db(), estado(), pasta_pose(), _pose() (+6 more)

### Community 135 - "modelo3d.py"
Cohesion: 0.09
Nodes (21): _caixa(), cena(), dentro(), sala(), data_br(), _dot(), frase(), _girar() (+13 more)

### Community 136 - "tcl112.py"
Cohesion: 0.13
Nodes (17): Ar condicionado quarto 2 — Brastemp Clean (protocolo TCL112), Como foi identificado (22/11), Formato (TCL112, 2 quadros de 14 bytes, LSB primeiro, 38 kHz), Frases, Parâmetros do perfil, Regenerar o perfil no celular, Ressalvas, Testado no aparelho (+9 more)

### Community 138 - "_melhor_caixa"
Cohesion: 0.10
Nodes (14): _aceitavel(), _ajuste_fino(), _atribuir(), _escolhidas(), _exclusivas(), _giro_caixa(), _imagens(), _melhor_caixa() (+6 more)

### Community 139 - "numpy"
Cohesion: 0.10
Nodes (22): achar_deslocamento(), analisar(), hs_de(), _atraso_mics(), coerencia(), deconv_analitico(), deslocamento_blocos(), ecos_banda() (+14 more)

### Community 140 - "controle_ir/cli.py"
Cohesion: 0.09
Nodes (37): ampliar_catalogo(), _api(), arquivo_boot(), atualizar(), boot_ativado(), caminho_log(), _carimbo_catalogo(), carregar_config() (+29 more)

### Community 141 - "Sinal"
Cohesion: 0.05
Nodes (24): ErroFormato, escrever_flipper(), exportar(), _hex_le(), ler_sinal_texto(), sinal(), sinais_pronto(), _sinal_smartir() (+16 more)

### Community 142 - ".visao"
Cohesion: 0.22
Nodes (3): Cerebros, corpo_api(), prompt_quiz()

### Community 145 - "Conexao"
Cohesion: 0.20
Nodes (4): ao_texto(), Conexao, _confianca(), _texto_do_evento()

### Community 146 - "elementos"
Cohesion: 0.12
Nodes (18): aplicar_regras(), els_fn(), atividade_no_topo(), bloqueado(), bloqueados(), casas_xadrez(), _eh_inicio(), elementos() (+10 more)

### Community 147 - "TestLeitorJava"
Cohesion: 0.05
Nodes (7): _carregar(), TestAppAuxiliar, TestBuscarNoCelular, TestClassificacao, TestCompilar, TestLeitorJava, TestTelaDicaDoCampo

### Community 148 - "TestMudancas"
Cohesion: 0.13
Nodes (5): Audio, _blocos(), _passa_baixa(), TestFaixas, TestMudancas

### Community 149 - "finalizar"
Cohesion: 0.13
Nodes (12): efeito_ultimo(), finalizar(), _fmt(), media_das_previsoes(), modelo3d_da_sessao(), modelo3d_da_varredura(), modulo(), _pistas_da_parede() (+4 more)

### Community 150 - "PC na Central de Controle (agente do PC)"
Cohesion: 0.25
Nodes (7): Ferramentas, Instalar no PC, Limites, Manter ligado, PC na Central de Controle (agente do PC), Religar o PC e o botão "Ligar Agente PC", Testes

### Community 151 - "analisar_faixas"
Cohesion: 0.13
Nodes (9): analisar_faixas(), _dois(), _eco(), _janelas(), _leitura_pia(), _nome(), _pulso(), resolucao() (+1 more)

### Community 152 - "schema.sql"
Cohesion: 0.11
Nodes (18): aparelhos, chamadas, config, convites, credenciais, desafios, efetivo, estado (+10 more)

### Community 153 - "sala_simulada.py"
Cohesion: 0.16
Nodes (8): cena_disparos(), _girar(), gravar(), _imagens(), pessoa_respirando(), resposta(), simular(), _sinc_frac()

### Community 158 - "PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+)"
Cohesion: 0.29
Nodes (6): Instalação no Termux (uma vez, com o sistema armado), Jogador que aprende (`acao=jogador`), Limites medidos/esperados, Preparo (uma vez), PS4: controle completo e jogador que aprende (capacidade `ps4`, 1.0.109+), Uso

### Community 160 - "calcular"
Cohesion: 0.40
Nodes (3): calcular(), ev(), escolher_pela_conta()

### Community 161 - "time"
Cohesion: 0.23
Nodes (9): analisar(), dns(), download(), gateway(), main(), ping(), rodar(), wifi() (+1 more)

### Community 163 - "Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude"
Cohesion: 0.12
Nodes (16): Botão Stockfish para estudos, Capacidades plugáveis (ferramentas novas sem mexer no núcleo), Cobertura dos testes, Como funciona, Conectar ao ChatGPT ou ao Claude, Descoberta, Desenvolvimento, Dialogue-flow · Controle do Android pelo ChatGPT e pelo Claude (+8 more)

### Community 165 - "ps4/controle.py"
Cohesion: 0.17
Nodes (8): botao(), ErroComando, executar(), lado(), _limitar(), normalizar(), ponto(), texto_para_passos()

### Community 166 - "_caixa"
Cohesion: 0.17
Nodes (4): _caixa(), _parede(), TestCategorias, TestRobustez

### Community 167 - "statistics"
Cohesion: 0.29
Nodes (3): disparo(), _gravacao(), validar()

### Community 168 - "servico.py"
Cohesion: 0.09
Nodes (11): capacidades(), _curto(), ErroAparelho, _faixa_txt(), hora_legivel(), _linhas_aparelho(), resumo_aparelho(), resumo_compacto() (+3 more)

### Community 169 - "fundir"
Cohesion: 0.16
Nodes (9): _br(), estatisticas(), fundir(), _fundir_trilha(), _mediana_ou(), _qualidade(), _r(), _tardios() (+1 more)

### Community 170 - "criar_servidor"
Cohesion: 0.18
Nodes (5): criar_servidor(), do_GET(), do_POST(), _json(), Guardiao

### Community 174 - "disparos.py"
Cohesion: 0.18
Nodes (7): _db(), _env_grade(), _faixa(), _faixa_de(), ler_resposta(), resumo_faixas(), salvar_resposta()

### Community 175 - "conexao.py"
Cohesion: 0.18
Nodes (7): agenda(), analisar(), extras(), percentil95(), _ligar_log(), _Memoria, ultimas_linhas()

### Community 177 - "3. Etapa 1 — painel externo com passkey"
Cohesion: 0.33
Nodes (6): 3. Etapa 1 — painel externo com passkey, 3a. Central de Controle (1.0.24, implementada) — `painel/`, 3b. Gateway OAuth na borda (1.0.26, implementada), 3c. Transparência: atividade, tela ao vivo e “em uso agora” (1.0.29), 3d. Canal direto celular ↔ Central (1.0.46 + PR da Central), Planejado (próximas etapas)

### Community 178 - ".test_sincronizar_com_painel_falso"
Cohesion: 0.38
Nodes (5): do_GET(), do_POST(), do_GET(), do_POST(), _r()

### Community 179 - "_dono"
Cohesion: 0.21
Nodes (4): _bloco_livre(), _dono(), TestProximaPosicao, TestSaida

### Community 182 - "._responder_por_visao"
Cohesion: 0.22
Nodes (3): caixa_da_pergunta(), ler_chave(), p()

### Community 183 - "TestTetoOuParede"
Cohesion: 0.24
Nodes (4): _amb_teto(), _bloco_celular(), _ecos_reais(), TestTetoOuParede

### Community 184 - "ler_json"
Cohesion: 0.24
Nodes (8): aguardar(), ler_disparos(), ler_json(), parar(), refazer(), relatorio(), trava_ocupada(), _vivo()

### Community 185 - "sala_cenas.py"
Cohesion: 0.23
Nodes (6): avaliar(), certa(), _dentro(), _geometria(), _objetos(), _ponto_dentro()

### Community 186 - "TestSessao"
Cohesion: 0.21
Nodes (4): Continuação: varredura de 5 disparos do sonar da sala, Onde parou (12/12/2026, madrugada), SalaPose, TestSessao

### Community 188 - "calibrar"
Cohesion: 0.29
Nodes (4): calibrar(), custo_limiar(), _melhor_corte(), taxas()

### Community 190 - "TestGabarito"
Cohesion: 0.29
Nodes (3): eco(), r_de(), TestGabarito

### Community 192 - "retornos"
Cohesion: 0.20
Nodes (6): _bloqueado(), disparos(), _dobra(), _juntar(), retornos(), topo()

### Community 193 - "coleta.sh"
Cohesion: 0.70
Nodes (4): cap(), esperar(), numero(), coleta.sh script

### Community 194 - "exemplo"
Cohesion: 0.22
Nodes (6): cena(), com_pontos(), ecos(), exemplo(), lixo(), vazia()

### Community 197 - "avaliar"
Cohesion: 0.25
Nodes (5): avaliar(), _cm(), _concordaram_e_erraram(), _efeito_com_gabarito(), _erros()

### Community 200 - "_caminhos"
Cohesion: 0.22
Nodes (4): _caminhos(), _corte(), _quina_concava(), _refletir()

### Community 202 - "Varredura de 5 disparos"
Cohesion: 0.25
Nodes (7): parametros_fusao(), Aquisição, Associação e fusão dos ecos (`disparos.fundir`), Registros e coleta, Resolução (`disparos.resolucao`), Varredura de 5 disparos, Várias posições (sessão)

### Community 204 - "Base"
Cohesion: 0.25
Nodes (3): Base, TestModelo3D, TestTrabalhador

### Community 205 - "_concluir"
Cohesion: 0.29
Nodes (4): _br1(), _concluir(), _espalhado(), _lugares()

### Community 206 - "mudancas"
Cohesion: 0.29
Nodes (4): _envs(), _grupos(), mudancas(), O que mudou entre os disparos (`disparos.mudancas`)

### Community 207 - "assinatura"
Cohesion: 0.29
Nodes (5): area_cega(), assinatura(), assinar(), cega_de(), regioes()

### Community 208 - "fim"
Cohesion: 0.38
Nodes (5): fim(), ler_resposta(), numerico(), textos_da_tela(), titulo()

### Community 212 - "Segurança do controle-ir: administração externa, armação e auditoria"
Cohesion: 0.33
Nodes (6): 1. Diagnóstico (código da 1.0.22, auditoria de 19/11), 2. Etapa 0 — armação diária local (1.0.23, implementada), 4. Etapa 2 — endurecer a execução (depois da Etapa 1), 5. Decisões do dono, 6. Limites que nenhuma etapa remove, Segurança do controle-ir: administração externa, armação e auditoria

### Community 216 - "associar"
Cohesion: 0.40
Nodes (3): associar(), _atualizar(), _veto_kappa()

## Knowledge Gaps
- **1 isolated node(s):** `Versão do servidor (celular 1.0.4, repositório 1.0.5)`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 1416 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **90 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Regressões: cada erro vira um teste` connect `Regressões: cada erro vira um teste` to `index.js`, `TestUnidades`, `TestParidadeDoBloqueio`, `poses.py`, `acumulado`, `avaliar`, `Varredura de 5 disparos`, `numpy`, `TestCasoReal20261211`, `ligar`, `finalizar`, `TestCasoRealDaSessao`, `geometria.py`, `analisar_faixas`, `TestTetoOuParede`, `TestSessao`, `Regressões: cada erro vira um teste`, `sala/principal.py`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **What connects `Versão do servidor (celular 1.0.4, repositório 1.0.5)` to the rest of the system?**
  _1 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Should `index.js` be split into smaller, more focused modules?**
  _Cohesion score 0.05860805860805861 - nodes in this community are weakly interconnected._
- **Why does `combinar()` connect `poses.py` to `Varredura de 5 disparos`, `_melhor_caixa`, `json`, `math`, `Regressões: cada erro vira um teste`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Should `Descoberta` be split into smaller, more focused modules?**
  _Cohesion score 0.1346153846153846 - nodes in this community are weakly interconnected._
- **Why does `mudarEstado()` connect `index.js` to `Regressões: cada erro vira um teste`?**
  _High betweenness centrality (0.036) - this node is a cross-community bridge._
- **Should `TestPainel` be split into smaller, more focused modules?**
  _Cohesion score 0.12962962962962962 - nodes in this community are weakly interconnected._