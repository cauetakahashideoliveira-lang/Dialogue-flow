# Continuação: varredura de 5 disparos do sonar da sala

Este arquivo é o prompt para quem continuar o trabalho, seja uma pessoa ou outra sessão do Claude Code. Copie o
bloco abaixo inteiro como primeira mensagem.

---

```text
Você vai continuar o sonar da sala (capacidade `sala`) no repositório Dialogue-flow, agora NO CELULAR.
Branch: ccr-2a695da9-f02n4b (versão 1.0.131). Responda ao dono sempre em português.

ANTES DE TUDO, LEIA:
1. CLAUDE.md, na raiz (regras do projeto).
2. docs/sala-pedido-varredura.md: o pedido completo do dono.
3. docs/sala.md: como o sonar funciona (varredura, fusão, faixas, mudanças, resolução, várias posições).
4. docs/sala-avaliacao.md: a revisão cega A/B/C/D, feita só em simulação.
5. Este arquivo.

O QUE JÁ ESTÁ PRONTO (testado só em simulação; nada disso rodou no celular ainda):
- varredura.py: 5 disparos por posição num processo destacado (trava única, PARAR, volume ≤ 0,7 e restaurado),
  validação de cada disparo com id novo, previsão individual e acumulada, refazer, avaliar (gabarito só depois),
  comparação A/B/C, estimadores (mediana, média, ponderada), tabela.md e o 3D da posição. Paredes pela direção
  (frente, trás, lado 1, lado 2: regressão S12).
- disparos.py: associação dos ecos entre disparos (distância e incerteza, nunca amplitude; kappa só veta),
  mediana/MAD/atípicos com o retorno tardio inspecionável, resposta por faixa com "faixa insuficiente", o que mudou
  entre os disparos (nunca "sala vazia") e o ensaio de resolução.
- poses.py: várias posições no referencial da P1, ambiguidades de espelho guardadas e resolvidas, categorias
  (medida / inferida / sem cobertura), incerteza, sustentação (poses e ecos) e a próxima posição.
- Sessão: acao=sessao (e o fim de cada varredura) grava <sessao>/sessao.json e o 3D com todas as posições.
- eco.py: o início do sinal vem do bloco mais nítido (regressão S13).
- coleta.sh: coleta guiada no Termux, com a próxima posição sugerida.
- Revisão cega independente: ferramentas/sala_avaliar.py + docs/sala-avaliacao.md.

O QUE FALTA, EM ORDEM:
1. No celular, atualizar_sistema(ref=<o commit mais recente da branch ccr-2a695da9-f02n4b>): o dono aprova no
   celular. Confira a versão 1.0.131 com consultar.
2. cap_sala acao=testar (sem som). Confira Shizuku, gravador, numpy e termômetro.
3. Calibrar: peça ao dono a trena do centro do celular até a parede à frente do topo (parede_m). Depois
   acao=calibrar com parede_m. Leia o calibracao.json: faixas úteis/insuficientes, linearidade, AGC/AEC/NS, erro
   contra a trena.
4. Varredura na P1 (acao=varredura, pose {id:"P1"}). Avise antes quem estiver na sala.
5. Leia a sessão (acao=sessao) e PEÇA AO DONO a posição e a ação exatas da proxima_posicao.instrucao (x, y, giro no
   referencial da P1; por exemplo "arraste o celular 50 cm para a direita, mesma orientação, e marque o lugar com
   fita"). Faça a varredura na P2 com a pose que ele confirmar (x, y e giro reais).
6. Repita até não haver ambiguidade aberta, ou até o dono parar. Controle: numa das posições, disparos=10 (o mesmo
   total de duas posições numa só).
7. Só no fim, peça a trena (teto e as quatro paredes, a partir da P1) e rode acao=avaliar por posição.
8. Pia e torneira: só depois, num banheiro autorizado, com a torneira FECHADA (água correndo é outra condição).
   Teste cego: presença, posição e identidade avaliadas à parte. Use a banda inteira (2 cm no detector fino) e o
   celular de frente para a torneira, a 40–60 cm, para que cuba, bancada e torneira fiquem a distâncias diferentes.
9. Pendência antiga: apagar ~/eco_sala no celular (arquivos do protótipo de 10/12).
10. Relatório final ao dono: ganho de precisão, a tabela das 5 previsões individuais e acumuladas, A/B/C/D, o mapa
    3D com legenda, onde os 5 disparos concordaram e erraram, e o próximo teste para separar pia de torneira.
    Separe sempre: medido no aparelho / gravações anteriores / sintético.

FATOS QUE VOCÊ VAI PRECISAR:
- Sala de 10/12 (protótipo, sem trena): teto 2,064 m acima do celular; paredes A 3,65 (alta), B 2,41 (baixa),
  C 2,81 (baixa), D 3,25 (média); ≈ 6 × 6 m; RT60 0,79 s; o teste do acaso reprovou a sala inteira.
- Celular: POCO X8 Pro Max, Android 16 / HyperOS; gravador Eco.java via app_process como shell (Shizuku/rish);
  fonte 6 (VOICE_RECOGNITION) = 2 microfones de verdade; latência 0,62–0,69 s; l_mic = 0,14 m;
  c = 331,3·√(1 + T/273,15).
- A Central corta chamadas em 170 s: a varredura responde em até esperar_s (120) e o resto sai em acao=estado.
- Testes: python3 -m unittest testes.test_sala testes.test_sala_varredura testes.test_sala_disparos
  testes.test_sala_poses; a suíte inteira: python3 -m unittest discover -s testes.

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

## Onde parou (10/12/2026, noite)

| Item | Estado |
|---|---|
| Modelo 3D (cena, visor, OBJ, legenda, várias posições) | pronto, testado |
| `medir` guarda `duas_medicoes` e `rt60_s` (S11) | pronto, com regressão |
| Eco.java: instantes e efeitos de áudio | pronto (compila contra stubs; falta rodar no celular) |
| Varredura: processo, trava, PARAR, volume, validação, ids, estados, refazer, avaliar, A/B/C, direções (S12) | pronta, testada |
| Calibração | pronta, testada na sala simulada (linear e com ganho automático) |
| `disparos.py`: fusão, faixas, mudanças, resolução | pronto, testado (`test_sala_disparos.py`) |
| `poses.py`: várias posições, ambiguidade, próxima posição | pronto, testado (`test_sala_poses.py`) |
| Sessão: `acao=sessao`, `sessao.json`, 3D com todas as posições | pronta, testada (`TestSessao`) |
| Início do sinal pelo bloco mais nítido (S13) | pronto, com regressão |
| `coleta.sh` | pronto (sintaxe conferida; não rodou no celular) |
| Revisão cega A/B/C/D | ver [sala-avaliacao.md](sala-avaliacao.md) |
| Versão 1.0.131 no celular | **não instalada** |
| Medições novas no celular | nenhuma |
