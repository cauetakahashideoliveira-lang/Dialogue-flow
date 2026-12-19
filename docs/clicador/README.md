# Clicador a pilha

Aparelho que se cola ao lado de um interruptor ou de um controle remoto e aperta o botão a pedido do
Claude. Serve para aparelhos sem rede. Não mexe na fiação.

Figura interativa (skill anatomy, modo 3D): [`figura/clicador-light.html`](figura/clicador-light.html)
(tema escuro: `figura/clicador.html`). Para regerar: `node docs/clicador/figura/build.mjs [--light]`.
Os números abaixo saem de [`figura/model.mjs`](figura/model.mjs), o mesmo modelo que move a figura.

## Como funciona

```
Claude → conector Controle Geral → Central (Cloudflare) → central Bluetooth (ESP32 na tomada) → clicador (nRF52840, pilhas)
```

1. O clicador dorme com o rádio Bluetooth anunciando a cada 1 s (cerca de 20 µA).
2. A central Bluetooth recebe o comando da Central, conecta e manda "liga" ou "desliga". A latência é de até cerca de 1 s.
3. O nRF52840 liga o boost de 5 V, e o servo inclina a travessa. Um rolete empurra uma metade da tecla até ela virar.
4. O INA219 mede a corrente do servo:
   - empurrando a tecla, cerca de 323 mA;
   - no batente, 700 mA. Depois de 150 ms travado, o firmware solta e volta.
5. Se apareceram as duas fases (empurrar e virar), o aperto está **confirmado**. Se só houve batente, a tecla
   **já estava** na posição pedida.
6. O boost desliga e o clicador volta a dormir. O resultado volta ao Claude pelo mesmo caminho.

## Decisões

| Decisão | Escolha | Por quê |
|---|---|---|
| Energia | 2 pilhas AAA NiMH (Eneloop 800 mAh) | Cabem sob o servo e são recarregáveis. A NiMH aguenta os picos de corrente melhor que a alcalina |
| Rádio | Bluetooth LE com central na tomada | Wi-Fi sempre ligado esgota pilhas em dias |
| Controlador | nRF52840 (ex.: Seeed XIAO nRF52840) | Funciona direto em 2,0–3,3 V e dorme com poucos µA |
| Atuador | Micro servo MG90S (engrenagem de metal) | 1,8 kgf·cm. No braço de 16 mm, dá cerca de 11 N contra os 3 N que a tecla pede |
| Mecanismo | Travessa com dois roletes sobre a tecla | Um só servo liga e desliga. O rolete não arranha a tecla |
| Confirmação | INA219 na alimentação do servo | Mede o esforço real em vez de supor que apertou |
| Energia do servo | Boost 5 V com EN, ligado só no aperto | Parado, o servo consumiria 5–10 mA |
| Fixação | Fita 3M VHB | Não fura a parede |

## Números (do modelo)

- Aperto: 0,27 s de ponta a ponta, 0,08 mAh por aperto.
- Autonomia: cerca de 13 meses com 10 apertos por dia. Conta o sono a 20 µA, a autodescarga da NiMH (15 % ao ano)
  e 80 % da carga como útil.
- O servo trava a cerca de 17° de inclinação da travessa, e a tecla vira por volta de 12°.

## Lista de peças (por unidade, preços aproximados, conferir antes de comprar)

| Peça | Qtd | Preço aprox. |
|---|---|---|
| Seeed XIAO nRF52840 | 1 | R$ 60–110 |
| Micro servo MG90S | 1 | R$ 15–25 |
| Módulo INA219 | 1 | R$ 12–20 |
| Boost 5 V com pino EN (ex.: Pololu U1V11F5 ou módulo TPS61023) | 1 | R$ 15–60 |
| Suporte 2×AAA + 2 pilhas Eneloop AAA | 1 | R$ 40–70 |
| Capacitor eletrolítico 470 µF 10 V | 1 | R$ 2 |
| Caixa plástica pronta (tipo Patola) | 1 | R$ 12–20 |
| Fita 3M VHB | 1 | R$ 20–30 |
| Central Bluetooth: ESP32 + fonte USB (uma para vários clicadores) | 1 por casa | R$ 50–80 |

Onde comprar: Mercado Livre, Eletrogate, FilipeFlop, Usinainfo e Baú da Eletrônica são mais rápidos. O
AliExpress é mais barato e mais lento.

## Integração com a Central

- Ferramenta nova no conector, por exemplo `clicador(nome, acao)` com `acao` = `liga | desliga | apertar | segurar`.
- Cada clicador tem chave própria, pareada uma vez com a central Bluetooth.
- Apertar um interruptor de luz entra na mesma classe do infravermelho (permitido desarmado). O botão de power do PC
  pede armado, e "segurar" fica limitado a 5 s.
- Mudança em `painel/` entra por pull request que o dono aprova.

## Próximos passos

1. Comprar 1 unidade e montar a v1 na bancada, com o servo ligado direto e sem boost, para validar força e posição.
2. Medir com o INA219 as duas fases (empurrar e batente) num interruptor real e ajustar os limiares do modelo.
3. Escrever o firmware do nRF52840 (BLE GATT: comando e resultado) e o da central ESP32.
4. Criar a ferramenta na Central e o teste de ponta a ponta.
