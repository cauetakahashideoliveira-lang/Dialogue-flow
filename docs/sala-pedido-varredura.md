# Aprimorar o mapeamento acústico de ambientes com o celular

Trabalhe na ferramenta que já está pronta. Hoje ela emite som pelo celular, captura os ecos, compara o resultado com cerca de 27 modelos de sala e produz uma estimativa do ambiente. Descubra no código como esse fluxo realmente funciona. Implemente a melhoria no mesmo ponto de entrada que eu já uso e preserve a opção de executar o teste original para comparação.

**Quero acionar uma varredura e obter cinco medições consecutivas por posição do celular, uma previsão individual por medição e uma previsão acumulada após cada nova captura.** Quero descobrir o quanto isso melhora a estimativa das dimensões, o mapa 3D, a detecção de movimento e, no limite, o reconhecimento de objetos como uma pia e uma torneira fechada. Mantenha essa ambição como alvo experimental. Para cada resultado, mostre que observação o sustenta e em quais condições ele se repete.

## 1. Medir o ponto de partida e calibrar o telefone

- Localize o emissor, a aquisição, o processamento, a comparação com os modelos e a saída 3D. Verifique se cada um dos 27 modelos corresponde a uma planta medida, uma classe de ambiente, uma simulação ou uma gravação de referência. Registre como é calculado o escore atual e quais resultados já têm comparação com medidas reais.
- Identifique aparelho, rota de áudio, alto-falante e microfones realmente acessíveis, número de canais independentes, taxa de amostragem e formato. Meça a banda útil do conjunto emissor–microfone, o ruído de fundo, a saturação, a repetibilidade dos atrasos e a chegada do som direto. Verifique interferência de ganho automático, cancelamento de eco e supressão de ruído. Se o Android anunciar captura sem processamento, confira o suporte e o comportamento real do aparelho.
- Comece com o sinal da ferramenta atual. Se fizer sentido, compare-o com uma varredura de frequência conhecida e derive a resposta ao impulso por deconvolução ou correlação apropriada ao sinal. Use um nível confortável, suficiente para medir o retorno, com limite de volume e intervalo entre emissões. Ganho de precisão precisa aparecer em teste com nível comparável. Evite subir o volume automaticamente para compensar um eco fraco.
- Faça um ensaio simples diante de uma parede a distâncias conhecidas por trena. Verifique erro sistemático e variação ao afastar o telefone. Se a distância for contada a partir do som direto, o atraso representa o **excesso de percurso** em relação ao caminho direto. Considere a separação entre alto-falante e microfone. A aproximação `d = c × Δt / 2` vale para o modelo ideal de ida e volta com emissor e receptor praticamente coincidentes e tempo de referência calibrado. Declare as hipóteses e o valor usado para a velocidade do som.

Para validar a calibração, salve uma execução reproduzível da versão atual, a calibração utilizada e as limitações efetivamente encontradas. Se a captura física estiver indisponível, prossiga com gravações já autorizadas e simulações, identificando a origem dos dados.

## 2. Implementar cinco disparos e cinco previsões por posição

Ao acionar o teste, capture o ruído de fundo e execute cinco ciclos completos de emissão e gravação com o telefone imóvel, mesma orientação, volume e configuração de áudio. Comece a gravar antes da emissão. Escolha a pausa entre ciclos pelo tempo que a reverberação leva para voltar perto do ruído de fundo. Registre o instante de cada disparo. Valide sincronia, clipping e perda de amostras em cada ciclo.

Para a rodada `i`, grave a **previsão individual** calculada só com a captura `i` e a **previsão acumulada** usando apenas as capturas `1…i`. Guarde os candidatos de sala, escores, dimensões estimáveis, evidências de movimento, validade e motivo de eventual rejeição. Esse histórico precisa permitir responder “a quinta captura corrigiu a primeira, reforçou o mesmo erro ou não acrescentou informação?”. Registre também as capturas inválidas e atribua um novo identificador a cada repetição adicional.

Valide que uma execução produz cinco registros individuais e cinco estados acumulados. Reproduzir os estados 1 a 4 sem fornecer a quinta gravação deve gerar os mesmos resultados que foram salvos para esses estados.

## 3. Estimar o que retorna em cada faixa de frequência

1. Alinhe cada captura ao sinal de referência e extraia a resposta em função de **tempo e frequência**. Para cada posição, canal, faixa útil e janela de atraso, registre tempo de chegada, energia relativa, ruído de fundo, relação sinal-ruído e qualidade da detecção. Preserve a resposta integral para conferir casos ambíguos.
2. Associe retornos compatíveis entre disparos pelo atraso e pela incerteza da medição. Em um banheiro podem chegar quase juntos ecos de parede, bancada e piso. Preserve dois candidatos quando os dados admitirem duas reflexões. Evite combinar picos apenas porque têm amplitudes parecidas.
3. Compare a média simples com a mediana e uma média ponderada pela qualidade. Para cada retorno, informe quantas capturas o sustentam e uma medida de dispersão, como o desvio absoluto mediano (MAD). Calcule estatísticas separadamente por posição. Use fase ou média de formas de onda apenas quando a sincronização permitir combinação coerente.
4. Um eco presente em cinco de cinco disparos é repetível naquela posição. A precisão absoluta depende também da calibração e da associação correta. Estime a incerteza com ensaios independentes em outras posições, sessões e salas. Um retorno ausente numa faixa pouco sensível do aparelho deve aparecer como “faixa insuficiente”. Meça em bancada a menor separação na qual o aparelho ainda distingue dois refletores conhecidos. Compare esse limite com a separação entre cuba, bancada e torneira para escolher a próxima banda e posição. Registre os cálculos em código reproduzível.

**Teste numérico com gabarito.** Simule trajetos de ida e volta ideais, com `c = 343 m/s`, e chegadas em 11,60 ms, 11,64 ms, 11,68 ms, 11,72 ms e 23,20 ms. A mediana dos cinco valores é 11,68 ms, o MAD é 0,04 ms e a distância correspondente à mediana é aproximadamente 2,003 m. A média simples de todos corresponde a aproximadamente 2,396 m. O método deve sinalizar o retorno tardio e permitir inspecioná-lo. Crie também um caso em que um segundo pico tardio aparece de maneira consistente nas cinco capturas junto com o primeiro. O sistema deve preservar a hipótese de uma segunda reflexão.

## 4. Localizar superfícies em 3D usando várias posições

Depois do bloco de cinco disparos fixos, ofereça um modo guiado para repetir o bloco em posições diferentes e conhecidas. Comece com pontos marcados no piso, deslocamentos laterais e pelo menos duas alturas quando o teste envolver altura. Registre posição, orientação e incerteza. Usar marcas medidas manualmente é suficiente para a primeira validação. Se utilizar IMU ou rastreamento visual para estimar a pose, identifique essa assistência e teste separadamente a configuração que usa apenas áudio para observar a cena.

Reconcilie as medições em um mesmo sistema de coordenadas. Verifique quais superfícies explicam os atrasos de várias posições, considerando percurso de ida e volta, reflexões de ordem superior e incerteza da pose. Ajuste primeiro as estruturas grandes para as quais houver suporte, como paredes, piso e teto. Examine os retornos residuais para procurar detalhes menores. Quando duas hipóteses explicarem os dados, sugira uma próxima posição que produziria previsões diferentes entre elas.

No mapa 3D, diferencie por legenda **superfície sustentada por medição**, **geometria inferida por um modelo de sala** e **região sem cobertura suficiente**. Exiba unidades, posições do celular e, quando estimáveis, faixas de incerteza. Cada superfície ou objeto proposto deve apontar para as poses e os retornos que o sustentam.

**Teste de ambiguidade espacial.** Em uma simulação ideal, dois refletores pontuais em `x = +1 m` e `x = −1 m` estão à mesma distância de um sensor na origem. Cinco disparos nessa origem continuam compatíveis com as duas posições. Ao mover o sensor para `x = +0,25 m`, as distâncias previstas passam a 0,75 m e 1,25 m. Verifique que o sistema conserva a ambiguidade inicial e usa a nova medição para resolvê-la quando o retorno for distinguível.

## 5. Comparar com o catálogo e testar movimento e objetos

**Catálogo de salas.** Para cada rodada e para a fusão final, mostre os melhores candidatos, a margem entre eles e o quanto explicam as observações. Compare o método atual com a média simples e a fusão robusta. Inclua a saída “nenhum modelo explica bem” para ambientes fora do catálogo ou ambíguos. Calibre o limiar em exemplos separados do teste. Só apresente escores como probabilidades se a calibração for verificada. Trate a semelhança da sala e a evidência da presença de um objeto como resultados distintos.

**Movimento.** Preserve a sequência temporal original. Estime a parte estável do ambiente e procure alterações temporalmente coerentes nos resíduos entre disparos. Compare sala imóvel, voluntário parado, voluntário em movimento, movimento do próprio telefone e interferências como porta, ventilador e água corrente. Meça acertos, falsos alarmes e tempo de detecção. Quando o sinal sustentar apenas “algo mudou”, mostre esse nível de conclusão. Uma janela sem movimento detectável não permite concluir que a sala está vazia. Faça os testes com participantes cientes da medição.

**Pia e torneira.** Numa prova cega, avalie separadamente a presença de um refletor, a sua posição e a identificação do objeto. Comece com uma superfície grande, depois bancada ou cuba e por último torneira fechada. Num suporte controlado, alterne aleatoriamente a mesma cena com a peça presente, ausente, deslocada e substituída por um objeto metálico de tamanho parecido. Mantenha a posição do celular comparável. Inclua peças e ambientes que não entraram na calibração. O operador guarda o gabarito até que a previsão esteja gravada.

No banheiro real, teste a torneira **fechada** e avalie água corrente em uma condição separada. Compare o resultado acústico com o palpite trivial “todo banheiro tem torneira”. Fotografia, trena ou marcação manual podem fornecer o gabarito em ambiente autorizado. O estimador acústico recebe somente os dados previstos para a inferência. Se apenas o retorno da bancada for reprodutível, o mapa pode indicar esse volume e deixar a classe da peça em aberto.

## 6. Demonstrar o ganho sobre a ferramenta atual

Use as mesmas cenas para as quatro variantes.

- **A** usa o algoritmo atual com o primeiro disparo.
- **B** usa cinco disparos na mesma posição com média simples.
- **C** usa os mesmos cinco com associação de ecos e fusão robusta.
- **D** combina várias posições com cinco disparos em cada uma.

Quando D melhorar, informe o tempo e as capturas adicionais. Para distinguir ganho de ponto de vista de ganho por quantidade, inclua um controle com o mesmo número total de disparos em uma posição, ao menos em um subconjunto representativo.

| Resultado | Como avaliar |
|---|---|
| Dimensões e mapa | Erro em centímetros por dimensão e por superfície contra medidas independentes. Informe também cobertura do mapa e erros grandes. |
| Escolha entre modelos | Acerto do primeiro candidato e dos três primeiros quando houver gabarito de modelo, confusões e falsa aceitação de salas fora do catálogo. |
| Movimento | Sensibilidade por sequência anotada, falsos alarmes por tempo de observação e atraso até detectar. |
| Objetos | Precisão e revocação por classe, erro de localização nos acertos e frequência de “inconclusivo”. Publique também os falsos positivos. |
| Repetição e custo | Evolução do primeiro ao quinto disparo, variabilidade entre sessões, tempo por varredura e benefício marginal de novas posições. |

Reserve salas e sessões inteiras para teste cego. Mantenha todas as repetições de uma mesma cena no mesmo conjunto. Conte os cinco disparos da mesma posição como um bloco na avaliação entre ambientes. Mostre o número de ambientes, poses e blocos. Se os dados forem insuficientes para estimar uma taxa confiável, apresente os casos observados e a próxima coleta que pode mudar a conclusão. Uma simulação aprovada valida o algoritmo naquele cenário. A capacidade do telefone requer medição física.

## Execução e entrega

Use um responsável pelo pipeline e pela aquisição. Se o trabalho puder avançar em paralelo, delegue processamento de sinais e reconstrução geométrica a especialistas diferentes e dê a uma revisão independente os testes cegos. Um único processo controla a emissão e a captura do celular durante o ensaio. Nenhum avaliador deve ter acesso às respostas corretas antes de gravar sua previsão.

Entregue o código integrado, como acionar o modo original e o de cinco disparos, um roteiro curto de coleta com o telefone, uma tabela das cinco previsões individuais e acumuladas, um mapa 3D com legenda e o comparativo A/B/C/D. Identifique claramente as medições feitas no aparelho, os resultados obtidos com gravações anteriores e os testes sintéticos. Se o aparelho precisar ser reposicionado por mim, implemente antes tudo que puder, e me peça exatamente a posição e a ação necessárias para a próxima medição.

No relatório final, quantifique o ganho de precisão, indique onde os cinco disparos concordaram e ainda assim estavam errados e recomende o próximo teste com a melhor chance de distinguir uma pia de uma torneira.

### Referências técnicas para orientar a implementação

- [Farina — medição da resposta ao impulso com varreduras de frequência](https://aes.org/publications/elibrary/elibrary-page/?id=10211)
- [Dokmanić e colaboradores — geometria de salas a partir de ecos e associação de reflexões](https://dokmanic.ece.illinois.edu/assets/pdf/Dokmanic2013dz.pdf)
- [BatMapper — construção de plantas com sinais acústicos e inerciais de smartphones](https://zhoubinwy.github.io/pdf/batmapper.pdf)
- [BatVision — conjunto de pesquisa com microfones binaurais e profundidade visual usada como referência](https://amandinebtto.github.io/Batvision-Dataset/)
- [Android — fontes de áudio e disponibilidade de captura sem processamento](https://developer.android.com/reference/android/media/MediaRecorder.AudioSource)
- [OMS — escuta segura e exposição sonora](https://www.who.int/news-room/questions-and-answers/item/deafness-and-hearing-loss-safe-listening)
