---
name: revisar-site
description: Revisão técnica de um site ou página (pasta salva ou URL) com scripts próprios — checklist técnico (título, descrição, viewport, canonical, imagens sem alt, links quebrados, telefone e WhatsApp divergentes, horário, ano do rodapé, formulários, análise), varredura do site inteiro pelo sitemap para contar "N de M páginas" com prova, contraste de cores pela WCAG e marcação de capturas com contorno vermelho. Use quando o pedido for revisar, conferir, auditar ou fazer checklist técnico de um site, contar em quantas páginas algo aparece, checar contraste de uma paleta ou marcar o problema numa captura. Para construir um site, use site-cinematografico; para ver vídeos, assistir.
argument-hint: "<pasta ou URL> [o que conferir]"
---

# Revisar site

Quatro scripts sem dependência de rede além do próprio site (`S` = `.claude/skills/revisar-site/scripts`). Todos são
só leitura: não enviam formulário, não executam JavaScript, não fazem login e se identificam no User-Agent.

| Script | Para quê | Uso |
|---|---|---|
| `checklist_site.py` | Problemas técnicos de uma pasta (`.html`) ou URL (segue páginas internas) | `python3 S/checklist_site.py <pasta ou URL> [--json] [--max-paginas 20] [--ficha f.json] [--horario "Seg a Sex 8h-18h"]` |
| `varrer_site.py` | Baixa o site inteiro pelo sitemap e conta em quantas páginas um padrão aparece | `python3 S/varrer_site.py baixar <URL> --pasta P [--max 300] [--pausa 1]` e `python3 S/varrer_site.py contar P --padrao NOME=REGEX [--detalhe NOME] [--json]` |
| `contraste.py` | Proporção de contraste WCAG 2.1 (texto normal 4,5:1; grande e ícone 3:1) | `python3 S/contraste.py "#e6dc6a" "#d2522a" --fundo "#0b0705"` |
| `marcar.py` | Contorna o problema numa captura sem mexer no original; cobre de cinza dado pessoal | `python3 S/marcar.py origem.png saida.png --caixa X1,Y1,X2,Y2 [--recorte ...] [--ocultar ...] [--largura-max 1400]` |

- `--ficha`: JSON com `contatos[].telefone` (o telefone confirmado pelo dono). Telefone ou WhatsApp do site que não
  bate com ele é erro. `--horario` compara com o horário escrito no site.
- O checklist sai com código 1 quando há erro. Os totais vêm da saída do script, nunca da memória.

## Como revisar

1. Rode o checklist e leia cada achado no arquivo e linha indicados.
2. Afirmação do tipo "o site inteiro" ou "todas as páginas" só com a varredura (`varrer_site.py`), dizendo "N de M
   páginas" e a data. Conteúdo que só aparece depois do JavaScript não entra na contagem: diga isso.
3. A parte que os scripts não cobrem, no navegador (Playwright já instalado na nuvem e no PC):
   - capturas em 390, 768 e 1440 px;
   - console limpo;
   - `prefers-reduced-motion`;
   - vídeo com som que precisa de um toque no iPhone.
4. Desempenho só com medição (Lighthouse local ou dado de campo, com data e ambiente). Sem medição, vai para "o que
   não foi medido", nunca um número estimado.
5. Prova de cada problema: captura marcada com `marcar.py` e a origem (URL, data, arquivo e linha). Dado pessoal de
   terceiros que aparece na captura é ocultado.

## Saída

```
## Bloqueia a publicação   (custa contato ou expõe a risco: telefone errado, formulário quebrado, página fora)
## Corrigir antes de anunciar
## Ajustes
## O que não foi medido
```
Cada item: o problema, onde (URL ou arquivo:linha), a prova e a correção.

Origem: as ferramentas de QA da operação digital local (repositório privado), copiadas aqui sem nada de cliente.
Testes: `testes/test_revisar_site.py`.
