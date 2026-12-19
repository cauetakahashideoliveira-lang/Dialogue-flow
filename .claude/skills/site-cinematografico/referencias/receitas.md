# Receitas: direção de arte e técnica com valores

Tirado das legendas e dos vídeos do @webloved ([estudo](estudo-weblove.md)). Cole o trecho que servir no prompt; os
números são ponto de partida, não lei.

## 1. Direção de arte (o que decide a qualidade)

| Em vez de (prompt ruim) | Escreva (prompt bom) |
|---|---|
| "make it look premium and modern with nice animations" | "two colors only, one typeface at two weights, every motion under 400ms, nothing moves unless the user causes it" |
| "dark elegant site, moody, premium" | "One light source, upper left. Everything falls away from it. No pure white anywhere; the lightest value is a pale green grey. The page gets darker as you scroll, never lighter." |
| "3D product site, let the user rotate the model" | "The object sits in a physical space, lit from one side. The camera moves through the room as you scroll; the object never spins. Scroll is a walk. Drag is a toy." |
| "guitar shop, warm and rustic, showcase the instruments" | "One guitar stays pinned in the center for the entire scroll. The page moves behind it. Only at the end do the other two appear." |
| "modern restaurant, warm colors, appetizing photos" | "The entire site is built on a red and white checkered tablecloth, in perspective. Menu items are printed cards lying ON the cloth. Cutlery frames the page." |
| "coffee shop with drinks in a nice grid" | "Each drink gets the entire screen. Numbered 01 of 05 like pages. Same layout every time; only the color and the drink change." |
| "luxury jet site, show the fleet" | "The only image on the homepage is the view through the window. The visitor is already seated. Copy speaks from inside the cabin." |
| "hero with the project name and a photo of the building" | "The wordmark is the window. The building render fills the letterforms. No subheading longer than eight words." |
| "particle effects for each section" | "One particle system for the entire site. It never resets. Each section only reshapes it. The last shape becomes the contact form." |
| botões "Order now / Learn more" | botões com a voz da marca ("ORDER COLD", "CHOOSE YOUR FIGHTER"): voz antes do layout |

Outras regras dele:

- Escreva 3 regras no topo do prompt, antes de qualquer seção: uma cor, uma fonte de título, uma coisa se mexe por vez.
  "Two colors on black looks intentional. Five looks like a template."
- Escreva as 4 objeções do comprador em ordem de medo: são os títulos das seções.
- Escreva numa palavra o que é cada seção antes do prompt.
- Todo objeto que se mexe ganha 3 linhas no prompt: **enter, idle, react**.
- Composição: título em cima à esquerda, texto embaixo à direita, assunto no meio (a diagonal faz o olho andar). Ou
  uma cor chapada, figura no terço direito, terço esquerdo vazio com a tipografia.
- Tipografia gigante e produto só funcionam no mesmo plano ótico (o produto entre as letras); empilhados viram banner.
- Pergunte "onde a funcionalidade termina": agendamento de salão termina no WhatsApp, sem conta nem sistema.
- Ordem "Feeling first, proof second, machine third" (primeiro a sensação, depois a prova, a máquina por último).
- Invariantes primeiro: liste o que é idêntico em todos os estados (grade, tamanhos, posição do herói, crossfade de
  600 ms) e só depois a tabela do que muda (arte de fundo, cor de destaque, título).
- Antes do código: "list the 6 ways a <drag-to-rotate viewer> usually breaks in the browser; then write the code so
  none can happen, and mark which line kills which one".

## 2. Rolagem e movimento

- Seção de 300–400vh com quadro `position: sticky`; progresso `p` de 0 a 1; capítulos de 25%.
- GSAP: `gsap.registerPlugin(ScrollTrigger)`; `scrollTrigger: { trigger, start: 'top top', end: '+=2000', scrub: 1 }`.
- Lenis: `new Lenis({ lerp: 0.1 })`, `lenis.on('scroll', ScrollTrigger.update)`, `gsap.ticker.add(t => lenis.raf(t*1000))`.
- Suavização: `current += (target - current) * 0.08` (0.05 lento, 0.15 interface); independente de fps:
  `1 - Math.pow(0.001, delta)`; pare quando a diferença < 0.0001.
- Easing: `cubic-bezier(0.16,1,0.3,1)` (saída rápida, pouso suave); `(0.65,0,0.35,1)` (desenho de traço);
  `(0.34,1.56,0.64,1)` (com mola). Durações 150/300/400/600 ms; 0.6–1.2 s para o "premium".
- Causa e efeito: um movimento dispara o próximo (o giro do objeto "liga" o título).
- Texto: SplitType ou Splitting.js por letra ou palavra, stagger de 0.03 s a 100 ms; nada "aparece", tudo "sobe".
- Traço que se desenha: `stroke-dasharray = stroke-dashoffset = path.getTotalLength()`, animar até 0 em 1.2 s.
- Objeto em caminho 2D: CSS `offset-path: path(...)`, `offset-rotate: auto`, `offset-distance` pelo ScrollTrigger.

## 3. Profundidade sem 3D

- Camadas de PNG recortado em velocidades 0.2 / 0.5 / 0.8 / 1 / 1.6; neblina com 3–4 camadas, a da frente mais rápida.
- Objeto entre as letras: h1 em z1, objeto em z2, h1 duplicado em z3 com `clip-path: inset(0 0 0 62%)` (só as letras
  da frente); h1 `clamp(6rem, 26vw, 22rem)`, peso 700–800, `letter-spacing -0.03em`.
- Livro ou caixa "3D" em CSS: `perspective: 1200px` no pai; `rotateY(-22deg) rotateX(6deg) rotateZ(-8deg)`; lombada
  em pseudo-elemento com `translateZ(-14px)`; `filter: drop-shadow(0 30px 25px rgba(0,0,0,.25))`.
- Sombra que cai sobre algo (botão sobre a foto, objeto sobre o texto) dá a sensação de "flutuar na frente".
- Duotone: imagem em `grayscale(1) contrast(1.1)`, `::before` com a cor e `mix-blend-mode: lighten`, `::after` com o
  papel e `multiply`, `isolation: isolate` no pai.
- Grão: SVG `feTurbulence` `baseFrequency 0.8`, opacidade 0.04, em camada fixa.

## 4. 3D (Three.js)

- "Fotografado": HDRI como `scene.environment` (ou `pmrem.fromScene(new RoomEnvironment())`), sem luz ambiente;
  chão `ShadowMaterial({ opacity: 0.2 })` com `receiveShadow`; `directionalLight.shadow.radius = 8`;
  `renderer.toneMapping = ACESFilmicToneMapping`, `toneMappingExposure ≈ 1.1`; `setPixelRatio(Math.min(devicePixelRatio, 2))`.
- Metal: `metalness 1, roughness 0.2` + env map (sem env map o cromo fica preto). Vidro: `MeshPhysicalMaterial({
  transmission: 1, thickness: 0.6, ior: 1.5, roughness: 0.05 })`.
- Um renderizador e um canvas fixo atrás do HTML; cenas entram e saem; só a cena visível roda o loop; ao sair,
  `dispose()` de geometria, material e textura.
- Câmera em trilho: `CatmullRomCurve3` pelos pontos; `camera.position = path.getPointAt(p)`;
  `lookAt(look.getPointAt(Math.min(p + 0.02, 1)))`; sem orbit controls.
- Partículas: `THREE.Points` com 30–60 mil pontos; `MeshSurfaceSampler` sobre o GLB (sem adicionar a malha);
  `PointsMaterial({ size: 0.02, sizeAttenuation: true, transparent: true, blending: AdditiveBlending, depthWrite: false })`;
  respiração `sin(uTime + position.x * 4.0) * 0.02`; fade de profundidade `smoothstep(12.0, 2.0, vDepth)`.
- Repetição barata: `InstancedMesh` (80 elos de corrente numa draw call).
- Rótulo HTML preso a um ponto 3D: `v = obj.getWorldPosition().project(camera)`; `x = (v.x + 1) / 2 * width`,
  `y = (1 - v.y) / 2 * height`; esconder se `v.z > 1`.
- Peso: GLB com DRACO (40 MB → 3 MB), texturas KTX2; bloom só com threshold 0.85–0.9.

## 5. Vídeo e carregamento

- Fundo: `autoplay muted loop playsinline preload="none" poster`, WebM VP9 antes do MP4 H.264, < 3 MB por 10 s,
  24 fps, sem áudio; no celular, só o pôster.
- Loader com progresso real (carregados / total × 100), que vira a home (nunca some com fade sem motivo).
- Sempre um botão de pular em intro, jogo e desenho.

## 6. Celular e acessibilidade (todo site)

- `100svh`; `font-size: clamp(...)`; sticky de 150vh vira 120vh; objeto no terço do meio; hover vira toque;
  filtro SVG pesado vira imagem WebP abaixo de 768 px; `srcset` de 800w.
- `prefers-reduced-motion`: sem Lenis, cenas no estado final, loops parados.
- `touch-action: pan-y` onde há arrasto; dropdown com `aria-expanded`, clique (não hover) e Esc.
- Contraste conferido no quadro mais claro do vídeo de fundo.
