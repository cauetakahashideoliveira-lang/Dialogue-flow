---
name: abertura-cinematografica
description: Procedimento para produzir uma abertura cinematográfica curta (10–20 s) no estilo de vinheta de série — fotos e vídeos pessoais ou de cliente viram sets 2.5D com parallax, câmera contínua que entra nas cenas e passa por trás das pessoas, cor de película, cortes nas batidas do tema musical, letreiro próprio com hierarquia, Polaroids 3D e uma entrada 3D (TV ou objeto no Blender) atravessada pela câmera. Use quando o pedido for "abertura", "vinheta", "intro de série", "abertura estilo seriado/HIMYM/Friends", "filme de abertura do site", "fazer as fotos virarem cena com profundidade", "cortar nas batidas", "letreiro de série" ou "Polaroids caindo". Não use para assistir/transcrever um vídeo (skill assistir), para o site em si (skill site-cinematografico, no repositório da operação) nem para edição longa.
argument-hint: "[estudo | curadoria | camadas | camera | cor | ritmo | letreiro | polaroids | entrada3d | folhas | rodada] ..."
---

# Abertura cinematográfica

Método aprovado pelo dono em 17/12/2026 ("pode ficar, está perfeito"), numa abertura de 16,83 s para um
site-presente privado: TV 3D no Blender → a câmera atravessa a tela → sets 2.5D com parallax nas batidas do tema →
título no acorde final. Aqui está o procedimento generalizado; nada do material original vem junto.

Em uma frase: **o filme se ajusta à música, a câmera nunca para e entra nas cenas, cada cena fica tempo suficiente
para ser entendida, e nada vai ao dono sem folha de quadros olhada por você.**

O site que recebe o filme segue a skill `site-cinematografico` (repositório da operação,
`.claude/skills/site-cinematografico/`): lá estão o loader que vira o site e a regra "fim de um vídeo é o começo do
próximo". Esta skill cobre só o filme.

## Quando usar

- Abertura de série, episódio, site-presente, evento, marca ou produto com material real (fotos e vídeos de
  celular), de 10 a 20 s, com música.
- Correção de uma abertura já feita (rodadas com o dono).
- Peças soltas do mesmo método: cortes numa batida, folha de conferência, Polaroid com halação, cor de película.

## Regras (o que o dono aprovou e rejeitou, generalizado)

**Referência e ideia**

1. **A referência manda em cor, estética, ritmo e título.** Estude-a quadro a quadro antes de tudo (cortes com
   tempo, duração de cada plano, cor, como o título entra). Mude só quando o contexto pedir.
2. **Fuja da primeira ideia óbvia.** Mosaico de fotos, corações, linha do tempo e filtro pronto foram rejeitados.
   Teste: "se a cena funcionaria igual para qualquer pessoa, ela sai".
3. **Conexão vale mais que beleza.** Os takes escolhidos são de olhares, de um olhando o outro, dos dois sorrindo
   um para o outro, de sorriso para a câmera. Takes bonitos e sem conexão foram rejeitados ("de outro mundo").

**Imagem**

4. **Enquadramento aberto.** O rosto nunca ocupa a tela: as pessoas aparecem com espaço e um pouco do cenário.
   Close só de passagem. Vídeo ampliado no máximo ~1,08x.
5. **Nada turvo.** O foco fica no rosto durante a permanência, com pouco desfoque de profundidade. Congele no
   quadro mais nítido. Não pode haver mancha borrada na frente, nem resto do set anterior diante da câmera.
6. **Nenhuma borda de vídeo.** Não entra retângulo, fundo borrado, faixa escura ou tarja. Todo set preenche o
   quadro, pela extensão da placa ou por zoom. Margem à mostra num giro de câmera é defeito.
7. **Parallax em todos os planos.** Pessoa recortada à frente, fundo limpo em fatias de profundidade atrás. As
   camadas são planas, nunca uma malha deformada, porque malha deforma rosto.
8. **Qualidade sem cara de IA.** Use Real-ESRGAN *misturado* ao original (~55%) e denoise temporal leve. Imagem
   ruim é trocada por outra melhor, não salva por filtro. Letreiros de marca no fundo ficam borrados.

**Câmera e ritmo**

9. **A câmera ENTRA na cena** (empurra, gira em volta das pessoas e atravessa para o set seguinte, que já está
   atrás) em vez do corte lateral. Corte seco só onde faz sentido, como uma sequência de rostos.
10. **A travessia passa por trás do ombro, do cabelo ou da mão, nunca pelo rosto.** Ela é rápida, de até ~3 quadros
    ou coberta por um clarão de 2 quadros, e nunca mostra quadro vazio.
11. **A câmera nunca para 100%.** Sempre há movimento lento na permanência (empurrão de 3–5%, giro leve) e trepidação
    de janela.
12. **Cada cena precisa ser legível:** de 1,1 a 1,6 s. Abaixo de ~1,1 s ninguém entende quem é. O plano de abertura
    e o final podem ser mais longos.
13. **O filme se ajusta à música.** O tema fica reconhecível do começo ao fim e termina no fim real, no acorde
    final. Não há loop audível. Os cortes caem nas batidas (contratempo só quando aperta). O título entra num tempo
    forte e fecha no acorde final. Se não couber, corte sets; não corte a música.

**Cor, letra e detalhes**

14. **Cor de película, não filtro.** Use um negativo simulado copiado em filme de cópia (LUT assada), com pretos
    esmagados, altas luzes amarelo-esverdeadas e médios laranja-avermelhados. Halação vai antes da LUT; vinheta,
    trepidação e grão vão por último. Rejeitados: "cara de filtro de Instagram" e "cara de IA".
15. **Case a cor dos sets lado a lado.** Parede branca fria ganha balanço quente *antes* da LUT, médios um pouco
    mais claros e pretos mais densos. Brancos diferentes na mesma parede denunciam a montagem.
16. **Letreiro próprio que reconstrói o conceito do logo de referência, sem copiar o arquivo da fonte.**
    - Linhas com hierarquia (média, menor recuada, ENORME), encaixadas com entrelinha negativa.
    - Traço modulado.
    - Branco limpo levemente quente, composto *depois* da LUT, com borda escura fina e suave e halo leve.
    - Ocupa ~70–80% da largura.
    - Sem extrusão grossa e sem dourado.
    - A mesma letra vale para o título, os nomes e os créditos.
17. **Polaroids são detalhe, não mosaico.**
    - A principal é nítida e clara.
    - As secundárias são maiores na tela, ficam mais atrás em profundidade, com −0,5 EV e desfoque leve.
    - As secundárias caem em cascata, girando suave.
    - Nenhuma tampa rosto.
    - Foto solta ou de baixa qualidade vira Polaroid em vez de set de tela cheia.
18. **Luz pontual forte** (faísca, vela, luz de Natal) ganha halação própria, porque a da pós corta acima de 1. Use
    −0,5 a −0,6 EV antes da LUT para não estourar.
19. **A entrada 3D tem a mesma cor do filme.** A sala fica escura, sem parede lavada. A tela mostra o filme *sem*
    pós, para a imagem ser graduada uma vez só. A placa usa a letra do título.

**Processo**

20. **O que foi aprovado fica travado.** Guarde a lista no brief. "O resto mantenha como está" vale ao pé da letra:
    cada rodada muda só o que foi pedido, e a folha prova que o resto ficou igual.
21. **Toda rodada passa pela folha de quadros antes de chegar ao dono.** Use um quadro a cada 0,25 s, aberto e
    olhado. Sobre ritmo, não afirme nada sem o áudio dentro do arquivo: ffprobe mostra se há trilha.
22. **Um render pesado por vez na GPU.** Dois renders dividindo a placa estouram a memória (Cycles + Real-ESRGAN ou
    BiRefNet ao mesmo tempo).
23. **Material pessoal e música com direitos são de uso privado.** Ver "Privacidade e direitos".

## Fluxo em etapas

| # | Etapa | Sai dela | Ferramenta |
|---|---|---|---|
| 1 | **Estudo da referência** | Tabela de cortes com tempo, duração por plano, cor (3 famílias), título (entrada, tempo, saída), o que é marca deles e não se copia | skill `assistir` (no PC para YouTube/TikTok), `folha.py contato` |
| 2 | **Curadoria de takes** | Lista T0…Tn com arquivo, trecho (de–até), quadro mais nítido, por que tem *conexão*, trechos proibidos | `folha.py contato` em cada vídeo bruto; o dono aprova a lista |
| 3 | **Camadas** | Por take: placa limpa estendida, profundidade, pessoa RGBA por quadro, folha `conferir.jpg` | PC: [receita-parallax.md](referencias/receita-parallax.md), `camadas.py` |
| 4 | **Música e ritmo** | Grade de batidas no tempo do filme, cortes encaixados, título no tempo forte | `ritmo.py batidas` → `ritmo.py encaixar` ([receita-ritmo.md](referencias/receita-ritmo.md)) |
| 5 | **Câmera** | Chaves por set (visita: chega, empurra girando, atravessa pelo ombro), sem parada | `camera.py` (`visita`, `verificar`) |
| 6 | **Cor** | LUT assada uma vez, balanço por set, cadeia de pós | [receita-cor.md](referencias/receita-cor.md), `cor.py` |
| 7 | **Letreiro** | Fonte própria (ou livre), diagramação com hierarquia, folha "referência / nossa / no quadro final" | [receita-letreiro.md](referencias/receita-letreiro.md), `letreiro.py` |
| 8 | **Polaroids** | Principal + secundárias com entrada em cascata, conferidas contra os rostos | [receita-polaroids.md](referencias/receita-polaroids.md), `polaroid.py` |
| 9 | **Entrada 3D** | Cena no Blender (Cycles), objeto vindo de longe, câmera atravessando a tela, emenda com borrão radial | PC, `blender -b -P cena.py` (abaixo) |
| 10 | **Montagem** | Entrada 3D graduada com a mesma pós + abertura + música (ganho, entrada exata) + sons da entrada por baixo | ffmpeg (abaixo) |
| 11 | **Folhas de conferência** | Contato a 0,25 s, momentos (cortes, título, emenda), comparações antes/depois | `folha.py` |
| 12 | **Rodada com o dono** | Vídeo + folha + lista curta do que mudou; o retorno dele entra no brief (aprovado, rejeitado, travado) | brief do projeto |

### 1. Estudo da referência

Baixe e analise no PC (o IP de casa passa onde a nuvem é bloqueada). Detecte os cortes
(`ffmpeg -vf "select='gt(scene,0.3)',showinfo"`), meça a duração de cada plano e abra os quadros. Escreva o estudo
em 15–25 linhas: o que se vê, a cor, o movimento, o título, o ritmo e o que será nosso. Apague o vídeo baixado e
guarde só a análise.

### 2. Curadoria de takes

- Assista a todo o material bruto pelas folhas, nunca por amostra.
- Para cada take candidato, anote: o trecho exato; o quadro mais nítido (o de maior variância do Laplaciano no rosto);
  a conexão que ele mostra; os problemas (borrado, rosto cortado, marca, lente grande-angular que deforma).
- Marque trechos e fotos proibidos (beijo, intimidade, gente de fora) e não os use.
- A ordem conta uma história curta, por exemplo: pessoa A → pessoa B → os dois → olhares → título.

### 3–8. Ver as receitas

Os detalhes técnicos de cada etapa estão nas referências. Use os scripts em `scripts/`; todos recebem argumentos,
devolvem JSON e rodam com numpy (OpenCV e Pillow aceleram ou desenham).

```bash
S=.claude/skills/abertura-cinematografica/scripts
python3 $S/ritmo.py batidas --audio tema.wav --entrada 3.73 > batidas.json
python3 $S/ritmo.py encaixar --batidas batidas.json --cenas cenas.json --fim 16.83
python3 $S/camera.py verificar --json cena.json
python3 $S/polaroid.py plano --json polaroids.json
python3 $S/cor.py aplicar --entrada quadro.png --cube pelicula.cube --saida quadro-cor.png
python3 $S/letreiro.py diagramar --fonte minha.ttf --linhas "linha um|linha dois|linha tres" --saida letreiro.png
python3 $S/folha.py contato --video filme.mp4 --saida folhas/
```

### 9. Entrada 3D (Blender, no PC)

- **Cena:** escrita em Python (`blender -b --factory-startup -P cena.py`) e salva em `.blend`. O render vai em outro
  script (`blender -b cena.blend -P render.py -- 1-150 100 saida/####`), que liga OptiX e renderiza por faixa de
  quadros, para retomar se cair.
- **Câmera e objeto:** o objeto vem de longe (~3 s), liga (~0,4 s) e a câmera empurra até atravessar a tela (~1,2 s).
  Usa DOF com alvo na tela e f-stop animado, desfoque de movimento (obturador 0,5) e lente de 35 mm.
- **Tela:** a textura da tela é a sequência PNG do próprio filme *sem pós*, com emissão, e segura o 1º quadro
  enquanto liga.
- **Luz e cor:** luz quente (2700–3200 K), sala escura, AgX. Use Cycles com amostragem adaptativa (~128 amostras,
  limiar 0,015) e denoiser OptiX.
- **Placa:** o texto na letra do título vem como curva com extrusão mínima. O contorno escuro é uma cópia com offset,
  atrás.
- **Pós:** os quadros da TV passam pela mesma cadeia de cor do filme, com −0,25 EV e menos magenta, para casar.
- **Emenda:** no último quadro da TV vai um empurrão em Z com borrão radial. Os 3–4 primeiros quadros da abertura
  recebem o mesmo borrão, decaindo (0,05 → 0,006), e o corte é seco.

### 10. Montagem (ffmpeg)

- **Áudio:** o tema entra inteiro com `adelay` no segundo exato em que a 1ª batida cai no empurrão para a tela.
  - Use `afade` de 20 ms na entrada e `apad` até o fim.
  - Os sons da entrada 3D (clique e chiado) tocam altos antes do tema e a ~0,3 depois.
  - Termine com `alimiter`.
  - Confira o volume (LUFS): o arquivo baixado costuma vir baixo, com ganho de +6 a +8 dB.
- **Vídeo:** codifique com `libx264 -preset slow -crf 15 -tune grain`, ou NVENC no PC.
  - Use `-pix_fmt yuv420p`, BT.709 e `-movflags +faststart`.
  - Se o filme vai para o computador, faça também uma versão 16:9.

### 11. Folhas de conferência (obrigatório)

Antes de qualquer rodada:

1. Rode `folha.py contato` com passo de 0,25 s e **abra todas as folhas**.
2. Procure: borda ou margem à mostra; rosto cortado ou ocupando a tela; quadro vazio ou rosto gigante na travessia;
   desfoque na permanência; Polaroid sobre rosto; letreiro ilegível ou encostando; cor diferente entre sets vizinhos.
3. Rode `folha.py momentos` nos cortes, no título e na emenda, e `folha.py comparacao` para antes/depois.
4. Confira o áudio dentro do arquivo: `ffprobe -show_streams` precisa mostrar o stream de áudio.

### 12. Rodadas com o dono

- Mande o vídeo, a folha e no máximo 5 linhas do que mudou.
- Registre no brief do projeto, por rodada: o que ele aprovou (travado), o que rejeitou e o que pediu. A palavra dele
  vai entre aspas.
- A rodada seguinte parte da versão aprovada, nunca de um rascunho anterior.
- Um revisor independente (outro agente) pode ver o filme pela folha, mas não edita o roteiro. Ele devolve uma tabela
  com tempo, o que se vê e a correção (parâmetro e valor).

## Onde roda cada coisa (nuvem × PC)

| Aqui (nuvem do Claude Code) | No PC (`pc_executar`; o que passa de 55 s segue como tarefa, acompanhada por `pc_tarefa`) |
|---|---|
| Roteiro, cena em JSON, `ritmo.py`, `camera.py`, `polaroid.py plano`, folhas, revisão, brief | Download da referência e da música (yt-dlp com IP de casa) |
| Render de rascunho em baixa (540x960, 15 q/s) para conferir câmera e ritmo | Blender/Cycles com OptiX (entrada 3D) |
| Testes dos scripts (`python3 -m unittest discover -s testes`) | Real-ESRGAN (ncnn-vulkan), BiRefNet, Depth Anything V2 (GPU) |
| | LUT assada com o spektrafilm (uma vez por look) |
| | Render final 1080x1920 30 q/s e codificação NVENC |

Na GPU do PC roda **um render pesado por vez**. Enfileire (a tarefa seguinte espera o `pc_tarefa aguardar` da
anterior). O material pessoal fica no PC e no repositório privado do projeto; da nuvem saem só os parâmetros.

## Erros comuns

| Erro | Como aparece | Como evitar |
|---|---|---|
| Borda à mostra | Retângulo, linha reta ou faixa escura quando a câmera gira | Estender a placa (`outpaint` ~20%/12%), `rampa_borda` no alfa, pessoa sumindo aos poucos na borda do quadro original, `cobrir` ≥ 1,05 |
| Close apertado | Rosto toma a tela; lente grande-angular deforma | Zoom ≤ 1,08x; trocar o take; close só de passagem |
| Turvo | Plano inteiro fora de foco; mancha borrada na frente | `foco` = distância real da câmera ao plano das pessoas; `abertura` baixa; fechar a janela do set anterior antes de a câmera chegar |
| Parallax só em alguns planos | Uns sets "vivos" e outros chapados | Camadas em todos os takes (vídeo e foto) |
| Cena curta demais | 0,3–0,5 s: ninguém entende quem é | `ritmo.py encaixar` com `min` 1,1; cortar sets em vez de encurtar todos |
| Câmera parada | Quadro congelado entre empurrões | `camera.py verificar`; empurrão contínuo de 3–5% |
| Travessia pelo rosto | Olho/nariz gigante borrado, quadro vazio | `visita(..., lado, ombro≈0,6)`; ≤ 3 quadros ou clarão |
| Aprovado perdido | Algo travado muda na rodada seguinte | Lista "travado" no brief; diff da cena; folha antes/depois |
| Sem áudio no arquivo | Revisor não consegue conferir o ritmo | `ffprobe` antes de mandar |
| Falta de memória na GPU | Render cai no meio ("out of memory", CUDA/OptiX) | Um render por vez; renderizar por faixas de quadros para retomar |
| Polaroid tampando rosto | Moldura sobre os olhos de alguém | `polaroid.py plano` com as caixas dos rostos |
| Cor diferente entre sets | Parede creme num set e cinza-esverdeada no outro | Balanço por set antes da LUT; mesma exposição para o mesmo vídeo-fonte |
| Letreiro sujo | Extrusão marrom no contorno, linhas se encostando | Letreiro depois da LUT, borda fina, `letreiro.py` com folga mínima |

## Privacidade e direitos

- **Material pessoal ou de cliente** (fotos, vídeos, nomes, falas) fica na máquina do dono e no repositório privado
  do projeto. Nunca entra neste repositório, em PR, issue ou serviço de fora. Exemplos de documentação usam
  "pessoa A", "foto de rua à noite".
- **Música de série ou de artista:** só uso privado (presente, site fechado). Publicar exige licença; sem ela, troque
  por trilha livre ou composta.
- **Logo e fonte da referência:** não copie o arquivo nem o contorno. Reconstrua o *conceito* com fonte livre (OFL) ou
  desenhada no projeto, que também fica no repositório privado se tiver o nome de alguém.
- **Ferramentas:** o spektrafilm é GPLv3, então use só para assar a LUT, sem vendorizar. Real-ESRGAN, BiRefNet e Depth
  Anything V2 Small têm licenças permissivas. Instalar algo novo no PC é decisão do dono.
- **Nada é publicado sem o ok do dono.**
