# TV LG — "TV 55"

- **Nome no conector:** `tv LG`
- **Cômodo:** ainda não informado (cadastrada em 09/12/2026 com o dono ao lado dela). Ao saber o cômodo, mova esta
  ficha para a pasta dele e corrija o índice.
- **Aparelho:** TV **LG 55"**. No Bluetooth ela anuncia o nome "TV 55" (endereço BLE 68:B8:79:3C:51:3D).
- **Protocolo:** NEC, endereço **0x04** (o padrão das TVs LG)
- **Perfil (controle):** Flipper-IRDB "LG AKB75375608" (catálogo nº 2195), controle comum das LG Smart (webOS), 48 teclas
- **Tipo de controle:** teclas (sem estado; a tecla Power do perfil é alternância)
- **Sinal extra ([tv-lg.ir](tv-lg.ir)):** "Ligar (direto)", `energia_ligar` = NEC 0x04 / **0xC4**

## Testado na TV (09/12/2026)

| Tecla / código NEC (endereço 0x04) | Chave no aparelho | Resultado |
|---|---|---|
| Ligar direto `0xC4`, mandado 2 vezes | `energia_ligar` (extra "Ligar (direto)") | **funcionou** |
| Desligar direto `0xC5` | ainda não adicionado | **não testado** |

Volume, mudo, canal, entrada e setas vêm do perfil e ainda não foram testados nesta TV. Trate o primeiro uso de
cada um como teste e pergunte ao usuário se a TV reagiu.

## Ressalvas

- **Não use o perfil "LG MKJ39170828 Service" (nº 2205).** Ele traz códigos de menu de serviço (fábrica).
- Pelo Bluetooth do POCO, a TV apareceu fraca (−89 a −92 dBm). O infravermelho precisa do topo do celular apontado
  para a TV, sem obstáculo.
- Para desligar sem alternar, teste antes o `0xC5`:
  `enviar_sinal(sinal={protocolo:"NEC", endereco:4, comando:197})`. Se ele funcionar, adicione como
  `energia_desligar`.

## Frases

- "Liga a TV LG." → `controlar(aparelho="tv LG", ligar=true)` (usa o ligar direto 0xC4)
