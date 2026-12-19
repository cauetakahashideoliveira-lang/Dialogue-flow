---
name: site-cinematografico
description: Método para construir com o Claude Code um site cinematográfico (objeto ou produto que atravessa a página, 3D, vídeo ligado à rolagem, loader que vira o site, tipografia gigante), aprendido no estudo do canal @webloved (249 vídeos do TikTok e 4 do YouTube, 17/12/2026). Use quando o pedido for montar, prototipar ou refazer um site ou landing "premium", "3D", "cinematográfico", "com efeito de scroll", "igual àqueles do TikTok", escrever o prompt de construção ou de correção desse tipo de site, ou testar o método. Para a revisão técnica antes de publicar, use revisar-site; para estudar um vídeo de referência, assistir.
---

# Site cinematográfico com o Claude Code

O método vem do estudo do canal @webloved: [referencias/estudo-weblove.md](referencias/estudo-weblove.md). Em uma
frase: **primeiro as imagens, depois um prompt escrito como roteiro de filme, depois rodadas de correção com
capturas, até parecer certo**. O que dá a qualidade é a direção de arte e o corte, não o código.

Antes de começar, confira se o pedido é de cliente real. Nesse caso, briefing, titularidade, hospedagem e LGPD seguem
o processo de entrega da operação (repositório privado `operacao-digital-local`). Nada é publicado sem o ok do dono.

## As 6 etapas

| # | Etapa | Sai dela | Detalhe |
|---|---|---|---|
| 0 | **Ideia em 4 palavras** | Frase-ideia ("da tinta às chaves"), um objeto-herói, um "cômodo" (tudo pertence ao mesmo lugar), 2–3 cores, 1–2 fontes | [receitas.md §1](referencias/receitas.md#1-direção-de-arte-o-que-decide-a-qualidade) |
| 1 | **Coletar antes de desenhar** | 3 a 6 referências (imagens ou sites de que gostamos e o motivo: a sensação, não a cor) | [assets.md §1](referencias/assets.md#1-referências) |
| 2 | **Fazer os assets** | Imagens e vídeos do projeto, recortes PNG, o último quadro de cada vídeo como imagem, cor exata amostrada, arquivos com nomes claros na pasta | [assets.md](referencias/assets.md) |
| 3 | **Prompt 1: construção** | Um prompt só, no formato do modelo, que conta o site cena por cena e diz o que é cada arquivo | [prompt-construcao.md](referencias/prompt-construcao.md) |
| 4 | **Rodadas de correção** | 1 a 3 prompts feitos de capturas numeradas: o que está errado e para que lado corrigir; metade é cortar | [prompt-correcao.md](referencias/prompt-correcao.md) |
| 5 | **Conferir de verdade** | Build sem erro, Playwright em 390/768/1440 px, capturas em t = 0/400/1200/2200 ms, `prefers-reduced-motion`, console limpo, Lighthouse mobile | [prompt-construcao.md, bloco FINISH](referencias/prompt-construcao.md#bloco-finish-verificação-com-parada) e skill `revisar-site` |

## Regras que não se negociam (das 18 regras dele, mais as nossas)

1. **Aponte para imagens, nunca para parágrafos.** Toda referência e toda crítica vai com uma imagem anexada e
   numerada ("img 1: …").
2. **Explique o que vai acontecer.** "A IA vê suas imagens; não vê o filme na sua cabeça." Descreva o site como um
   filme, momento a momento, na ordem em que o visitante sente.
3. **Restrições, não adjetivos.** Nada de "premium, moderno, elegante". Escreva regras verificáveis: "duas cores,
   uma fonte em dois pesos, todo movimento abaixo de 400 ms, nada se mexe sem o usuário causar".
4. **Uma ideia por site, um objeto-herói, um cômodo.** O herói não encolhe para caber texto; o texto encontra lugar.
5. **Fim de um vídeo é o começo do próximo** (porta, quadros iguais). Nunca corte seco entre vídeo e site.
6. **Pegue a sensação, não as cores**: as cores vêm dos nossos assets. Diga isso em toda referência.
7. **Nomeie a falha que não quer** ("não um vídeo travado a 10 quadros por segundo") e peça **duas versões** quando
   não souber qual é melhor.
8. **Dê permissão para perguntar** ("Se algo não ficou claro, pergunte antes de construir").
9. **Explique completo e depois numa linha**; termine o prompt com as 3 palavras que ele deve lembrar.
10. **Corrigir é com evidência; cortar é o design.** Nunca "melhore": diga o que está errado e para que lado.
11. **Nomeie a biblioteca** (GSAP, ScrollTrigger, Lenis, Three.js) e dê os números (ms, easing, lerp).
12. **Você guarda a paleta**: confira o hex de novo a cada rodada (a cor "deriva").
13. **A página termina na ação** (agendar, comprar, falar no WhatsApp).
14. **Sempre no celular também**, com `prefers-reduced-motion` e botão de pular em intro e interação.
15. **Não economize no arquiteto**: o prompt 1 vai para o modelo mais forte disponível; as correções podem ir num
    mais rápido.
16. (Nossa) **Nada de marca, logo, texto ou site de terceiros copiado.** Referência só para sensação; site de
    cliente usa assets do cliente ou gerados para ele, com direito de uso registrado.
17. (Nossa) **Nenhum número inventado** no site (preços, "clientes atendidos", avaliações): só dado do cliente.
18. (Nossa) **Desempenho tem teto**: GLB com DRACO, vídeo de fundo com menos de 3 MB e pôster, `pixelRatio` no
    máximo 2, um renderizador e um canvas para a página inteira.

## Pilha padrão

Vite (HTML, CSS e JS ou TypeScript; React só se o projeto pedir) + GSAP com ScrollTrigger + Lenis (rolagem suave,
`lenis.on('scroll', ScrollTrigger.update)`) + Three.js só onde há 3D de verdade. Vídeo ligado à rolagem: reencode com
`ffmpeg -i in.mp4 -g 1 -crf 20 -an out.mp4`. Detalhes e valores em [receitas.md](referencias/receitas.md).

## Ferramentas do Claude Code que ajudam

- Skill `assistir` (já instalada): estude um vídeo de referência e entregue o dossiê ao Claude. Ele chama isso de
  "watch skill": curva de velocidade não se descreve, se mostra.
- Playwright (já instalado na nuvem e no PC): capturas por tempo e por largura na etapa 5.
- Skill pública `frontend-design` (repositório `anthropics/skills`): opcional. Avaliamos lendo o texto dela;
  instalar é decisão do Cauê.
- Gerador de imagem e vídeo por MCP (ele usa o Higgsfield; há outros): é pago, então contratar ou gastar é decisão do Cauê.
  Sem ele, as imagens vêm do cliente, de banco com licença ou de gerador já disponível, sempre com o mesmo "sufixo de
  estilo" (ver [assets.md](referencias/assets.md)).

## Onde salvar

- Teste: numa pasta fora deste repositório (ele é público). Nada de cliente nem material pessoal aqui.
- Site de cliente ou pessoal: no repositório privado do projeto ou na conta do cliente.

## Teste do método

**Teste 1 (17/12/2026), fictício "VINHO":** 3 rodadas e cerca de 36 min de máquina, mais 15 min de assets feitos
em código. O processo funcionou: a porta saiu sem corte no prompt 1, e as rodadas com capturas foram cumpridas item a
item. O limite foi a qualidade dos assets, desenhados em código e não fotorrealistas. Registro completo no
repositório privado da operação (`docs/trabalho/sites/vinho-TESTE/RESULTADO.md`).

**Projeto real (18–19/12/2026), site pessoal privado com fotos e vídeos reais:**
- começo 3D (Terra em Three.js, lupa) que emenda num plano-sequência renderizado no Blender;
- TV 3D que liga e vira o filme de abertura;
- capa com seletor de episódios e episódios em player de tela cheia.

O que ficou de lição:
- **Toque que libera o som.** No iPhone, o primeiro `play()` com som tem que acontecer dentro do toque. Use um único
  `<video>` reaproveitado para toda a sequência; se o primeiro bloco não for vídeo, toque nele 0,1 s de silêncio
  (WAV feito no navegador) dentro do toque.
- **Player por blocos em vez de rolagem.** Uma página de rolagem com várias cenas presas (`position: sticky`) e texto
  em cada uma deixou falas de cenas diferentes na tela ao mesmo tempo. Um player de um bloco por vez resolveu, com
  barras de progresso e toque à direita/esquerda/meio.
- **Seletor antes do mergulho.** Tocar numa miniatura troca o fundo (com a queima de cor); só o botão entra.
- **Cache de mídia.** Mídia servida com `Cache-Control` longo: ao trocar um vídeo no mesmo nome, mude o endereço
  (`?v=2`). Depois do deploy, espere cerca de 1 min antes de conferir.
- **Revisor independente.** Um agente revisor que só navega e captura (sem editar) achou a desorganização que o
  autor não via.

Próximo teste: um projeto real escolhido pelo Cauê, com fotos reais ou geradas. Meça quantas rodadas até ficar
"vendável", o tempo de máquina, os créditos gastos, o Lighthouse mobile e o que o Cauê achou. Anote no repositório do
projeto. Se uma regra não funcionou, corrija esta skill.
