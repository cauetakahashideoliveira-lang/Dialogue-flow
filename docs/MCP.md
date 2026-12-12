# Ferramentas do Controle Geral

Este índice mostra as ferramentas distribuídas no projeto. A sessão pode ter atalhos diferentes. Consulte `tools/list` e, com o celular armado, `capacidades(acao="mapa")` para saber o que está ativo.

[Guia de uso](../AGENTS.md) · [Grafo](../graphify-out/GRAPH_REPORT.md) · [Celular](../controle-ir/controle_ir/mcp.py) · [PC](../pc/agente_pc/ferramentas.py) · [Central](../painel/src/index.js) · [Regras de acesso](seguranca.md)

## Como ler as tabelas

- **Sempre** indica que a trava permite a chamada em um aparelho autenticado e acessível.
- **IR** inclui o acesso desarmado quando o dono permite infravermelho. A emergência prevalece. Para ouvir o bipe durante o envio, o celular precisa estar armado.
- **Armado** indica o aparelho que precisa da autorização do dono. As demais regras locais continuam valendo.
- A coluna de campos mostra os obrigatórios no esquema. Alguns comandos exigem opções adicionais conforme a ação. Abra o manifesto ou consulte `capacidades(nome="modos")` para ver o esquema completo.

## Índice de 50 ferramentas

### Estado e segurança (4)

| Ferramenta | Finalidade | Acesso | Campos | Referência |
|---|---|---|---|---|
| [`consultar`](../controle-ir/controle_ir/servico.py) | Consultar o controle do POCO | Sempre | — | [Teste](../testes/test_controle_ir.py) |
| [`politica`](../controle-ir/controle_ir/servico.py) | Política de execução do celular | Sempre | — | [Teste](../testes/test_controle_ir.py) |
| [`autorizar`](../controle-ir/controle_ir/servico.py) | Aprovar a pedido do usuário | Celular armado | — | [Teste](../testes/test_controle_ir.py) |
| [`travar`](../controle-ir/controle_ir/servico.py) | Travar a execução agora | Sempre | — | [Teste](../testes/test_controle_ir.py) |

### Controle infravermelho (4)

| Ferramenta | Finalidade | Acesso | Campos | Referência |
|---|---|---|---|---|
| [`opcoes`](../controle-ir/controle_ir/servico.py) | Capacidades de um aparelho | IR | — | [Teste](../testes/test_controle_ir.py) |
| [`controlar`](../controle-ir/controle_ir/servico.py) | Comandar um aparelho | IR | `aparelho` | [Teste](../testes/test_controle_ir.py) |
| [`registrar_estado`](../controle-ir/controle_ir/servico.py) | Registrar o que aconteceu no aparelho | IR | `aparelho` | [Teste](../testes/test_controle_ir.py) |
| [`enviar_sinal`](../controle-ir/controle_ir/servico.py) | Enviar um sinal bruto | IR | — | [Teste](../testes/test_controle_ir.py) |

### Descoberta e cadastro (12)

| Ferramenta | Finalidade | Acesso | Campos | Referência |
|---|---|---|---|---|
| [`procurar_perfis`](../controle-ir/controle_ir/servico.py) | Procurar perfis no catálogo | IR | — | [Teste](../testes/test_controle_ir.py) |
| [`buscar`](../controle-ir/controle_ir/servico.py) | Descobrir o controle por testes | IR | — | [Teste](../testes/test_controle_ir.py) |
| [`progresso`](../controle-ir/controle_ir/servico.py) | Progresso da busca | IR | — | [Teste](../testes/test_controle_ir.py) |
| [`pausar`](../controle-ir/controle_ir/servico.py) | Pausar a busca agora | IR | — | [Teste](../testes/test_controle_ir.py) |
| [`retomar`](../controle-ir/controle_ir/servico.py) | Retomar a busca | IR | — | [Teste](../testes/test_controle_ir.py) |
| [`retestar`](../controle-ir/controle_ir/servico.py) | Repetir tentativas | IR | `numeros` | [Teste](../testes/test_controle_ir.py) |
| [`confirmar`](../controle-ir/controle_ir/servico.py) | Confirmar o resultado de uma tentativa | IR | `numero` | [Teste](../testes/test_controle_ir.py) |
| [`distinguir`](../controle-ir/controle_ir/servico.py) | Enviar uma variante de distinção | IR | `teste`, `variante` | [Teste](../testes/test_controle_ir.py) |
| [`salvar_aparelho`](../controle-ir/controle_ir/servico.py) | Salvar aparelho | IR | `nome` | [Teste](../testes/test_controle_ir.py) |
| [`editar_aparelho`](../controle-ir/controle_ir/servico.py) | Editar aparelho | IR | `aparelho` | [Teste](../testes/test_controle_ir.py) |
| [`importar`](../controle-ir/controle_ir/servico.py) | Importar perfil ou sinal | IR | `conteudo` | [Teste](../testes/test_controle_ir.py) |
| [`exportar`](../controle-ir/controle_ir/servico.py) | Exportar perfil | IR | — | [Teste](../testes/test_controle_ir.py) |

### Serviço e extensões (6)

| Ferramenta | Finalidade | Acesso | Campos | Referência |
|---|---|---|---|---|
| [`executar_comando`](../controle-ir/controle_ir/servico.py) | Executar um comando no celular | Celular armado | `comando` | [Teste](../testes/test_controle_ir.py) |
| [`tarefa`](../controle-ir/controle_ir/servico.py) | Acompanhar ou parar uma tarefa | Celular armado | — | [Teste](../testes/test_controle_ir.py) |
| [`atualizar_sistema`](../controle-ir/controle_ir/servico.py) | Atualizar o controle-ir no celular | Celular armado | `ref` | [Teste](../testes/test_controle_ir.py) |
| [`capacidades`](../controle-ir/controle_ir/servico.py) | Capacidades extras do celular | Celular armado | — | [Teste](../testes/test_controle_ir.py) |
| [`executar_capacidade`](../controle-ir/controle_ir/servico.py) | Executar uma capacidade | Celular armado | `nome` | [Teste](../testes/test_controle_ir.py) |
| [`propor_capacidade`](../controle-ir/controle_ir/servico.py) | Propor uma capacidade nova | Celular armado | `nome`, `manifesto`, `arquivos` | [Teste](../testes/test_controle_ir.py) |

### Capacidades do Android (13)

| Ferramenta | Finalidade | Acesso | Campos | Referência |
|---|---|---|---|---|
| [`cap_bluetooth`](../controle-ir/capacidades/bluetooth/principal.py) | Aparelhos Bluetooth ao redor | Celular armado | — | [Manifesto](../controle-ir/capacidades/bluetooth/capacidade.json) · [Teste](../testes/test_bluetooth.py) |
| [`cap_descobrir_rede`](../controle-ir/capacidades/descobrir_rede/principal.py) | Inventário da rede local | Celular armado | — | [Manifesto](../controle-ir/capacidades/descobrir_rede/capacidade.json) · [Teste](../testes/test_capacidades_aparelho.py) |
| [`cap_diagnostico_rede`](../controle-ir/capacidades/diagnostico_rede/principal.py) | Diagnóstico da conexão de internet | Celular armado | — | [Manifesto](../controle-ir/capacidades/diagnostico_rede/capacidade.json) · [Teste](../testes/test_capacidades_aparelho.py) |
| [`cap_estado_celular`](../controle-ir/capacidades/estado_celular/principal.py) | Estado do celular | Celular armado | — | [Manifesto](../controle-ir/capacidades/estado_celular/capacidade.json) · [Teste](../testes/test_consistencia.py) |
| [`cap_foto`](../controle-ir/capacidades/foto/principal.py) | Foto pela câmera do celular | Celular armado | — | [Manifesto](../controle-ir/capacidades/foto/capacidade.json) · [Teste](../testes/test_controle_ir.py) |
| [`cap_modos`](../controle-ir/capacidades/modos/principal.py) | Modos do celular (reunião e outros) | Celular armado | — | [Manifesto](../controle-ir/capacidades/modos/capacidade.json) · [Teste](../testes/test_modos.py) |
| [`cap_ouvir_bipe`](../controle-ir/capacidades/ouvir_bipe/principal.py) | Ouvir o bipe do aparelho (confirmação pelo microfone) | Celular armado | `acao` | [Manifesto](../controle-ir/capacidades/ouvir_bipe/capacidade.json) · [Teste](../testes/test_controle_ir.py) |
| [`cap_ps4`](../controle-ir/capacidades/ps4/principal.py) | PS4 pelo Remote Play: controle completo, habilidades e jogador que aprende | Celular armado | `acao` | [Manifesto](../controle-ir/capacidades/ps4/capacidade.json) · [Teste](../testes/test_ps4.py) |
| [`cap_sala`](../controle-ir/capacidades/sala/principal.py) | Sonar da sala: tamanho do cômodo, teto, paredes, modelo 3D e quem se mexe (sem câmera) | Celular armado | — | [Manifesto](../controle-ir/capacidades/sala/capacidade.json) · [Teste](../testes/test_sala.py) |
| [`cap_sonar`](../controle-ir/capacidades/sonar/principal.py) | Sonar de presença por ultrassom (experimental) | Celular armado | `acao` | [Manifesto](../controle-ir/capacidades/sonar/capacidade.json) · [Teste](../testes/test_capacidades_aparelho.py) |
| [`cap_sono`](../controle-ir/capacidades/sono/principal.py) | Laboratório do sono | Celular armado | `acao` | [Manifesto](../controle-ir/capacidades/sono/capacidade.json) · [Teste](../testes/test_controle_ir.py) |
| [`cap_tela`](../controle-ir/capacidades/tela/principal.py) | Agente de tela (ver e tocar no celular) | Celular armado | `acao` | [Manifesto](../controle-ir/capacidades/tela/capacidade.json) · [Teste](../testes/test_objetivo.py) |
| [`cap_termometro`](../controle-ir/capacidades/termometro/principal.py) | Termômetro do cômodo pela bateria do celular | Celular armado | `acao` | [Manifesto](../controle-ir/capacidades/termometro/capacidade.json) · [Teste](../testes/test_controle_ir.py) |

### Computador (11)

| Ferramenta | Finalidade | Acesso | Campos | Referência |
|---|---|---|---|---|
| [`pc_consultar`](../pc/agente_pc/ferramentas.py) | Consultar o PC | Sempre | — | [Teste](../testes/test_agente_pc.py) |
| [`pc_executar`](../pc/agente_pc/ferramentas.py) | Executar um comando no PC | PC armado | `comando` | [Teste](../testes/test_agente_pc.py) |
| [`pc_tarefa`](../pc/agente_pc/ferramentas.py) | Acompanhar ou parar uma tarefa do PC | PC armado | — | [Teste](../testes/test_agente_pc.py) |
| [`pc_ler_arquivo`](../pc/agente_pc/ferramentas.py) | Ler um arquivo do PC | PC armado | `caminho` | [Teste](../testes/test_agente_pc.py) |
| [`pc_escrever_arquivo`](../pc/agente_pc/ferramentas.py) | Escrever um arquivo no PC | PC armado | `caminho` | [Teste](../testes/test_agente_pc.py) |
| [`pc_editar_arquivo`](../pc/agente_pc/ferramentas.py) | Editar um trecho de arquivo no PC | PC armado | `caminho`, `antigo`, `novo` | [Teste](../testes/test_agente_pc.py) |
| [`pc_listar`](../pc/agente_pc/ferramentas.py) | Listar arquivos do PC | PC armado | — | [Teste](../testes/test_agente_pc.py) |
| [`pc_tela`](../pc/agente_pc/ferramentas.py) | Ver a tela do PC | PC armado | — | [Teste](../testes/test_agente_pc.py) |
| [`pc_entrada`](../pc/agente_pc/ferramentas.py) | Mouse e teclado do PC | PC armado | `acao` | [Teste](../testes/test_agente_pc.py) |
| [`pc_atualizar`](../pc/agente_pc/ferramentas.py) | Atualizar o agente do PC | PC armado | — | [Teste](../testes/test_agente_pc.py) |
| [`pc_travar`](../pc/agente_pc/ferramentas.py) | Travar o PC agora | Sempre | — | [Teste](../testes/test_agente_pc.py) |

Gerado por [mapa_mcp.py](../ferramentas/mapa_mcp.py). Para atualizar, siga o [guia de contribuição](../CONTRIBUTING.md).
