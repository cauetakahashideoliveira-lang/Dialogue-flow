# Prompt 1: construção (modelo)

Um prompt só, no modelo mais forte disponível, com os assets já na pasta. Ele monta o esqueleto e a história; a
sensação vem nas rodadas de correção ([prompt-correcao.md](prompt-correcao.md)). Escreva em inglês ou em português,
mas numa língua só, e leia o prompt inteiro uma vez antes de enviar, devagar, como a IA vai ler. Cada frase vaga vira
uma correção depois.

## Antes de escrever

- [ ] Ideia em 4 palavras e o objeto-herói definidos.
- [ ] Pasta `assets/` com nomes que dizem o que é (`porta-recorte.png`, `porta-cor.png`, `video-loader.mp4`,
      `loader-ultimo-quadro.png`, `servico-1-gel.png`), sem `IMG_2034.jpg`.
- [ ] Último quadro de cada vídeo salvo como imagem, e a cor exata de onde um vídeo vira site.
- [ ] Referências separadas em "o que pegar" e "o que não pegar".
- [ ] 3 a 4 regras de restrição escritas (cores, fontes, movimento).

## O modelo

```text
ROLE: You are a senior web designer and a GSAP + parallax developer<, and a Three.js / 3D web expert se houver 3D>.

BUILD THE FRONT END — <NOME> — <CONCEITO EM UMA FRASE> — <N> SHORT PAGES — VITE + GSAP (ScrollTrigger) + LENIS<+ THREE.JS>

SCOPE: front end only: the pages, their look and their motion. No backend, no accounts, no database.
<Contato/agendamento termina em: link do WhatsApp com mensagem pronta | formulário que só mostra "enviado" (teste)>.
The most important moment of the site is <o loader virando a home | a porta | o primeiro scroll>: it must feel out of
this world.

RULES (they apply to every section):
1. Colours: <hex 1>, <hex 2>, <hex 3> only. No other colours, no gradients <salvo X>.
2. Type: <fonte de título> for headlines (<caixa alta? tracking?>), <fonte de texto> for text. Two weights only.
3. Motion: one thing moves at a time. Every move launches fast and lands soft: cubic-bezier(0.16, 1, 0.3, 1),
   300–600 ms; nothing moves unless the user causes it, except <o loop X>.
4. The hero object never shrinks to make room for text; the text finds its place around it.
Ask me something if you didn't understand anything. Do not guess.

THE FILES (in /assets, use these exact names):
- <arquivo> — <o que é> — <onde entra e o que acontece com ele>.
- <arquivo> — ...
They are still images and clips; every animation comes from this prompt. <Do not generate any other image.>

THE REFERENCES (in /refs): take the feel, not the colours. The colours come from my files.
- img 1 — <o que eu gosto: a sombra do botão sobre a mão, o contraste, a linha fina>.
- img 2 — <borrow only X>.
<- video-ref.mp4 — use the `assistir` dossier in /refs/video-ref/ to copy its speed curves.>

THE FILM (in the order the visitor feels it):
1. <NOME DA CENA> — <o que se vê, o que entra, de onde, a que velocidade, o que o scroll faz, onde termina>.
   Enter: <...>. Idle: <...>. React: <...>.
2. <NOME> — ... The last frame of <vídeo> is <arquivo>: swap the video for it on that exact frame, then <zoom/cut-out>.
   No hard cut between video and page, ever.
3. ...
N. <A AÇÃO> — the page ends on <Agendar / Comprar / Falar no WhatsApp>. Nothing after it.
Simplifying: <a ideia toda numa linha>.

DON'T: <a falha que não quer, com nome: "not some glitchy 10 fps scroll video", "no stock-photo grid", "no generic
AI fonts">.
TWO VERSIONS: build <o hero> as version A (<scroll-driven>) and version B (<plays on its own>); I will choose.

PHONE: <o que muda abaixo de 768 px: tamanhos, sticky menor, hover vira toque, imagem menor, sem cursor customizado>.
No horizontal overflow at phone width. 100svh, not 100vh.
REDUCED MOTION: no Lenis; loader gone in 200 ms; every scene in its final state; loops stop.
PERFORMANCE: GLB with DRACO; background video under 3 MB with a poster; pixelRatio capped at 2; one renderer and one
canvas for the whole page; only the scene in view runs its loop.

FINISH (check once, then stop):
1. Run npm run build once and fix any errors.
2. Open the site in a browser you can control (Playwright). Capture the hero at t = 0, 400, 1200 and 2200 ms; scroll
   the home top to bottom; test 390, 768 and 1440 px and reduced motion; confirm no console errors.
3. Fix anything visibly broken: overlapping text, a missing or badly cut image, a scene that doesn't animate.
4. Stop and report what you built, what you actually verified and any check you could not run.
Do not loop on polish.

Remember: <TRÊS> <PALAVRAS> <FINAIS>.
```

## Bloco FINISH (verificação com parada)

O bloco acima é o do vídeo "Fable 5.2 High", adaptado. O "check once, then stop" evita o laço infinito de polimento;
o "report what you actually verified" evita o "pronto!" sem prova. A conferência de verdade, antes de mostrar a
alguém, é a etapa 5 da skill, com a skill `revisar-site`.

## Exemplo curto (fictício, para o primeiro teste)

Salão de unhas fictício "VINHO": a porta do estúdio entre nuvens é o loader; o vídeo da porta abrindo termina no
quadro `porta-aberta.png`; trocamos pelo recorte (`porta-recorte.png`) e pela cor do miolo (`porta-cor.png`, #3B010A);
o zoom atravessa a porta e a home está atrás; a modelo recortada fica em camadas com texto passando por trás das mãos
("overlap creates depth"); os 4 serviços são 4 mãos; a página termina em "Agendar" pelo WhatsApp. Três palavras:
"depth, shadow, parallax".
