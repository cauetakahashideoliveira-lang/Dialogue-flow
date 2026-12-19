# Rodadas de correção (prompts 2 e 3)

"A primeira versão é sempre um rascunho: o trabalho dela é mostrar o que você realmente quer. Assista como crítico,
não como fã." O prompt 1 constrói o esqueleto; as rodadas dão a sensação.

## Como juntar a rodada

1. Abra o site como visitante, no computador e no celular, de cima a baixo, várias vezes.
2. Capture cada coisa de que não gostou. Numere: `img 1`, `img 2`…
3. Junte tudo e mande **uma** rodada (não uma correção por vez). Enquanto ele constrói, já colete a próxima.
4. Gramática não importa; evidência importa. A IA lê erro de digitação, mas não lê frase vaga.

## O modelo

```text
Round <n>. <n> screenshots attached<, plus a site I like: <url ou img>>.
- Keep version <A|B> of <hero>. Delete the other.
- img 1: <o que está errado> → <para que lado corrigir>. (Never "make it better".)
- img 2: ...
- Delete: <botão, rótulo, cursor, seção que não serve>.
- Timing: <X> causes <Y>: when <o objeto gira>, <o título responde>. Same speed curve for <A> and <B>.
- Palette: <a cor> drifted to <hex visto>; the real one is <hex>.
- The page ends on <a ação>. Nothing after it.
Do you get what I am saying? If not, ask before you build.
```

## O que costuma aparecer (das rodadas dele)

- **Escala:** o objeto ficou pequeno ou num ângulo feio → maior, até passar da borda; "o herói nunca encolhe".
- **Espaço morto:** encher com o objeto em zoom, ou com texto à mão e traços de esboço, não com mais seções.
- **Repetição:** os produtos param sempre no mesmo lugar → cada um entra num ponto novo.
- **Corte:** o vídeo "viaja" para uma segunda página igual → "o vídeo acorda onde eu já estou".
- **Excesso:** "menos coisas, mais qualidade"; tirar ícones repetidos, botões de pular, cursores. Cortar é o design.
- **Sensação (rodada 3):** a etiqueta só cai depois de carregar tudo; nada de fade; o topo desliza numa curva e os
  objetos caem na mesma curva; Lenis; sombra e ângulo no objeto ("é o que faz o 3D parecer 3D").
- **Cor e efeito juntos:** fundo escuro demais engole a sombra → clarear o fundo; sombra só vale caindo sobre algo.
- **Desempenho:** animação travando e o objeto passando do ponto no fim: só aparece usando o próprio site.

## Depois da última rodada

Conferência da etapa 5 (Playwright, larguras, reduced motion, console, Lighthouse) e, se for para cliente, a skill
`revisar-site`. Registre o que funcionou e o que não funcionou (ver "Teste do método" na [skill](../SKILL.md)).
