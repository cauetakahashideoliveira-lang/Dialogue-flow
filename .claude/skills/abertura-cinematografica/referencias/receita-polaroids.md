# Receita de Polaroids 3D

Fotos soltas, de baixa resolução ou com enquadramento ruim entram como **fotinhos instantâneas no cenário 3D**, não
como set de tela cheia. São detalhe: preenchem o visual e dão textura, nunca viram mosaico.

## 1. A textura (`polaroid.textura`)

- Imagem **quadrada** (recorte com centro e zoom escolhidos para o rosto), 600 px.
- Papel **branco-quente** ([0,93, 0,91, 0,86]) com ruído leve, margens 34/34/34 e **base larga** (150): a assinatura
  da instantânea. Filete de sombra fino em volta da janela.
- Vinheta leve de lente barata e um **brilho de verniz** diagonal.
- Luz pontual forte (faísca, vela, luz de Natal): `realce` ~0,7 acende só o quase branco, com halação quente em dois
  raios; a foto toda leva −0,5 a −0,6 EV antes para não estourar.
- Sombra: um plano escuro borrado logo atrás, deslocado para baixo e para o lado.

## 2. Principal × secundárias (`polaroid.planejar`)

| | Principal | Secundárias |
|---|---|---|
| Brilho | Exposição própria, clara | −0,5 EV (`escurecer`) |
| Nitidez | Sem desfoque | Desfoque leve (~1,6 px na textura de 600) |
| Profundidade | À frente | +0,7 para trás no eixo da câmera (parallax mais lento) |
| Tamanho na tela | O que o set pede | ~1,25–1,30x maiores que o primeiro esboço (atrás, elas "encolhem" pela perspectiva) |
| Entrada | Entra pelo lado, sem passar sobre o rosto | Cascata: 0,12 s entre elas, 0,62 s cada, giro ~55° alternando o lado, inclinação ~22°, assentam com ease out4 |

O aprovado foi literalmente "um pouco maiores e atrás, sem roubar o brilho da principal, e focar no movimento delas".

## 3. Posição

- Nos **cantos** dos sets, longe dos rostos. Passe as caixas dos rostos (frações da tela) para `planejar`: qualquer
  sobreposição acima de 2% vira aviso.
- A moldura precisa ser lida: não deixe sair mais que ~5% da tela.
- Elas se acumulam ao longo de 2–3 sets (a câmera passa por elas) em vez de aparecerem todas juntas.
- Polaroid de apresentação ("elenco"): a foto inteira na moldura, com o nome na letra do título; o set atrás continua
  como cenário com parallax, sem repetir a mesma imagem colada.

## 4. Conferir

Folha só das Polaroids (`folha.py momentos` nos instantes em que cada uma assenta) + folha das texturas lado a lado
(principal e secundárias): a principal tem que ser claramente a mais clara e nítida.
