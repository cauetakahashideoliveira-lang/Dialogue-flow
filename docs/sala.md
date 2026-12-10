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
| `{acao:"varredura", pose:{id:"P1"}}` | 5 disparos na mesma posição. Dá a previsão de cada disparo sozinho e a acumulada depois de cada captura. Roda num processo próprio; a resposta chega em até `esperar_s` (120 s), e o resto sai em `{acao:"estado"}`. Veja "Varredura" abaixo. |
| `{acao:"calibrar", parede_m:3.2}` | Grava o fundo, faz 5 disparos iguais e 1 a meia amplitude. Mede atraso, faixas, folga e ganho automático. Com `parede_m`, compara com a trena. |
| `{acao:"parar"}`, `{acao:"refazer"}`, `{acao:"avaliar", gabarito:{…}}` | Parar interrompe a varredura (o volume volta). Refazer recalcula os estados a partir dos arquivos e confere. Avaliar compara com a trena, sempre depois da previsão gravada. |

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

## Varredura de 5 disparos (em construção)

O pedido completo está em [sala-pedido-varredura.md](sala-pedido-varredura.md). O que falta está em
[HANDOFF-sala.md](HANDOFF-sala.md).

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
- **Previsões.** Depois de cada disparo válido saem duas:
  - a **individual**, só com aquele disparo;
  - a **acumulada**, com os disparos 1…k fundidos (`disparos.fundir`, ainda por escrever).

  Cada uma traz teto, paredes, medidas, objetos, `encaixe`, candidatos de sala-caixa (`explica`, `cobertura`,
  `concordancia`) e o veredito: "explica", "ambíguo" ou "nenhum modelo explica bem". Os limiares foram calibrados em
  cenas sintéticas e **não são probabilidade**.
- **Reprodutível.** `acao=refazer` recalcula os estados 1…k só com os arquivos guardados e confere com o que foi
  gravado na hora.
- **Gabarito só depois.** `acao=avaliar` recebe a trena depois das previsões gravadas e diz, por grandeza, se o
  último disparo corrigiu, reforçou o mesmo erro ou não acrescentou informação.
- **Comparação.** A (1º disparo, o algoritmo atual), B (média simples), C (mediana com associação entre disparos) e
  C ponderada.
- **Registros.** Ficam em `~/.controle-ir/medicoes/sala/varreduras/<sessão>/<pose>/`:
  - `pedido.json`, `ruido.json`, `estado.json`, `final.json`;
  - `disparo-<id>.json` (+ `.npz` quando houver o `disparos.py`);
  - `estados.json` e `tabela.md`;
  - `modelo3d.html`/`.obj`/`.json`;
  - `avaliacao.json`.
- **Coleta guiada no Termux.** `bash ~/controle-ir/capacidades/sala/coleta.sh [sessão]` faz testar → calibrar →
  varredura por posição → avaliar.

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

Até aqui, tudo foi testado **só em simulação** (`testes/test_sala_varredura.py`). Nada disso rodou no celular ainda.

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

As regressões S9, S10 e S11 estão em [regressoes.md](regressoes.md):

- **S9**: a busca da latência ia só até 0,6 s;
- **S10**: o ajuste usava o mesmo eco para duas paredes;
- **S11**: a medição guardada perdia a fusão das duas medições, e o 3D saía espelhado.

Os testes ficam em `testes/test_sala.py` e `testes/test_sala_varredura.py`.
