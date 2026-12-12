# Sonar da sala (capacidade `sala`)

Mede o cômodo só com o som do próprio celular, sem câmera. Com o celular deitado na mesa, ela dá:

- a altura do teto e o pé-direito;
- as paredes, cada uma com distância, direção e confiança;
- largura × comprimento, área e volume, com faixa;
- objetos que se destacam;
- o que se mexe (respiração, gestos).

A primeira versão nasceu da medição de 10/12 numa sala de aula. Esta página explica como a capacidade funciona,
quanto acerta e como tirar dela a maior precisão. O código fica em `controle-ir/capacidades/sala/`.

## Como usar

| Chamada | O que faz |
|---|---|
| `cap_sala {acao:"testar"}` | Confere tudo **sem som**: numpy, Shizuku, gravador Java, volume, sensores, termômetro e Bluetooth. |
| `cap_sala {}` ou `{acao:"medir"}` | Mede. Toca cerca de 25 s de varreduras no modo `completo`, ou 13 s no `discreto` (`modo:"discreto"`), que só usa 16–20,5 kHz e quase ninguém ouve. |
| girar o celular ~90° **no mesmo lugar** e medir de novo em até 20 min | As duas medições se juntam sozinhas (`duas_medicoes`): paredes com direção completa, sem a dúvida esquerda/direita. |
| `{acao:"combinar", giro:90}` | Junta as duas últimas medições à mão. `giro` em graus, anti-horário visto de cima; sem ele, a capacidade usa o sensor. |
| `{acao:"ultima"}` | A última medição guardada (só números). |
| `{acao:"analisar", arquivo:"…wav"}` | Reanalisa um WAV gravado com o mesmo sinal (`guardar_audio:true` mantém o da medição). |
| `{acao:"modelo3d"}` | Modelo 3D da última medição (ou `medicao:"arquivo"`): página HTML que gira com o dedo e funciona sem internet, mais OBJ e JSON. O `medir` já gera o modelo sozinho. |
| `{acao:"varredura", pose:{id:"P1"}}` | 5 disparos na mesma posição (`disparos` até 15). Dá a previsão de cada disparo sozinho e a acumulada depois de cada captura. Roda num processo próprio; a resposta chega em até `esperar_s` (120 s), e o resto sai em `{acao:"estado"}`. Veja "Varredura" abaixo. |
| `{acao:"varredura", pose:{id:"P2", x:0.5, y:0, giro_graus:0}}` | A mesma varredura noutra posição da mesma sessão. x e y em metros e giro em graus, sempre no referencial da P1: +y para onde o topo apontava na P1, +x à direita, giro anti-horário visto de cima. |
| `{acao:"sessao"}` | Junta todas as posições da sessão (a mais recente, ou `sessao:"…"`): paredes com categoria, incerteza e sustentação, ambiguidades abertas, a **próxima posição** a pedir e o 3D com todas as posições. |
| `{acao:"calibrar", parede_m:3.2}` | Grava o fundo, faz 5 disparos iguais e 1 a meia amplitude. Mede atraso, faixas, folga e ganho automático. Com `parede_m`, compara com a trena. |
| `{acao:"parar"}`, `{acao:"refazer"}`, `{acao:"avaliar", gabarito:{…}}` | Parar interrompe a varredura (o volume volta). Refazer recalcula os estados a partir dos arquivos e confere; com `gravar:true`, regrava estados, tabela, 3D e sessão com a análise atual, sem som novo (os de antes ficam em `estados-antes-*.json`). Avaliar compara com a trena, sempre depois da previsão gravada. |

Outros argumentos:

- `volume`: fração do volume máximo, padrão 0,6; o volume anterior volta no fim, mesmo com erro;
- `temperatura`: °C do ar;
- `bluetooth:true`: faz uma busca antes;
- `altura_mesa`: padrão 0,75 m;
- `nulo`: sorteios do teste do acaso.

Para a melhor medição:

- celular deitado, tela para cima, longe da borda da mesa;
- ninguém mexendo na mesa durante a medição;
- sala o mais quieta possível.

**Roteiro curto de coleta** (no Termux, `bash ~/controle-ir/capacidades/sala/coleta.sh`, ou pelo conector):

1. `testar`, sem som.
2. `calibrar`, com a trena do centro do celular até a parede à frente do topo (`parede_m`).
3. `varredura` na P1. Avise quem estiver na sala.
4. `sessao`: ela diz o que ficou ambíguo e onde pôr o celular. Marque o lugar com fita, ponha o celular lá e faça a
   `varredura` com a pose real (x, y, giro).
5. Repita até não sobrar ambiguidade.
6. Só no fim, `avaliar` com a trena: a previsão já está gravada.

O modo original continua igual: `{acao:"medir"}`, uma medição só.

## Como funciona

1. **Sinal** (`eco.py`). O celular toca três blocos:
   - varreduras exponenciais em 16–20,5 kHz (janela Blackman-Harris);
   - varreduras em 1,5–21,5 kHz (filtro casado), alternando o alto-falante de cima (o fone, virado para o teto) e
     o de baixo;
   - um trem de 160 chirps de 8 ms nos dois alto-falantes, para medir o que muda de um chirp para o outro.
2. **Gravador** (`java/controleir/Eco.java`). Toca e grava os dois microfones **sem compressão**, no mesmo processo,
   como usuário shell (Shizuku). A fonte `VOICE_RECOGNITION` é a que entrega dois microfones de verdade no POCO; a
   `UNPROCESSED` duplica um só. O jar é compilado no celular (ecj + dx) na 1ª vez.
3. **Resposta ao impulso.** A gravação passa por deconvolução analítica em cada banda e cada microfone. O início do
   sinal na gravação vem do pente das varreduras: o gravador espera 0,5 s, e a saída do POCO soma 0,12–0,19 s.
4. **Ecos.** Saem com três medidas:
   - **distância r**: primeiro pela soma dos microfones; depois **refinada pela soma atrasada dos quatro pares**
     alto-falante→microfone. O caminho de cada par é `2r − kappa·(u_alto + u_mic)`, e somar os quatro cancela o
     viés de até ±8 cm que a soma simples tem nos ecos da frente e de trás;
   - **direção kappa**: pelo atraso entre os dois microfones (14 cm ≈ 19,6 amostras), em cada alto-falante;
     `confiavel` quando os dois alto-falantes concordam;
   - **`cima_db`**: quanto o fone (virado para o teto) ouve mais forte que o alto-falante de baixo.
5. **Teto** (`geometria.py`). É o eco quase sem kappa que tem o **eco duplo** teto-mesa-teto em 2r e que o fone
   ouve mais forte. Um eco forte sem o duplo esperado perde pontos: é parede.
6. **Paredes.** Cada parede vem do eco direto e/ou da **quina teto-parede** (R² = d² + h²). A quina passa acima das
   cabeças e dos móveis, então numa sala cheia costuma valer mais que o eco direto.

   A sala-caixa tem quatro paredes perpendiculares, com kappas cos φ, −cos φ, sen φ e −sen φ. O ajuste prende as
   paredes nos ecos e confere tudo o que essa caixa produziria:
   - quinas de duas e de três faces;
   - o eco duplo;
   - o vai-e-volta entre paredes opostas.

   **Cada eco medido vale para um eco previsto só** (regressão S10).
7. **Confiança por parede.**
   - **alta**: eco direto com direção certa, mais outra confirmação (quina) também com direção certa;
   - **média**: eco direto com direção certa, ou duas confirmações;
   - **baixa**: o resto.

   O **teste do acaso** embaralha as distâncias dos ecos, mantendo as direções, e refaz o ajuste. `p_acaso`
   pequeno quer dizer que as quinas e os ecos cruzados confirmam a sala.
8. **Movimento.** O resíduo de cada chirp em relação à média mostra o que se mexe, com distância, direção e ritmo
   (respiração de 0,15–0,6 Hz).
9. **Duas medições.** Com o celular girado Δ no mesmo lugar:
   - `kappa_A = cos(el)·cos(α)` e `kappa_B = cos(el)·cos(α − Δ)` dão o ângulo α e a elevação de cada eco;
   - o giro da sala é a média circular de 4α;
   - cada parede é o eco horizontal mais perto em cada uma das quatro direções.

## Varredura de 5 disparos

O pedido completo está em [sala-pedido-varredura.md](sala-pedido-varredura.md). São três módulos:

- `varredura.py`: aquisição, estados, comparação e sessão;
- `disparos.py`: fusão, faixas, mudanças e resolução (só numpy);
- `poses.py`: várias posições (Python puro).

### Aquisição

- **Um só processo toca e grava.** `principal.py --trabalho` roda destacado, com a trava `sonar.trava`, que também
  barra o `medir`. Antes de mexer no volume e antes de cada disparo, ele confere `~/.controle-ir/PARAR` e o pedido
  de parada.
- **Volume.** No máximo 70 % do máximo. Não sobe sozinho para compensar um eco fraco: o disparo fraco é registrado
  como inválido, com o motivo.
- **Sequência.**
  1. Grava o fundo, sem som.
  2. Faz os disparos (sinal `rapido`: varreduras us + au, ~15 s de som cada; `modo:"completo"` soma o trem de
     chirps). A gravação começa 0,5 s antes do som.
  3. A pausa entre disparos sai do RT60 e do SNR: o tempo da reverberação cair até o fundo.
- **Validade de cada disparo.** Erro do gravador, amostras perdidas, saturação, mudança de fonte/canais/taxa, atraso
  fora de 0,45–0,95 s ou a mais de 20 ms da mediana dos anteriores, som direto com menos de 15 dB de SNR. Disparo
  inválido fica registrado e é refeito com **id novo**, até 2 a mais.
- **Início do sinal na gravação.** Sai do bloco de varredura mais nítido (pico do pente ÷ mediana). Assim, um
  aparelho que não toca ultrassom não perde as outras bandas (regressão S13).
- **Controle.** `disparos` vai até 15. O mesmo total de disparos de três posições, feito numa posição só, mostra
  quanto vem de mudar de lugar e quanto vem só de repetir.

### Previsões

Depois de cada disparo válido saem duas:

- a **individual**, só com aquele disparo;
- a **acumulada**, com os ecos dos disparos 1…k associados e fundidos pela mediana (`disparos.fundir`).

Cada uma traz teto, paredes, medidas, objetos, `encaixe`, candidatos de sala-caixa (`explica`, `cobertura`,
`concordancia`) e o veredito: "explica", "ambíguo" ou "nenhum modelo explica bem". Os limiares foram calibrados em
cenas sintéticas e **não são probabilidade**.

As paredes saem **pela direção**, não pelo rótulo A–D (regressão S12):

- **frente** é para onde o topo do celular aponta, e **trás** o oposto;
- os **lados** vão em ordem de distância (lado 1 é o mais perto). Numa posição só, esquerda e direita se espelham.

O rótulo A é a hipótese mais forte e pode trocar de um disparo para outro; a direção não troca.

- **Reprodutível.** `acao=refazer` recalcula os estados 1…k só com os arquivos guardados e confere com o que foi
  gravado na hora.
- **Gabarito só depois.** `acao=avaliar` recebe a trena depois das previsões gravadas e diz, por grandeza, se o
  último disparo corrigiu, reforçou o mesmo erro ou não acrescentou informação. Também mostra onde os disparos
  concordaram e mesmo assim erraram.
- **Comparação** (`final.json` e `tabela.md`):

  | | O quê |
  |---|---|
  | A | o 1º disparo sozinho (o algoritmo atual) |
  | B | a média simples das previsões de cada disparo, sem associar os ecos |
  | C | os ecos associados entre os disparos e fundidos pela mediana |
  | D | várias posições (`acao=sessao`, abaixo) |

  Sobre a mesma associação saem também três estimadores: a mediana, a média e a média ponderada pela qualidade do
  eco.

### Associação e fusão dos ecos (`disparos.fundir`)

1. **Trilhas.** O 1º disparo abre uma trilha por eco. Nos seguintes, cada retorno entra na trilha mais perto, **só
   pela distância e pela incerteza**: a porta é 3σ da trilha, entre 1,5 e 3 cm na banda audível.
   - A porta segue a resolução da banda, c/2B (`disparos.parametros_fusao`). A audível (2–20,5 kHz, 0,9 cm) usa
     σ = 3 mm e porta de 1,5–3 cm. A de 16–20,5 kHz (3,9 cm) usa σ ≈ 1 cm e porta de 2,9–4,5 cm: no celular, o
     mesmo eco variou 1,5–4 cm entre disparos (regressão S19).
   - Amplitude parecida nunca associa.
   - A direção (kappa) só veta: quando os dois têm direção confiável e diferem mais de 0,35.
   - Cada trilha aceita um retorno por disparo. Dois picos a 3 cm no mesmo disparo viram duas trilhas.
2. **Estatística robusta.** Cada trilha tem n, média, mediana, média ponderada (pelo nível e pela confiança da
   direção), MAD e os atípicos.
   - Atípico é |x − mediana| > 3,5 × 1,4826 × MAD, e nunca menos que 6 mm.
   - O atípico diz se é "tardio" ou "adiantado". Quando fica em ≈ k vezes a mediana, diz que pode ser o eco de
     ordem k (ida e volta k vezes).
3. **O que entra.** Entram as trilhas vistas na maioria dos disparos (apoio ≥ ⌈n/2⌉).
   - As outras ficam em `trilhas`, com `nos_ecos:false` e o motivo, para inspeção.
   - Cada eco fundido traz `apoio`, `n`, `mad_m`, as três estimativas, `atipicos` e `repetivel` (visto em todos).
4. **Retorno tardio.** Às vezes uma trilha falta num disparo, e esse disparo tem um retorno solto em ≈ k vezes a
   distância dela.
   - O retorno é marcado: "pode ser o eco de ordem k dela, não um refletor novo".
   - A trilha mostra como ficaria a estatística se fosse o mesmo retorno.
5. **Determinística.** `fundir(d[:4])` dá sempre o estado 4, com ou sem o 5º disparo depois.

O gabarito do dono, com c = 343 m/s e chegadas de 11,60, 11,64, 11,68, 11,72 e 23,20 ms:

| Estimador | Resultado |
|---|---|
| mediana | 11,68 ms → **2,003 m** |
| MAD | 0,04 ms |
| média simples | 13,968 ms → 2,396 m (puxada pelo retorno tardio) |
| o retorno de 23,20 ms | atípico, "tardio: ≈ 2× a mediana (pode ser o eco de ordem 2)", inspecionável |

Um 2º pico tardio que aparece nos 5 disparos não é descartado: vira a sua própria trilha (5 de 5), a 2ª hipótese de
reflexão.

### Resposta por faixa de frequência (`disparos.analisar_faixas`)

Cada disparo é analisado também por subfaixa:

- no bloco au: 2–5, 5–9, 9–14 e 14–20,5 kHz, mais a banda inteira;
- no bloco us: 16–20,5 kHz.

Para cada alto-falante, microfone e janela de distância (0,45–1, 1–2, 2–3, 3–4,5, 4,5–6 e 6–8,5 m), a análise dá:

- a chegada;
- a energia relativa ao som direto;
- o ruído e o SNR;
- a qualidade.

A seção `sistema` traz o ganho do som direto e o ruído por faixa.

Faixa com o som direto a menos de 10 dB do ruído sai como **"faixa insuficiente"**: o aparelho não toca ou não ouve
ali, e um eco ausente nela não quer dizer nada.

A resposta compacta (caixas de 1 cm, float16, ~200 kB) fica em `disparo-<id>.npz`, para reanálise.

**Qual banda dá a geometria** (`eco.escolher_principal`). A audível vale enquanto achar ao menos 3 ecos 10 dB acima
do ruído. Abaixo disso, vale a banda com mais ecos, e a previsão diz `banda` e `banda_motivo`. O som direto forte
não garante eco acima do ruído. Em 11/12 as duas bandas tinham o som direto 39–52 dB acima do ruído, e mesmo assim
a audível não achou eco nenhum (regressão S18). A calibração mostra `ecos_por_disparo` por banda e a
`banda_principal`. Sem eco em banda nenhuma, a linha da tabela traz `aviso` em vez de nulos calados.

### O que mudou entre os disparos (`disparos.mudancas`)

A parte estável é a mediana dos disparos, caixa a caixa (1 cm), em cada faixa útil. O resíduo de cada disparo é
medido contra um modelo de ruído: o fundo daquele disparo mais 0,7 dB de variação normal. Depois é somado nos quatro
canais e suavizado em 3 cm.

| Nível | Quando |
|---|---|
| nada detectável | Nenhuma mudança acima do limiar. **Não quer dizer sala vazia**: quem fica parado entra na parte estável, e a respiração (milímetros) não aparece entre disparos. |
| algo mudou | Mudança num disparo só, ou que mudou e ficou no mesmo lugar (porta, móvel, alguém que parou). Diz entre quais disparos mudou. |
| movimento perto de X m | Mudança que varia de um disparo para o outro, ou que muda de lugar (quem anda). Pessoa, ventilador ou cortina: o sonar não diz o quê. |
| o celular se mexeu | Os ecos mudaram em 4 lugares ou mais ao mesmo tempo, espalhados por 1 m ou mais. |
| interferência de banda larga | O fundo de um disparo subiu 6 dB ou mais na maioria das faixas (porta, água, conversa). Esse disparo fica fora da comparação. |

Na sala simulada (8 cenários × 5 sementes), os 40 casos saíram certos. Não houve falso alarme nem com a sala parada
nem com a pessoa parada.

| Cenário | Conclusão |
|---|---|
| sala parada | nada detectável |
| pessoa parada a 1,5 m | nada detectável |
| pessoa andando de 1,2 a 2,2 m | movimento perto de 1,3 m |
| celular escorregou 2 cm no 4º disparo | o celular se mexeu (disparos 4 e 5) |
| porta que abre a 1,7 m no 3º disparo | algo mudou, entre o disparo 2 e o 3, e ficou |
| ventilador a 1,1 m | movimento perto de 1,1 m |
| água correndo noutro cômodo (ruído contínuo) | nada detectável, com a sensibilidade pior |
| barulho só no 3º disparo | interferência de banda larga no disparo 3 |

Testes de movimento com gente de verdade só com participantes cientes.

### Resolução (`disparos.resolucao`)

Qual é a menor separação, em distância ao celular, entre dois refletores iguais que cada banda distingue? Saem
quatro números por banda:

- o limite c/2B;
- a separação teórica (critério de Sparrow);
- um ensaio de bancada simulado: dois ecos com fases sorteadas e ruído (SNR 40 dB), a mesma deconvolução e o
  detector de picos. Só conta quando saem **dois picos distintos**, um perto de cada eco;
- o mesmo ensaio com o detector da varredura, que soma os 4 canais e suaviza pela largura dos 14 cm entre os
  microfones.

| Banda | c/2B | Teórica | Ensaio, detector fino | Ensaio, detector da varredura |
|---|---|---|---|---|
| au 2–20,5 kHz | 0,9 cm | 1,25 cm | **2 cm** | 10 cm |
| au 14–20,5 kHz | 2,6 cm | 4,25 cm | 5 cm | 12 cm |
| au 9–14 kHz | 3,4 cm | 5 cm | 8 cm | 12 cm |
| au 5–9 kHz | 4,3 cm | 7 cm | 10 cm | 12 cm |
| us 16–20,5 kHz | 3,8 cm | 9 cm | 15 cm | 15 cm |
| au 2–5 kHz | 5,7 cm | 9,75 cm | 15 cm | 15 cm |

Para a pia, a separação é **em distância ao celular**: duas peças à mesma distância não se separam em banda
nenhuma.

- Ponha o celular de frente para a torneira, a 40–60 cm, de modo que cuba, bancada e torneira fiquem a distâncias
  diferentes.
- Leia a resposta por canal no `.npz` (detector fino, 2 cm na banda inteira).
- O detector da varredura separa só a partir de ~10 cm.

### Várias posições (sessão)

Depois da 1ª posição, a mesma sessão aceita outras, cada uma com 5 disparos (`pose:{id, x, y, giro_graus}`).
O `poses.combinar` junta todas no **referencial da P1**:

- a origem é o centro do celular na P1;
- +y é para onde o topo apontava na P1, e +x é a direita;
- z aponta para cima, e o giro é anti-horário visto de cima.

O que a junção faz, em ordem:

1. **Teto, por consenso entre as posições.** Entram os tetos propostos por cada posição e cada par de ecos vindos
   de cima em h e 2h, sempre de 1,2 a 4,5 m acima da mesa, a mesma faixa da busca de uma posição só (regressões
   S16 e S22). Vence o que mais posições confirmam com o teto e o eco duplo. O eco precisa **vir de cima**, por um
   destes dois caminhos (regressão S21):
   - o alto-falante de cima (o fone) o favorece, com `cima_db` de pelo menos 1 dB;
   - ou a geometria decide: todas as posições que o alcançam o veem na mesma distância, e nenhuma parede sozinha
     ficaria assim. Andar de lado só tira as paredes de lado; andar para a frente tira as da frente e de trás.

   Se nenhum dos dois decide, o candidato vira a ambiguidade **"teto ou parede"**, e o teto fica como
   `pendente`, com as paredes ainda possíveis. Enquanto um candidato mais baixo estiver pendente, um eco que vem de
   cima mais longe não vira teto: ele pode ser a quina desse teto com uma parede, R = √(d² + h²).
2. **Previsões por fontes-imagem.** Para cada parede: o eco direto, a quina com o teto, a parede dupla (2d), a
   parede com o duplo do teto e as quinas de 2ª e 3ª ordem entre paredes. Cada eco medido vale para uma previsão
   só; a tolerância é de 3σ, entre 1,5 e 10 cm, e o kappa só veta.
3. **Paredes como sala-caixa.** Cada eco gera duas hipóteses de direção, α = giro ± arccos(kappa). O ajuste prende
   as paredes em direções ortogonais (folga de 3°). Uma parede só entra com **apoio exclusivo**: ecos que as outras
   paredes, até a 3ª ordem, não explicam. Assim um eco de quina não vira parede (regressão S15).
4. **Categorias**, a mesma legenda do 3D:
   - **medida**: o apoio exclusivo vem de duas posições ou mais (ou do eco direto e da quina com o teto na mesma
     posição), e nenhum espelho dela segue aberto;
   - **inferida**: desenhada pela caixa, mas com apoio de uma posição só, ecos divididos com outra parede ou
     espelho aberto;
   - **sem cobertura**: nenhum eco naquela direção; desenhada a 3 m só para fechar a caixa.
5. **Espelho esquerda/direita.** Fica guardado como ambiguidade até que uma posição preveja, para as duas
   hipóteses, ecos a mais de 2 cm um do outro (ou kappas a mais de 0,7) e o eco medido confirme uma e negue a
   outra.
6. **Objetos.** Um ponto vira objeto se aparece em duas posições ou mais, nenhuma posição que devia vê-lo o
   desmente, e ele fica dentro das paredes.
7. **Próxima posição.** É o menor deslocamento ou giro da grade (±0,25, ±0,5 e ±1 m na mesma mesa, ou 90° no
   lugar) que separa as ambiguidades abertas. Vem com a instrução pronta para o dono, por exemplo: "Mova o celular
   25 cm para a direita (de quem olha a tela com o topo apontando para longe, como na P1), mesma orientação, e
   marque o lugar com fita."
   - **"Teto ou parede" vem primeiro**, porque sem teto uma parede só entra com três posições. O passo é na mesa,
     sem girar (girar no lugar não muda distância nenhuma), para o lado em que mais paredes possíveis mudam. Com
     uma posição e o kappa não confiável, qualquer parede é possível: 25 cm para a direita tiram as de lado, e,
     se o eco não mudar, 25 cm para a frente tiram as da frente e de trás.
   - Sem nada ambíguo, mas com a sala ainda indeterminada (teto não confirmado ou menos de duas paredes medidas),
     a sessão continua andando até a P5, no eixo em que as posições menos andaram. Com duas posições ou mais, isso
     só vale se alguma posição viu teto.

Cada parede sai com a distância, o ângulo, a categoria, a incerteza e a **sustentação**: as posições e os ecos
(distância, kappa, em quantos disparos, tipo) que a sustentam. A sessão grava `sessao.json` e o 3D com todas as
posições (`modelo3d.html` na pasta da sessão).

Na sessão simulada de ponta a ponta (sala de 3,2 / 2,9 / 2,6 / 3,4 m, teto 2,06 m):

| Posições | Frente | Esquerda | Fundo | Direita | Espelho |
|---|---|---|---|---|---|
| só a P1 | 3,199 (inferida) | 2,898 (inferida) | 2,600 (inferida) | 3,403 (inferida) | aberto; pede a P2 25 cm à direita |
| P1 + P2 | 3,199 (medida) | 2,903 (inferida) | 2,602 (medida) | 3,403 (inferida) | resolvido |

Com a P2, esquerda e direita ficaram à mesma distância (3,15 m) e o eco serve às duas: por isso continuam
"inferida", com a distância certa.

Em 60 salas sintéticas com 4 posições cada (gerador `testes/sala_cenas.py`), **nenhuma parede "medida" saiu
errada**, nem com 6 ecos espúrios por posição:

- de 236 a 240 das 240 paredes saíram "medida" e certas (até 10° e 3 cm, no lado certo); as outras saíram
  "inferida", com a geometria certa;
- os objetos acertam cerca de 60 %, e os falsos crescem com os ecos espúrios.

As constantes foram ajustadas nessas mesmas salas: não é uma validação independente.


### Registros e coleta

- **Registros.** Ficam em `~/.controle-ir/medicoes/sala/varreduras/<sessão>/<pose>/`:
  - `pedido.json`, `ruido.json`, `estado.json`, `final.json`;
  - `disparo-<id>.json` e `disparo-<id>.npz` (a resposta por faixa);
  - `estados.json` e `tabela.md`;
  - `modelo3d.html`/`.obj`/`.json` da posição;
  - `avaliacao.json`.

  Na pasta da sessão ficam `sessao.json` e o 3D com todas as posições.
- **Coleta guiada no Termux.** `bash ~/controle-ir/capacidades/sala/coleta.sh [sessão]` faz testar → calibrar →
  varredura por posição → avaliar. Depois de cada posição, mostra as ambiguidades abertas e sugere a próxima
  posição.

**Calibração** (`acao=calibrar`) registra:

- a fonte de áudio e os microfones;
- os efeitos do Android na sessão do gravador: ganho automático, cancelamento de eco e supressão de ruído,
  disponíveis e ligados;
- o fundo por canal e por faixa, e se os canais são microfones diferentes;
- a repetibilidade do atraso e do teto;
- o SNR do som direto por banda ("útil", "fraca" ou "insuficiente");
- a folga até saturar;
- a linearidade: a meia amplitude tem de cair 6,02 dB, senão há ganho automático no caminho;
- com `parede_m`, o erro contra a trena.

Tudo vai para `~/.controle-ir/medicoes/sala/calibracao.json`.

Até aqui, tudo foi testado **só em simulação** (`testes/test_sala_varredura.py`, `test_sala_disparos.py` e
`test_sala_poses.py`). Uma simulação aprovada valida o algoritmo naquele cenário; a capacidade do telefone requer
medição física.

## Junto com as outras capacidades

| Capacidade | Para quê |
|---|---|
| `termometro` | A velocidade do som: c = 331,3·√(1 + T/273,15). Cada 3 °C mudam ~0,5 % nas distâncias, ou 1,5 cm a 3 m. Sem leitura confiável nas últimas 3 h, o `medir` lê o termômetro antes de tocar, com o celular parado. Se ainda faltar, usa 25 °C e avisa. |
| `bluetooth` | Quantos celulares, relógios, fones e computadores estão por perto, por faixa de distância. **Só contagem**: nada de nome nem de endereço (`resumo_bluetooth`). Confirma o "tem gente perto" do sonar sem identificar ninguém. |
| sensores (`termux-sensor`) | O giro (vetor de rotação com bússola, que guarda a referência entre chamadas) e a inclinação. Avisa se o celular não está deitado ou se girou durante a medição. O giro entre duas medições alimenta a fusão. |
| `tela` | O `rish` (Shizuku) e a pasta de troca com o shell, reaproveitados do agente de tela. |

## Quanto acerta

**Na sala simulada** dos testes (`testes/sala_simulada.py`): fontes-imagem até a 3ª ordem, atraso fracionário,
cauda de reverberação, ruído, latência de 0,69 s, dois objetos e uma pessoa que respira.

| Medida | Erro |
|---|---|
| Ecos de paredes e teto | ≤ 6 mm (em geral 1–3 mm) |
| Teto | ±3 cm; confiança alta ou média, com o eco duplo |
| Paredes de confiança alta/média | ±3 cm |
| Uma medição | 3 ou 4 paredes certas; a parede ambígua sai como confiança baixa |
| Duas medições a 90° | As 4 paredes, no lado certo; largura e comprimento ±4 cm |
| Pessoa que respira a 1,75 m | ±10 cm, com a direção |

**Na sala real (10/12)**, ainda com o protótipo (c = 343 m/s, sem os quatro pares):

- teto 2,064 m acima do celular (±2 cm), ou seja, pé-direito ≈ 2,8 m;
- uma parede lateral a 3,65 m, com a quina teto-parede em 4,18–4,19 m;
- parede de trás ≈ 3,25 m (média);
- frente ≈ 2,81 m e outro lado ≈ 2,41 m (baixa);
- sala ≈ 6 × 6 m (largura 5,6–7,5; comprimento 4,3–8), área ≈ 37 m², volume ≈ 100 m³, RT60 0,79 s.

O teste do acaso reprovou a sala inteira (24,8 pontos contra média de 24,5 e máximo de 29,3 nos sorteios). Por
isso só o teto e a parede lateral entraram como medidos.

**Primeira varredura no celular (11/12, 23:40, posição P1, 1.0.131; reanálise na 1.0.132).** Sem trena ainda,
então os números abaixo são previsões, não acertos.

- Calibração: atraso 677,6 ms (±7 ms, alternando um período de áudio, regressão S17); som direto 40 dB acima do
  ruído na banda audível e 50 dB na de 16–20,5 kHz; microfones a 19,24 amostras (0,14 m); sem ganho automático
  no gravador, mas o pico do som direto fica em −2 dBFS até na meia amplitude (limitador no caminho; as
  distâncias não dependem disso).
- Ruído de fundo: −45 dBFS no microfone de cima, quase todo em 5–9 kHz (−47,5 dBFS); o celular não estava
  carregando. Na banda audível, nenhum eco passou 10 dB acima dele, e a 1.0.131 deu as cinco previsões nulas
  (regressão S18).
- Na banda de 16–20,5 kHz: 18 a 26 ecos por disparo; 10 a 13 trilhas fundidas com apoio de 3 a 5 disparos
  (0,66; 1,15; 1,83; 2,15; 2,51; 3,78; 4,83; 5,54; 6,45; 7,54 m).
- Previsão acumulada dos 5 disparos: teto candidato a 1,83 m (confiança média na previsão da posição); parede atrás
  a 2,51 m (eco direto, kappa −1, confiança média); as outras paredes com confiança baixa; veredito "nenhum modelo
  explica bem". As previsões individuais variam muito (teto de 1,57 a 4,18 m): a mediana associada (C) e a média
  simples (B: teto 2,94 m) discordam.
- A sessão (várias posições) não confirmou o teto: o eco de 1,83 m não chega mais forte pelo alto-falante de cima
  (−0,4 dB) e pode ser parede de lado. Sem teto, nenhuma parede entra como medida com uma posição só, então a
  sessão pede a P2: 25 cm para a direita, mesma orientação (regressão S20).
- Na 1.0.133, o candidato de 1,83 m vira a ambiguidade "teto ou parede", com parede possível de qualquer lado.
  - A P2 continua 25 cm para a direita: se o eco ficar em 1,83 m, não é parede de lado.
  - Então a P3 vai 25 cm para a frente: se ele ainda não mudar, é o teto, confirmado pela geometria.
  - Antes, a P2 dava o mesmo resultado com o teto ou com uma parede de lado (regressão S21). A simulação feita com
    os ecos reais da P1 mostrou isso.
- Em 10/12, na banda audível, o teto saiu 2,06 m acima do celular. Se a mesa for a mesma, o eco de 1,83 m não é o
  teto, o que concorda com a sessão.

## Limites

- **Uma medição não separa esquerda de direita.** Kappa é um cosseno. A capacidade diz "de lado (esquerda ou
  direita)", e a 2ª medição girada resolve.
- Pessoas, cadeiras e mesas entre o celular e a parede tapam o eco direto. As quinas teto-parede ajudam, e as
  paredes podem sair como confiança baixa.
- Ecos a menos de ~8 cm um do outro se misturam: a direção sai `confiavel:false`, mas a distância continua boa.
- Paredes não planas (janelas, quadro, armários) espalham o eco.
- Barulho alto e conversa atrapalham pouco nas varreduras, porque elas se repetem e são somadas. O movimento,
  porém, também pega quem fala e gesticula.
- O microfone do POCO tem 14 cm de base: a direção vale como "frente/trás/lado" (±0,1–0,3 em kappa), não como
  ângulo fino.
- **Quina ou parede?** Com o teto a 2,06 m, uma parede a 2,71 m tem a quina teto-parede em
  √(2,71² + 2,06²) = 3,40 m. Um eco a 3,40 m pode ser essa quina ou uma parede a 3,40 m.
  - Na sala simulada, os 5 disparos concordaram em "lado a 2,71 m" e erraram: a parede estava a 3,40 m.
  - Repetir não corrige um erro de modelo. Uma 2ª posição sim, porque a quina e a parede mudam de distância de
    jeitos diferentes.
- **Repetir não é medir de novo.** 5 disparos no mesmo lugar tiram o ruído e os retornos soltos, mas não o
  espelho esquerda/direita nem a confusão quina/parede. Para isso servem as várias posições.

## Como subir a precisão

1. **Duas medições, girando ~90° no mesmo lugar.** Resolvem esquerda/direita e firmam as paredes pela consistência
   da distância nas duas.
2. **Temperatura.** Rode `termometro acao=ler` com o celular parado, ou informe `temperatura`.
3. **Mais de um lugar da sala.** Medições em pontos diferentes, com a posição relativa conhecida (por exemplo, o
   celular arrastado 1 m ao longo da mesa), permitem triangular as paredes. Como faz o BatMapper, que anda junto
   das paredes com o celular.
4. **Volume e silêncio.** Volume 0,6–0,8 sem saturar (a capacidade avisa se saturar) e a sala quieta.
5. **Calibrar o par de microfones.** `l_mic` e `delta_mic` com um eco de direção conhecida (a parede em frente ao
   topo do celular) deixam a direção mais exata.

## Pesquisa que embasou

- **BatMapper** (MobiSys 2017): mapeamento da planta com 1 alto-falante e 2 microfones de celular, mais a IMU;
  1–2 cm até ~4 m andando junto das paredes. <https://zhoubinwy.github.io/pdf/batmapper.pdf>
- Alcance acústico com rastreio inercial no celular (MDPI Machines, 2023): <https://mdpi.com/2075-1702/11/2/205>
- Dokmanić et al., "Acoustic echoes reveal room shape" (PNAS 2013): ordenar ecos de primeira ordem com matrizes de
  distâncias euclidianas. EchoSLAM (Kreković, Dokmanić, Vetterli): <https://ar5iv.labs.arxiv.org/html/1608.08753>
- Várias orientações do mesmo sensor para resolver a ambiguidade de direção: <https://pmc.ncbi.nlm.nih.gov/articles/PMC3725100>
- Ecos de sala e geometria: <https://infoscience.epfl.ch/record/163240/files/05946405.pdf?version=1>
- Falsos picos de FMCW com pouca relação sinal/ruído e EchoSpot: <https://par.nsf.gov/servlets/purl/10338349>,
  EchoTrack <https://cis.temple.edu/~yu/research/EchoTrack-InfoCom17.pdf>
- EchoScan / RGI-Net (redes neurais com arranjos circulares): <https://arxiv.org/html/2310.11728v4>. Não se aplica a
  dois microfones, mas confirma o uso dos ecos de 2ª ordem.

## Privacidade

- O áudio é apagado logo depois da análise, a menos que `guardar_audio:true`.
- Ficam só os números, em `~/.controle-ir/medicoes/sala/`.
- Do Bluetooth entra só a contagem por tipo.
- O sonar não identifica pessoas: diz só que algo se mexe a tal distância.

## Regressões

As regressões S9 a S22 estão em [regressoes.md](regressoes.md):

- **S9**: a busca da latência ia só até 0,6 s;
- **S10**: o ajuste usava o mesmo eco para duas paredes;
- **S11**: a medição guardada perdia a fusão das duas medições, e o 3D saía espelhado;
- **S12**: a tabela da varredura comparava paredes pelo rótulo A–D, que troca de um disparo para outro, em vez
  da direção;
- **S13**: o início do sinal saía só do bloco de ultrassom; num aparelho que não toca ultrassom, as outras bandas
  se perdiam;
- **S14**: com o eco duplo do teto misturado com uma quina, o teto perdia pontos como se o duplo faltasse, e a
  soma de duas paredes virava o teto;
- **S15**: nas várias posições, um eco de quina virava parede "medida" (4,67 m no lugar de 3,20 m);
- **S16**: nas várias posições, se todas as poses propunham o teto errado, o certo nem entrava no consenso.
- **S17**: o atraso do POCO alterna um período de áudio (20,4–20,9 ms) entre disparos, e o limite de 20 ms descartava disparos bons;
- **S18**: com ruído de fundo forte na banda audível, a previsão saía toda nula, sem dizer por quê, embora a banda de 16–20,5 kHz tivesse ecos;
- **S19**: a porta da fusão, feita para a resolução da banda audível, partia em várias trilhas os ecos da banda de 16–20,5 kHz, que variam 1,5–4 cm entre disparos;
- **S20**: sem teto confirmado nem paredes, a sessão não pedia a próxima posição ao dono.
- **S21**: o teste do alto-falante de cima recusava o teto em qualquer número de posições, e a P2 pedida não
  separava teto de parede;
- **S22**: um objeto perto (0,41 m) que vinha de cima virava teto pelo par teto-duplo, que não tinha a faixa de
  1,2–4,5 m.

Os testes ficam em `testes/test_sala.py`, `testes/test_sala_varredura.py`, `testes/test_sala_disparos.py` e
`testes/test_sala_poses.py`.
