# Receita de ritmo: o filme se ajusta à música

## 1. A música

- Use o tema **inteiro**, do começo ao fim real (o acorde final soando até acabar). Nada de loop, de corte no meio
  ou de esticar.
- Ele entra num ponto que tenha sentido: quando a TV liga ou quando a câmera atravessa a tela. Calcule `entrada` para
  que a **1ª batida** caia exatamente no gesto (ex.: tema com 1ª batida em 0,07 s e empurrão em 3,80 s do filme →
  `entrada = 3,73`).
- Confira o volume: arquivo baixado costuma vir a −23 LUFS; +6 a +8 dB e `alimiter` no fim.
- Música com direitos: só uso privado (SKILL.md, "Privacidade e direitos").

## 2. A grade

```bash
python3 ritmo.py batidas --audio tema.wav --entrada 3.73 > batidas.json   # bpm, batidas, fortes (1 a cada 4)
```

O rastreador próprio (numpy: fluxo espectral → autocorrelação → programação dinâmica) acerta em ±1 quadro em música
com pulso claro; com o librosa instalado, `--librosa`. **Ouça e confira** os tempos fortes: se a fase do compasso
estiver errada, corrija a lista `fortes` à mão (o título precisa entrar no tempo forte de verdade).

## 3. O encaixe

`cenas.json` descreve a história na ordem, com o que cada cena precisa:

```json
[
 {"id": "abre",     "alvo": 2.3, "min": 1.6, "max": 2.6},
 {"id": "pessoa-a", "alvo": 1.25},
 {"id": "pessoa-b", "alvo": 1.25},
 {"id": "os-dois",  "alvo": 1.15},
 {"id": "olhar-1",  "alvo": 1.12},
 {"id": "olhar-2",  "alvo": 1.12},
 {"id": "final",    "forte": true, "min": 2.2, "max": 0}
]
```

```bash
python3 ritmo.py encaixar --batidas batidas.json --cenas cenas.json --inicio 3.80 --fim 16.83
```

- `min` padrão 1,1 s, `alvo` padrão 1,25 s, `max` padrão 1,6 s (passar custa; `max: 0` desliga, para o plano final).
- Os cortes caem em batidas; contratempo (meio do caminho) só quando ajuda, com custo pequeno; `--sem-contratempo`
  proíbe.
- `forte: true`: a cena começa num tempo forte (o plano do título).
- Sem encaixe possível → erro claro: **corte uma cena**, não encurte todas abaixo do legível.

## 4. Números que funcionaram (tema de ~136 bpm, ~0,44 s por batida, 13 s)

| Trecho | Duração | Batidas |
|---|---|---|
| Plano de abertura (respira, câmera passa por trás da pessoa) | ~2,3 s | 5 |
| Sets solo e dos dois | ~1,1–1,3 s | 2,5–3 |
| Último set antes do título | corta no tempo forte antes do acorde final | — |
| Título | entra ~0,1 s depois do corte, as linhas pousam em ~0,5 s, segura até o fim | até o acorde |

A referência original de série tem cortes de ~0,5 s com clarões; com fotos pessoais isso não dá tempo de reconhecer
ninguém, e o dono pediu 1,1–1,6 s. O ritmo vem do corte na batida e do movimento contínuo, não da quantidade de cortes.
