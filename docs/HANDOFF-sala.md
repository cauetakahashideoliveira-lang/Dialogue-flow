# Continuação: varredura de 5 disparos do sonar da sala

Este arquivo é o prompt para quem continuar o trabalho, seja uma pessoa ou outra sessão do Claude Code. Copie o
bloco abaixo inteiro como primeira mensagem.

---

```text
Você vai continuar a melhoria do sonar da sala (capacidade `sala`) no repositório Dialogue-flow.
Branch: ccr-e9147110-7x7ogb. Responda ao dono sempre em português.

ANTES DE TUDO, LEIA:
1. CLAUDE.md, na raiz (regras do projeto).
2. docs/sala-pedido-varredura.md: o pedido completo do dono. Traz os testes numéricos obrigatórios, o de gabarito e
   o de ambiguidade.
3. docs/HANDOFF-sala.md (este arquivo).
4. docs/sala.md (como o sonar funciona).
5. O código, em controle-ir/capacidades/sala/:
   - principal.py (entrada; o `medir` é o teste original);
   - varredura.py;
   - eco.py;
   - geometria.py;
   - modelo3d.py.

O QUE JÁ ESTÁ PRONTO (testado em simulação, ainda NÃO instalado no celular):

- Modelo 3D da sala:
  - modelo3d.py + visor3d.html geram uma página HTML offline (girar, vistas, cotas, faixas de incerteza), mais OBJ
    e JSON;
  - a legenda tem "medida", "inferida pelo modelo da sala" e "sem cobertura suficiente";
  - acao=modelo3d gera o modelo, e o medir já o gera sozinho;
  - artefato publicado com a medição de 10/12: https://claude.ai/artifact/Aaeep1H4mn4QJ19DdwFxqY
- medir:
  - agora guarda `duas_medicoes` e `rt60_s` no registro (regressão S11);
  - respeita a trava do som.
- Eco.java (o gravador) devolve também:
  - t_rec_ms e t_play_ms (instante da gravação e do disparo);
  - `efeitos`: AGC, AEC e NS, cada um com disponível e ligado na sessão do gravador.
  Compila contra stubs; no celular, ecj + dx recompilam sozinhos quando o fonte muda.
- varredura.py, ligada em principal.py:
  - acao=varredura: N disparos por pose (padrão 5), sinal "rapido" (bandas us + au, ~15 s de som por disparo);
  - roda num processo destacado (`principal.py --trabalho <pedido.json>`), porque a Central corta chamadas em
    170 s. A chamada espera até esperar_s (padrão 120, máx. 140) e devolve o andamento; o resto sai em acao=estado;
  - trava única do som (sonar.trava em ~/.controle-ir/sala), que também barra o medir;
  - confere ~/.controle-ir/PARAR antes de mexer no volume e antes de cada disparo;
  - acao=parar manda SIGTERM ao processo, e o finally devolve o volume. Isso é o que o código faz; ainda não há
    teste de SIGTERM;
  - volume limitado a 0,7 do máximo e nunca sobe sozinho;
  - grava o ruído de fundo antes dos disparos, sem tocar nada;
  - cada disparo é validado: gravador, amostras perdidas, saturação, mesma configuração de áudio, atraso na faixa
    0,45–0,95 s e a menos de 20 ms da mediana, SNR do som direto ≥ 15 dB;
  - disparo inválido fica registrado com o motivo e é refeito com id novo (P1-d1, P1-d2…), até 2 a mais;
  - a pausa entre disparos sai do RT60 e do SNR;
  - previsão individual (só o disparo i) e acumulada (1…i) depois de cada captura válida, gravadas em estados.json;
  - acao=refazer recalcula 1…k a partir dos arquivos e confere com o gravado;
  - acao=avaliar recebe o gabarito da trena SÓ DEPOIS das previsões gravadas. Responde, por grandeza, se o último
    disparo "corrigiu", "reforçou o mesmo erro" ou "não acrescentou informação", e mostra onde os disparos
    concordaram e mesmo assim erraram;
  - comparação A (1º disparo) / B (média simples) / C (mediana com associação) / C ponderada, mais tabela.md e o
    modelo 3D da pose;
  - registros em ~/.controle-ir/medicoes/sala/varreduras/<sessao>/<pose>/;
  - acao=calibrar: fundo, 5 disparos iguais e 1 a meia amplitude. Mede repetibilidade do atraso, SNR por banda,
    folga até saturar e linearidade/ganho automático (−6,02 dB esperados). Confere se os microfones são diferentes,
    lê os efeitos do Android e, com parede_m, compara com a trena. Grava ~/.controle-ir/medicoes/sala/calibracao.json.
- coleta.sh (na pasta da capacidade): coleta guiada no Termux (testar → calibrar → varredura por pose → avaliar no
  fim).
- geometria.py ganhou candidatos(ecos, teto, k=3) e veredito(cands), feitos pelo especialista de geometria:
  - cada candidato traz explica, cobertura, concordancia e nao_explicados;
  - o veredito é "explica", "ambíguo" ou "nenhum modelo explica bem";
  - limiares calibrados em cenas sintéticas separadas (testes/sala_cenas.py, sementes 1000–1119):
    LIMIAR_CONCORDANCIA 0,83 e MARGEM_AMBIGUA 0,11. No conjunto de teste sintético: falsa aceitação 0,367 e falsa
    rejeição 0,233. Aceitou 10/15 salas em L, 4/15 com divisória, 8/15 com móvel e 0/15 lixo;
  - NADA disso é probabilidade. Com medições reais (trena), refaça a calibração.
- testes/sala_cenas.py: gerador de ecos sintéticos sem áudio (polígonos, divisórias, móveis, lixo, até a 3ª ordem)
  e a calibração do veredito (python3 testes/sala_cenas.py).

O QUE FALTA, EM ORDEM:

1. controle-ir/capacidades/sala/disparos.py (só numpy) + testes/test_sala_disparos.py.
   NÃO EXISTE AINDA. A varredura já chama estas funções e se vira sem elas, mas aí não há estados acumulados:
   - fundir(disparos, metodo="mediana"|"media"|"ponderada") -> {"ecos": [...], "trilhas": [...]};
     `disparos` = lista (um por disparo) de listas de ecos no formato do eco.analisar (r, r_soma, nivel, kappa,
     confiavel, alto, cima_db). Os "ecos" saem no mesmo formato, mais apoio, n, mad_m, r_media, r_mediana,
     r_ponderada, atipicos e repetivel (apoio == n);
     a função tem de ser determinística: fundir(d[:4]) hoje = o estado 4 gravado antes do 5º;
     associação pelo atraso e pela incerteza, nunca por amplitude parecida; kappa só como veto;
     um eco por disparo por trilha; dois picos próximos no mesmo disparo viram duas trilhas;
     varredura.py lê t.get("nos_ecos") em cada trilha para contar as que ficaram fora dos ecos;
   - estatisticas(valores, pesos=None): n, média, mediana, ponderada, MAD, índices atípicos com o motivo;
   - analisar_faixas(d, agenda, taxa, blocos, c, deslocamento_s=None, subfaixas=None, r_max=8.5), por subfaixa:
     no bloco au, 2–5, 5–9, 9–14 e 14–20,5 kHz; no us, 16–20,5 kHz. Para cada canal e janela de atraso dá chegada,
     energia relativa, ruído, SNR e qualidade. A seção "sistema" tem ganho do direto e ruído, e marca "faixa
     insuficiente";
   - salvar_resposta(fx, caminho_npz) / ler_resposta(caminho): resposta compacta, ~1 cm de passo, savez_compressed;
   - resumo_faixas(fx), opcional: o que vai para o JSON do disparo (sem os envelopes);
   - mudancas(respostas, tempos), entre disparos: parte estável + resíduos coerentes. Níveis: "nada detectável"
     (nunca "sala vazia"), "algo mudou", "movimento perto de X m", "o celular se mexeu" e "interferência de banda
     larga". A varredura lê "conclusao" ou "nivel";
   - resolucao(...): separação mínima por banda, teórica e por um ensaio de bancada simulado.
   Testes obrigatórios (docs/sala-pedido-varredura.md §3):
   - gabarito: c = 343 m/s, chegadas de 11,60, 11,64, 11,68, 11,72 e 23,20 ms. Mediana 11,68 ms, MAD 0,04 ms,
     ≈ 2,003 m; a média simples dá ≈ 2,396 m; o retorno de 23,20 ms é marcado como tardio e fica inspecionável;
   - um 2º pico consistente nos 5 disparos é preservado como trilha 5/5;
   - picos a 3 cm viram duas trilhas;
   - determinismo dos estados;
   - "faixa insuficiente" (aparelho sem resposta acima de ~14 kHz);
   - movimento por cenário, sem falso alarme com a sala parada. Os cenários são acréscimos ao
     testes/sala_simulada.py, sem mudar o que existe;
   - ensaio de resolução.
   Ao criar o arquivo, os 3 testes pulados em testes/test_sala_varredura.py (PRECISA_FUSAO) passam a rodar sozinhos.
2. controle-ir/capacidades/sala/poses.py (Python puro) + testes/test_sala_poses.py. NÃO EXISTE AINDA:
   - pose = {id, x, y, z, giro_graus, incerteza{xy_m, z_m, giro_graus}, fonte:"marca manual"|"IMU"}. O referencial
     é o da 1ª pose: +y para o topo do celular, z para cima, giro anti-horário visto de cima (o mesmo de
     geometria.combinar); a normal de uma parede é n(α) = (−sen α, cos α);
   - combinar(blocos) põe pose + ecos fundidos + teto num só sistema. Ajusta primeiro paredes e teto, depois os
     refletores pontuais nos resíduos. Cada superfície sai com categoria (medida/inferida/sem_cobertura),
     incerteza_m e sustentacao [{pose, eco:{r, kappa, apoio}}];
   - guarda as hipóteses ambíguas (espelho, retornos sobrepostos) e resolve quando a separação passa de
     resolucao_m=0,02;
   - proxima_posicao(...) devolve a instrução humana e as coordenadas, ou None sem ambiguidade. A grade padrão é
     ±1 m na mesma mesa, mais girar 90° no lugar;
   - teste de ambiguidade do dono: refletores em x=±1 com o sensor na origem continuam ambíguos; a +0,25 m dão 0,75
     e 1,25 m e resolvem; poucos mm não resolvem; com um refletor só, a 2ª pose confirma +1. Mais 3 poses com espelho
     → paredes a ±3 cm; as categorias; a próxima posição;
   - use testes/sala_cenas.py para gerar os ecos sintéticos (não use o simulador de áudio).
3. Integração das poses (varredura.py):
   - quando a sessão tiver ≥ 2 poses terminadas, combinar com poses.combinar e gravar sessao.json com as paredes,
     as ambiguidades e a proxima_posicao;
   - fazer o 3D com todas as poses. O visor3d.html já desenha cena["poses"] além da 1ª e aceita categoria e
     incerteza por parede; a modelo3d.cena() ainda só põe a P1;
   - controle: o mesmo total de disparos numa pose só (disparos até 15).
4. Revisão independente e cega (A/B/C/D), feita por alguém que não escreveu o algoritmo:
   - ferramentas/sala_avaliar.py + docs/sala-avaliacao.md;
   - cenas simuladas novas; salas e sessões inteiras separadas para teste; 5 disparos de uma pose = 1 bloco;
   - o avaliador só vê o gabarito depois de gravar a previsão;
   - métricas: cm por superfície e cobertura; top-1/top-3 do modelo e falsa aceitação; movimento (acertos, falsos
     alarmes, demora); objetos (precisão, revocação, inconclusivos); custo;
   - "Uma simulação aprovada valida o algoritmo naquele cenário; a capacidade do telefone requer medição física."
5. Documentação e publicação:
   - docs/sala.md: completar as seções de varredura, calibração e poses com os números reais;
   - CLAUDE.md, docs/estado-atual.md e docs/regressoes.md (uma linha por correção, com o teste que falha sem ela);
   - bash ferramentas/atualizar_conhecimento.sh;
   - suba controle-ir/controle_ir/__init__.py (hoje 1.0.130, ainda não instalado), git add, depois
     bash ferramentas/empacotar.sh (o pacote sai do índice do git: rode depois do git add e antes do commit), depois
     bash ferramentas/empacotar.sh --verificar;
   - commit e push na mesma branch;
   - no celular, atualizar_sistema(ref=<commit>), que o dono aprova no celular.
6. Medições no celular (POCO X8 Pro Max, Android 16 / HyperOS, deitado numa mesa de sala de aula):
   - cap_sala acao=testar (sem som);
   - calibrar (peça ao dono a trena até a parede à frente do topo: parede_m);
   - varredura na pose P1;
   - depois PEÇA AO DONO a posição e a ação exatas da próxima medição (por exemplo: "mova o celular 25 cm para a
     direita, do ponto de vista dele, mesma orientação, e marque o lugar com fita"). Ele quer isso, e quer tudo o
     que dá para fazer antes já implementado;
   - avaliar só no fim, com as medidas da trena;
   - pia e torneira: só depois, num banheiro autorizado, torneira FECHADA (água correndo é outra condição), teste
     cego com presença, posição e identidade avaliadas à parte.
   - Pendência antiga: apagar ~/eco_sala no celular (arquivos do protótipo de 10/12).
7. Relatório final ao dono, em português:
   - quanto a precisão melhorou;
   - a tabela das 5 previsões individuais e acumuladas;
   - A/B/C/D;
   - o mapa 3D com legenda;
   - onde os 5 disparos concordaram e ainda assim erraram;
   - o próximo teste para separar pia de torneira.
   Separe sempre: medido no aparelho / gravações anteriores / sintético.

FATOS QUE VOCÊ VAI PRECISAR:
- Sala de 10/12 (protótipo, sem trena):
  - teto 2,064 m acima do celular, pé-direito ≈ 2,8 m;
  - paredes A 3,65 (alta), B 2,41 (baixa), C 2,81 (baixa), D 3,25 (média);
  - ≈ 6 × 6 m, RT60 0,79 s;
  - p_acaso 0,4: a sala inteira não passou no teste do acaso, só o teto e uma parede lateral.
- "27 modelos": não existe catálogo.
  - O protótipo de 10/12 fazia uma grade de ~27,2 milhões de salas-caixa (passo de 2 cm).
  - A capacidade monta até ~384 caixas a partir de âncoras (6 âncoras × 4³ vagas) e pontua com geometria.casar:
    peso do previsto × nível do eco × direção.
  - teste_nulo: 24 sorteios com as distâncias trocadas.
  - Nenhum resultado foi comparado com medida real ainda.
- Celular:
  - gravador Eco.java via app_process como shell (Shizuku/rish);
  - fonte 6 (VOICE_RECOGNITION) = 2 microfones de verdade; a 9 (UNPROCESSED) duplica um;
  - estéreo; a latência de saída dá 0,62–0,69 s de atraso na gravação;
  - l_mic = 0,14 m;
  - c = 331,3·√(1 + T/273,15), com a temperatura do termômetro (bateria).
- Testes:
  - python3 -m unittest testes.test_sala testes.test_sala_varredura (41 testes, 3 pulados até o disparos.py);
  - a suíte inteira: python3 -m unittest discover -s testes.

REGRAS (do dono e do projeto):
- Sem câmera.
- Volume ≤ 0,7 e nunca aumentado para compensar eco fraco.
- Testes de movimento só com participantes cientes.
- Bluetooth e Wi-Fi de terceiros: só contar, nunca conectar nem rastrear.
- Um só processo toca e grava durante o ensaio.
- Nenhum avaliador vê o gabarito antes de gravar a previsão.
- Nunca entre em Opções do desenvolvedor, Shizuku, Termux, Contas ou Redefinir pela tela.
- Não contorne aprovação nem bloqueio do conector.
- Todo erro corrigido vira teste de regressão que falha sem a correção, com uma linha em docs/regressoes.md.
- Sem PR, a menos que o dono peça.
```

---

## Onde parou (10/12/2026)

| Item | Estado |
|---|---|
| Modelo 3D (cena, visor, OBJ, legenda, acao=modelo3d, medir gera junto) | pronto, testado |
| `medir` guarda `duas_medicoes` e `rt60_s` (S11) | pronto, com regressão |
| Eco.java: instantes e efeitos de áudio | pronto (compila contra stubs; falta rodar no celular) |
| Varredura: processo destacado, trava, PARAR, volume, validação, ids novos, estados, refazer, avaliar, A/B/C | pronta; os acumulados esperam o `disparos.py` |
| Calibração | pronta, testada na sala simulada (linear e com ganho automático) |
| `coleta.sh` | pronto (sintaxe conferida; não rodou no celular) |
| `geometria.candidatos` / `veredito` + `testes/sala_cenas.py` | prontos (especialista de geometria) |
| `disparos.py` (sinais) | **não existe** |
| `poses.py` (várias posições) | **não existe** |
| Revisão cega A/B/C/D | não começou |
| Versão 1.0.130 no celular | **não instalada** |
| Medições novas no celular | nenhuma |
