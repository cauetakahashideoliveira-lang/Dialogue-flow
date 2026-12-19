# Estudo do canal @webloved ("WebLove"): como ele faz sites cinematográficos com o Claude

Feito em 17/12/2026 com a skill `assistir`: 249 vídeos do TikTok @webloved (17/04 a 16/12/2026), cada um com
transcrição, quadros, mosaicos, OCR e legenda, lidos por 10 agentes, 25 vídeos cada; mais os 4 vídeos longos do
YouTube "WebLove", que mostram a construção inteira, e as páginas públicas (Skool). Uso privado de conteúdo público:
os vídeos baixados foram apagados e nada foi contatado (nem e-mail, nem DM, nem inscrição).

Legenda das marcas: **[visto]** = na tela ou no áudio; **[legenda]** = escrito por ele; **[inferência]** = conclusão nossa.

## 1. Quem é e o que vende

- **Perfil:** TikTok @webloved, YouTube "WebLove" (4 vídeos longos, a partir de 11/2026), comunidade paga no Skool
  "WebLove": US$ 20/mês (Academy), US$ 40 (Premium) e US$ 75 (VIP, com código-fonte), cerca de
  200 membros e nota 4,4 em 7 avaliações (página pública lida em 17/12/2026). Contato público para quem quer
  contratar um site: o e-mail da bio ("I only take 2 to 3 client projects at a time"). Não achamos Instagram, X ou
  portfólio próprio.
- **Números:** 249 vídeos, 4.581 s no total (mediana de 16 s), 56 milhões de visualizações, mediana de 26,8 mil por
  vídeo. Picos: abril e maio (8,6 mi e 15,1 mi) e novembro (9,3 mi).
- **Funil [legenda]:** vídeo curto → "Academy in bio" → Skool. Ao longo do tempo também: "Prompt in bio" (abril),
  "Comment WEBLOVE / NEXT LEVEL / MANGA / BUILD" (palavra no comentário para receber o prompt), "DM me PROMPT" com
  desconto de afiliado do Higgsfield, "Book a call", e-mail para quem quer contratar, concurso "Count the WEBLOVE"
  com acesso vitalício de prêmio, "Type 🚪 in the comments and we will contact you" (captação de cliente por nicho) e
  "Exposure" para alunos (reposta o site do aluno marcado).
- **Patrocínios [legenda]:** Lovable (#lovablepartner, #lovableugcpartner: 6+ vídeos "1 shot with Lovable",
  todos com pouco alcance: 4 a 51 mil), Higgsfield (#HiggsfieldCreator, afiliado) e o app Dola (um vídeo).

## 2. A fórmula dos vídeos curtos [visto]

- **Plano único:** celular fixo filmando um notebook numa mesa branca brilhante, num quarto escuro; a tela se reflete
  na mesa, como foto de produto; a mão rola a página pelo touchpad. Sem rosto e sem voz: só música da moda ("Let him
  cook", "You can ask the flowers"). Dura de 6 a 37 s, quase sem cortes.
- **Texto fixo no topo** com o logo da ferramenta: "Can you believe Claude did this ?", "Me and Claude at 6:99 AM",
  "POV : 3.500 $ budget", "Client paid 10k", "Claude can't do this 😟", "Client: I need it by 10 AM / Me at 9:99 AM",
  "Without CSS 😴 / With CSS 🔥".
- **Legenda em molde:** "How I build with Claude 👇 Academy in bio 🔗" → gancho de uma linha ("That X is Y", "The
  trick: …") → 3 a 10 passos técnicos com valores exatos, ou o formato "The substitution, free: prompt ruim × prompt
  bom" → "Full prompt goes in the Academy soon" → "Save this if you want a [nicho] site that makes [público] feel…" →
  4 ou 5 hashtags.
- **O que mais viraliza:** marca ou produto concreto e visual forte no primeiro segundo (objeto 3D, foto recortada,
  cor chapada), nicho "caro" (imóvel, luxo, produto de consumo), gancho de dinheiro ou status e uma única ideia
  inusitada. Exemplos: agência apresentada como embalagens de supermercado (2,1 mi), 3D "fotografado" (3,6 mi),
  imóvel com seletor de andar na foto da torre (1,1 mi). Tutorial técnico denso e vídeo de patrocínio vão mal.
- **Fases do canal:** abril (memes "Without CSS" e "Client: 10 AM", projetos que parecem exportados do Google AI
  Studio e abertos no VS Code); maio (tutoriais numerados, "Prompt/Academy in bio"); junho a agosto ("That X is…",
  substituições de prompt, "GPT-6 Astra", "Claude F5" = Fable 5); setembro e outubro (Lovable, e-mail, "Book a call");
  novembro e dezembro (Higgsfield, "Client paid", tutoriais no YouTube, Academy com prompt library).

## 3. Cuidado com o que é encenação [inferência, com o que sustenta]

- **Vários sites mostrados são sites reais e premiados de outros estúdios** (Lusion/Oryzo, Igloo, Anime.js,
  StringTune, Unseen Studio, Cartier/Watches & Wonders, Ducati, DeSo, Dragonfly…), com textos, logos e até avisos
  legais das marcas originais; um mostra a URL do site real na barra de status. A legenda de maio diz o método:
  "Give Claude a reference URL to reverse engineer the style". Ou seja, uma parte do feed é "recriação" ou é o site
  original filmado e atribuído ao Claude.
- **"Without CSS" é truque de edição:** o cursor está dentro do `href` do `style.css` quebrado; não é um "antes" real.
- **"Client paid 10k" e "3.500 $ budget" são texto de gancho;** nada no material comprova.
- **Legenda e vídeo nem sempre batem** (legenda de equalizador sobre site de olhos; hashtag literal `#[tool tag]` de
  modelo esquecido; o mesmo site postado com "Can you believe Claude did this" e com "Claude can't do this").
- **A ferramenta citada muda** (Claude, GPT-6 Astra, Lovable, Cursor visível na tela, Copilot no VS Code, Google AI
  Studio). O que é dele de verdade aparece nos vídeos longos do YouTube, feitos no Claude Code (Opus 5/5.5 e Fable 5).
- Conclusão para nós: **o método vale; o marketing dele não se copia.** Não fazemos recriação de site de terceiro nem
  prometemos número que não é nosso.

## 4. O método de verdade (vídeos longos do YouTube + prompts lidos na tela)

### 4.1 Os 4 vídeos longos [visto]

| Vídeo | Site | Ferramentas que ele lista | O que ensina |
|---|---|---|---|
| "I Built a $10K Website With Claude Code in 2 Prompts" (11:53) | Bordeaux Nail Studio: abre com uma porta entre nuvens; você atravessa e já está no site | Pinterest (referências); Higgsfield Nano Banana Pro (modelo: pose de uma imagem, rosto de outra, "uma mudança por geração"); Higgsfield Video (Seedance 2, Kling 3.0: o loader); Claude + Higgsfield MCP (recorte da porta, cor exata); Claude Code Opus 5 (prompt 1) e Fable 5 (prompt 2); GSAP | O truque da porta, os 2 prompts e as **18 regras** |
| "Fable 5 Built This Website in 2 Prompts" (6:47) | Construtora: planta na mesa → mergulho num campo vazio → casa pronta → cidade que segue o cursor | Pinterest; Nano Banana Pro ("build me the house on the hill", depois "remove the house"); Seedance 2.0 com primeiro e último quadro ("9 s a 480p = 27 créditos, depois upscale"); GPT Image 2 (skyline em fundo branco); Prompt Library (modelo "Split-Screen Counter Scroll") | Quadros que se encaixam; "a primeira página decide se ficam"; prompt 1 = história, prompt 2 = capturas; gosto = cortar |
| "I Built a $10K Website With Claude" (6:27) | Loja de violões: o mesmo violão atravessa o site inteiro | Referências de "sensação"; recortes de frente, fundo removido; Higgsfield (versão sunburst) | Prompt como filme; papel ("senior web designer, GSAP + parallax dev"); causa e efeito no movimento; rodadas de correção |
| "Claude Code Built This 3D Website for a Brand That Doesn't Exist" (4:41) | Marca de lip tint fictícia: tubos 3D, etiqueta com física no loader, sacola no fim | Claude Code Opus 5.5; Higgsfield MCP (4 vistas + 3 cores = 16 imagens de uma foto); Tripo (modelo 3D das 4 vistas); a "watch skill" (o Claude assiste a um vídeo de referência); Lenis | 3 rodadas: construir, "diga o que está errado", "a sensação"; "sempre confira no celular" |

[inferência] A descrição de um dos vídeos começa com uma instrução esquecida para um agente de navegador preencher
o formulário de upload do YouTube ("Never press Publish… stop on the Visibility step"). Ou seja, ele também usa agente
para publicar.

### 4.2 As 18 regras (tela "18 rules, one screen", vídeo da porta) [visto]

1. Collect before you design. 2. One change per generation. 3. Point at pictures, never paragraphs.
4. Lock the identity first. 5. Explain what's going to happen. 6. Give it permission to ask.
7. Ask for two versions. 8. Name the failure you don't want. 9. Name your files.
10. Explain it fully, then in one line. 11. Don't economise on the architect. 12. Take the feel, not the colours.
13. End on the three words it must remember. 14. Corrections run on evidence. 15. Cutting is the design.
16. Overlap creates depth. 17. End the page on the action. 18. You guard the palette.

### 4.3 A anatomia do prompt de construção (lido na tela do app Claude, vídeos de novembro) [visto]

```
BUILD THE FRONT END — <NOME> — <CONCEITO EM UMA FRASE> — <N> SHORT PAGES — GSAP + LENIS + HIGGSFIELD CUT-OUTS
FRONT END ONLY: <n> short pages, their look and their motion. No backend, no tests, no long verification loops.
Build it in one go and finish. <O momento mais importante> must feel out of this world.
THE PICTURES: you will receive <n> pictures. They are the visual target. They are still images, so every animation
comes from this prompt. Never copy their names, words, numbers, logos or exact subjects.
- PICTURE A (the main one) — <descrição>. This is the base of the whole site.
- PICTURE B — <...>. Borrow only <uma coisa>.
<cenas com nome: FIRST LIGHT, STARFALL, CLIMAX (BUILD / HIT / AFTERGLOW), RELEASE…>
<celular: medidas, o que muda, "No horizontal overflow at phone width">
REDUCED MOTION (short) — No Lenis. Loader disappears in 200 ms. Every scene appears in its final state. Loops stop.
FINISH (check once, then stop)
1. Run npm run build once and fix any errors.
2. Open the site once in a browser. Watch the loader…, scroll Home…, open each page once.
3. Fix anything visibly broken: overlapping text, missing or badly cut image, a scene that doesn't animate, console error.
4. Stop and report what you built, the images you generated and the credits spent.
Do not loop on polish, write tests or take screenshot series.
```

Outra versão do bloco final (com "Fable 5.2 High") é mais rigorosa: navegador controlável ou Playwright, capturas do
hero em t = 0, 400, 1200 e 2200 ms, 6 s parado para ver o "idle", cada hover, formulário vazio e cheio, 390/768/1440 px,
reduced motion, console sem erro e "Report what you actually verified, and name any check you could not run".

E o prompt de imagens (separado, antes do site): "Generate the keyframe images for <nome>… Use Higgsfield. Images only…
Start now and do not ask me anything… if one fails, retry it once. RULES FOR EVERY IMAGE: Model <x>, quality high,
resolution 2K". O Claude planeja em rodadas e soma os créditos gastos.

### 4.4 O prompt de correção [visto]

Feio e rápido, "como mensagem para um pedreiro", com erros de digitação, e funciona porque cada queixa aponta para uma
captura numerada: "img 1 the cut out pictures are too irrelevant make them bigger ok and i dont like them being
reactive to the cursor, take of the skip intro button…". Metade é apagar. Decisões que aparecem: escolher entre as
duas versões pedidas, "o herói não encolhe", "o vídeo acorda onde eu já estou, sem viagem", "a página termina na
ação", "a cor derivou: #4E0617 → o real é #3B010A", "faça o site em inglês" (uma linha troca tudo).

## 5. Técnicas que se repetem (legendas, com os valores dele)

Resumo; a lista de uso está em [receitas.md](receitas.md).

- **Rolagem como linha do tempo:** seção alta (300–400vh) com quadro sticky, progresso p de 0 a 1, capítulos de 25%;
  GSAP ScrollTrigger (`scrub: 1`), Lenis com `lerp 0.1`; suavização `current += (target - current) * 0.08`.
- **Easings citados:** `cubic-bezier(0.16,1,0.3,1)`, `(0.65,0,0.35,1)`, `(0.7,0,0.3,1)`, `(0.34,1.56,0.64,1)`;
  durações 150/300/400/600 ms e 1,2 s; "fast out, soft landing".
- **3D "fotografado":** HDRI como `scene.environment`, sombra com `ShadowMaterial` 0.2, `shadow.radius 8`,
  `ACESFilmicToneMapping` com exposição ~1.1, DRACO (40 MB → 3 MB), `pixelRatio` ≤ 2, sem luz ambiente; cromo precisa
  de env map.
- **3D barato:** camadas de PNG recortado em velocidades 0.2/0.5/0.8/1/1.6; objeto entre as letras (h1 duplicado
  z1/z2/z3 com `clip-path`); `perspective 1200px` e `rotateY/X/Z` com `drop-shadow` (não `box-shadow`); "You don't
  need 3D".
- **Partículas:** `THREE.Points` com 30–60 mil pontos (`MeshSurfaceSampler` a partir de um GLB, ou mapa PNG para
  globo), `AdditiveBlending`, `depthWrite false`, "respiração" com seno; um sistema só para o site inteiro, que muda
  de forma por seção.
- **Câmera em trilho:** `CatmullRomCurve3`, `getPointAt(p)`, olhar 2% à frente; sem orbit controls.
- **Vídeo:** fundo com `autoplay muted loop playsinline` e pôster, abaixo de 3 MB; vídeo ligado à rolagem com
  keyframe em todo quadro (`ffmpeg -g 1`); fim de um vídeo = começo do próximo; troca do vídeo pelo seu último quadro
  em camadas para "atravessar" sem corte.
- **Sempre no fim da receita:** celular (`100svh`, `clamp()`, hover vira toque, imagem menor), `prefers-reduced-motion`,
  `IntersectionObserver`, `touch-action`, botão de pular.

## 6. O que levamos para a operação

1. O processo em 6 etapas e as regras da [skill](../SKILL.md).
2. Os modelos de prompt: [construção](prompt-construcao.md) e [correção](prompt-correcao.md).
3. A esteira de assets: [assets.md](assets.md).
4. As receitas com valores: [receitas.md](receitas.md).
5. Para vender ao negócio local: o que convence é **uma ideia por negócio** (a porta do salão, a toalha xadrez da
   pizzaria, o violão que atravessa a loja) e **a página que termina na ação** (agendar no WhatsApp). O 3D pesado é
   opcional; camadas, recorte, sombra e rolagem bem medida já fazem o "efeito caro".

## Fontes

- TikTok @webloved, 249 vídeos (lista e métricas por yt-dlp, 17/12/2026); dossiês no PC do Cauê em
  `C:\Users\felip\.controle-ir\midia\webloved\` (fora do repositório).
- YouTube "WebLove": vídeos 9eeqGc4F54A, m7uzTyUIR7I, NWN3TdlyG8A e 7tIjR6z43uQ (descrições, transcrição e quadros).
- Skool "WebLove", página pública "about" (lida em 17/12/2026; a área de aulas exige login e não foi acessada).
