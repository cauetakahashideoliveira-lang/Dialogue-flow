# Esteira de assets: imagens e vídeos antes do código

"Faça as imagens primeiro, depois construa o site em volta delas." O Claude Code constrói em cima do que está na
pasta; o que dá o "efeito caro" são os assets coerentes entre si.

## 1. Referências

- Junte de 3 a 6 imagens ou sites (Pinterest, Awwwards, sites que admiramos) e escreva, para cada uma, **o que você
  gosta nela** (a sombra, o contraste, a fonte, a linha fina) e **o que não pegar** (as cores, a marca, o assunto).
- Referência nunca é cópia: marca, logo, texto e fotos de terceiros não entram no site.
- Vídeo de referência (curva de velocidade, transição): rode a skill `assistir` nele e anexe o dossiê ao prompt.

## 2. Imagens

- **Trave a identidade primeiro** (rosto, produto, prédio). Depois **uma mudança por geração**: cor da unha, depois o
  zoom de corpo inteiro, depois o casaco. Pedido grande demais troca o rosto.
- **Mesmo sufixo de estilo em todas** (luz, câmera, fundo): ex. "centered, 85mm, soft side light, same background".
  Sem isso, a troca de uma cena para a outra quebra.
- **Pares e séries do mesmo enquadramento:** a casa pronta e o morro vazio ("remove the house"), dia e noite, 4 vistas
  do produto (frente, lados e costas) para virar modelo 3D sem "adivinhar as costas".
- **Recortes de frente, fundo removido** para tudo que se mexe: um recorte limpo vira cem momentos (desliza, gira,
  projeta sombra). Recorte com buraco ("cutout") pode ficar atrás e na frente de outras camadas: daí vem a profundidade.
- **Imagem sem letras:** a IA de vídeo e de imagem erra texto. O site escreve as palavras por cima.
- **Ambientação que pertence ao cômodo:** 4 objetos que estariam mesmo naquela mesa às 7 da manhã, não 10.
  Decoração que "não mora ali" é o jeito mais rápido de parecer barato.

## 3. Vídeos

- **Primeiro e último quadro definidos** (image-to-video com os dois quadros): "the last frames must be image 2,
  pixel faithful, completely static".
- **Fim de um vídeo = começo do próximo**, para a rolagem nunca cortar.
- **Gere barato e depois aumente:** 480p para escolher e upscale só do escolhido.
- **Vídeo que segue o cursor:** escolha uma direção antes de gerar (ex.: da esquerda para a direita, no sentido da
  leitura).
- **O truque da porta:** o último quadro do vídeo vira duas camadas: o recorte (só o miolo da porta removido) e a cor
  exata do miolo (pergunte ao Claude qual é o hex a partir de uma captura). Na troca ninguém vê; o zoom atravessa o
  buraco e o site já está atrás.
- Vídeo ligado à rolagem: `ffmpeg -i in.mp4 -g 1 -crf 20 -an out.mp4` (keyframe em todo quadro), e o tempo segue a
  rolagem com suavização `t += (progress * duration - t) * 0.1`.

## 4. 3D

- Produto real: 4 vistas → modelo 3D (ele usa o Tripo; há outros) → GLB com DRACO.
- Antes de animar um GLB: "Load the GLB, go through every part and print its name, its center and its size."
- Peças separadas para vista explodida: segmentação por partes ou cada peça gerada com nome próprio.

## 5. Ferramentas e custo

Ele usa o Higgsfield (Nano Banana Pro, GPT Image, Seedance, Kling) ligado ao Claude por MCP, com créditos pagos. Para
nós: usar ferramenta paga, assinar plano ou ligar MCP novo é decisão do Cauê. Sem gerador, os assets vêm de fotos do
cliente (com direito de uso), de banco licenciado ou do gerador que já tivermos. Registre de onde veio cada asset de
site de cliente.

## 6. Nomes e pasta

```
assets/
  porta-fechada.png  porta-aberta.png  porta-recorte.png  porta-cor.png
  video-porta.mp4  video-hero-a.mp4  hero-ultimo-quadro.png
  servico-1-alongamento.png  servico-2-gel.png …
refs/
  img-1-botao-sombra.png  img-2-paleta.png  video-ref/ (dossiê do assistir)
```
