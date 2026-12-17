# Receita de cor: película simulada (negativo → cópia)

Objetivo: o aspecto de um filme copiado em cinema — pretos esmagados, altas luzes amarelo-esverdeadas, médios
laranja-avermelhados, halação nas luzes, vinheta, trepidação de janela e grão — sem "cara de filtro" e sem "cara de IA".
O que o dono aprovou ("espetacular"): negativo **Kodak Portra 800 push 2** copiado em **Kodak 2383**, com os filtros
do ampliador puxando para o quente, a cerca de +2 EV de exposição no negativo.

## 1. Assar a LUT (uma vez por look, no PC)

O [spektrafilm](https://github.com/andreavolpato/spektrafilm) simula a química (GPLv3: use para gerar o `.cube`,
não copie o código para cá). Desligue tudo o que é espacial (grão, halação, difusão, nitidez): isso fica na nossa
cadeia, por quadro.

```python
# assar_lut.py  filme copia y m ev saida.cube   (ex.: kodak_portra_800_push2 kodak_2383 -18 12 2.0 pelicula.cube)
import sys, numpy as np
from spektrafilm import init_params, simulate
film, prt, y, m, ev, out = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:6]), sys.argv[6]
N = 33
g = np.linspace(0, 1, N, dtype=np.float32)
b, gg, r = np.meshgrid(g, g, g, indexing="ij")            # no .cube o R varia mais rápido
cores = np.stack([r, gg, b], -1).reshape(N * N, N, 3)
p = init_params(film_profile=film, print_profile=prt)
p.io.input_color_space = "sRGB"; p.io.input_cctf_decoding = True
p.camera.film_format_mm = 35; p.camera.auto_exposure = False; p.camera.exposure_compensation_ev = ev
p.enlarger.y_filter_shift = y; p.enlarger.m_filter_shift = m
p.film_render.grain.active = False; p.film_render.halation.active = False; p.print_render.glare.active = False
p.enlarger.diffusion_filter.active = False; p.scanner.unsharp_mask = (0.0, 0.0); p.scanner.lens_blur = 0.0
res = np.clip(np.asarray(simulate(cores, p), np.float32), 0, 1).reshape(-1, 3)
with open(out, "w") as f:
    f.write(f'TITLE "{film}->{prt} y{y} m{m} ev{ev}"\nLUT_3D_SIZE {N}\n')
    f.writelines(f"{c[0]:.6f} {c[1]:.6f} {c[2]:.6f}\n" for c in res)
```

Faça uma **escada de exposição** (ev 0, 1, 1,5, 2, 2,5, 3) e algumas combinações de filtro (y −10…−26,
m +6…+16), aplique numa foto clara, numa escura e numa com pele, e monte uma folha (`folha.py comparacao`). O dono
escolhe pela folha. Outra combinação boa para luz de tungstênio: Vision3 500T → 2383.

## 2. Cadeia por quadro (ordem importa)

`cor.cadeia(img, lut, quadro, t, look, set_cor, letreiro)`:

1. **Balanço do set, em luz linear** (`balanco_set`): ganhos RGB, exposição em EV, médios (gama) e pretos. É aqui que
   os sets vizinhos se casam. Valores que funcionaram para quarto de parede branca filmado no celular:
   `balanco [1.12, 1.0, 0.80]`, `exposicao +0.05`, `medios +0.08`, `pretos 0.03`. Luz pontual forte: `exposicao
   −0.6`, `pretos 0.08`.
2. **Halação antes da LUT** (`halacao`, força ~0,25, cor [1, 0,45, 0,2]): brilho vermelho-alaranjado em volta das
   luzes, em 1/4 da resolução, dois raios. Depois da LUT ela sai rosa e fraca.
3. **LUT** (`aplicar_cube`, trilinear).
4. **Letreiro composto aqui, depois da LUT** (`compor_letreiro`): a película não tinge o branco.
5. **Clarões** (opcional): 2 quadros de queima chapada laranja ou amarela no lugar de um corte (`vaza [0,10, 0,35]`).
6. **Vinheta** (~0,55, elipse mais alta que larga no vertical).
7. **Tremulação** de exposição (~1,5%, ruído suave).
8. **Grão por último** (~0,038): novo a cada quadro, grosso nas sombras e médios, fino nas altas, zero no preto.

A **trepidação de janela** (gate weave, ~0,55 px a 1080) é um deslocamento sub-pixel da câmera: `gate_weave(t)`
devolve (dx, dy) para somar ao centro da projeção.

Antes da cadeia, um desfoque mínimo (0,5 px a 1080) tira a nitidez digital, e as bordas do quadro recebem um pouco
mais (2 px), como lente real.

## 3. Conferir

- Folha de três colunas: original | só LUT | cadeia completa. Olhe pele, pretos e a parede branca.
- Sets vizinhos lado a lado: o mesmo branco precisa sair da mesma cor.
- Nada de laranja-azul igual em tudo: a cor é da película, não um "look" de aplicativo.
