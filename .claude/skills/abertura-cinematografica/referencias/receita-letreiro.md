# Receita de letreiro: hierarquia de linhas encaixadas

## 1. Medir o conceito, não copiar a fonte

Do logo de referência, meça e escreva (em palavras e números) o que o faz reconhecível. Exemplo de um título de
série em 3 linhas minúsculas:

- **Hierarquia**: linha 1 média, linha 2 menor e recuada, linha 3 ENORME ocupando a largura toda.
- **Encaixe**: entrelinha negativa; cada linha desce até quase encostar na de cima e as ascendentes entram no vão.
- **Desenho**: sans humanista condensada, altura-x alta, peso médio (haste ≈ 0,17 da altura-x), modulação
  grosso-fino (o traço afina na horizontal: ombros, topos e bases das curvas), terminais cortados em diagonal
  ('e', 'c', 'a', 's', 'r'), 'a' de dois andares compacto, 't' de barra curta, 'y' com cauda curva, espaçamento
  apertado.

Com isso, ou se escolhe uma fonte livre parecida (OFL: Encode Sans Semi Condensed, Fira Sans Condensed, Saira Semi
Condensed, Signika, Source Sans 3…), ou se **desenha uma própria**: esqueleto de cada glifo (retas e arcos de
superelipse, expoente ~2,15) varrido por uma "fita" cuja largura depende da direção do traço (vertical = haste,
horizontal ≈ 2/3 da haste), unido com `shapely` e gravado como TrueType com `fontTools` (`FontBuilder`,
`TTGlyphPen`). Uma fonte com o nome de uma pessoa fica no repositório privado do projeto.

## 2. Diagramar

```bash
python3 letreiro.py diagramar --fonte minha.ttf --linhas "linha um|linha dois|linha tres" \
    --escalas 1,0.78,1.72 --recuos 0,auto,0 --folga 0.10 --saida letreiro.png
```

`encaixar` mede as máscaras reais das linhas (não as caixas da fonte): desce cada linha até a folga mínima com a de
cima (dilatada pela folga) e, com recuo `auto`, procura o deslocamento lateral que deixa o encaixe mais apertado.

## 3. No filme

- Branco limpo, **levemente quente** ([1,0, 0,975, 0,93]), nunca cinza; composto **depois da LUT**
  (`cor.compor_letreiro`).
- **Borda escura fina e suave** (~2 px a 1080, 65% de opacidade) + **halo** quente leve (~8%). A borda é o que faz
  ler sobre qualquer fundo.
- **~70–80% da largura do quadro** (`letreiro.largura_no_quadro`), no terço de baixo, sobre área calma.
- Entra deslizando, linha a linha com atraso, com rastro de movimento (motion blur), e pousa no tempo forte.
- Posicionado no cenário 3D, move-se com a câmera, espessura mínima. **Sem extrusão grossa, sem metal/dourado.**
- A mesma letra no título, nos nomes do elenco, nos créditos e na placa da entrada 3D.
- Crédito ("criado por …") menor, logo abaixo do título, alinhado; nunca solto num canto.

## 4. Folha obrigatória

Três colunas: **referência | nossa | sobre o quadro final** (`folha.py comparacao`). O dono aprova a letra por essa
folha, não pelo filme.
