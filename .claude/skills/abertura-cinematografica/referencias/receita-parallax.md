# Receita de parallax 2.5D: pessoa à frente, fundo limpo em fatias

Cada take (vídeo ou foto) vira um **set** no espaço: a placa de fundo limpa, cortada em 2–3 fatias de profundidade
(planos a distâncias diferentes), e a pessoa recortada quadro a quadro num plano à frente. A câmera se move entre eles
e o parallax aparece sozinho. São camadas **planas**: nada de malha deformada pela profundidade, porque deforma o rosto.

## Preparo no PC (GPU), por take

| # | Passo | Como | Por quê |
|---|---|---|---|
| 1 | Trecho | Só o intervalo curado (de–até), 30 q/s; foto = 1 quadro | Menos quadros = menos erro de recorte |
| 2 | Denoise temporal leve | `cv2.fastNlMeansDenoisingColoredMulti` (janela 3, h≈3) | Celular de noite tem ruído que o ESRGAN transforma em textura falsa |
| 3 | Ampliação | Real-ESRGAN x4 (ncnn-vulkan, `realesrgan-x4plus`) reduzido para 2x **misturado** ao Lanczos: `camadas.misturar_ampliacao(..., forca=0.55)` | 100% ESRGAN = pele de plástico |
| 4 | Recorte das pessoas | BiRefNet (`ZhengPeng7/BiRefNet`, fp16, entrada 1024) por quadro | Cabelo e ombros limpos |
| 5 | Alinhamento | Pontos (`goodFeaturesToTrack`) **só fora das pessoas** no quadro de referência, fluxo LK, `estimateAffinePartial2D` com RANSAC | Celular na mão: a placa precisa ficar parada |
| 6 | Máscara no tempo | `camadas.suavizar_no_tempo` (pesos 1-2-3-2-1, borda macia) | Sem isso o recorte "ferve" |
| 7 | Placa limpa | `camadas.placa_mediana` (mediana dos quadros alinhados fora das pessoas, máscara dilatada) | Fundo sem a pessoa |
| 8 | Buraco | Onde a pessoa nunca saiu: inpaint (Telea) em meia resolução, borrado, **preenchido antes da mistura macia** | Senão sobra um fio escuro no contorno |
| 9 | Faixa de baixo | `camadas.faixa_de_baixo` (a placa guarda os corpos do quadro de referência nos 20% de baixo) | O corte dos corpos na borda de baixo não aparece |
| 10 | Letreiros de marca | Desfoque gaussiano numa caixa (`--borrar x0,y0,x1,y1,sigma`) | Marca de terceiro não aparece legível |
| 11 | Extensão | Outpaint suave: ~20% da largura e ~12% da altura de cada lado (inpaint em 1/4, borrões crescentes, −15% de luz na ponta) | A câmera gira sem mostrar margem |
| 12 | Profundidade | Depth Anything V2 Small na placa estendida, PNG 16 bits (claro = perto) | Fatias |
| 13 | Conferência | `conferir.jpg`: placa estendida | pessoa sobre cinza | Ver halo no cabelo e pessoa duplicada no fundo |

Saída por take: `info.json` (tamanho, margens, fps, t0, nº de quadros, quadro de referência), `placa.jpg`, `prof.png`,
`q/0001.png…` (RGBA das pessoas, alinhadas à placa).

## Montagem do set

- **Fatias** (`camadas.fatias`): padrão `[[0, 1, 1.6], [0.42, 1, 0.6], [0.68, 1, 0.15]]` = (de, até, recuo em Z). A
  1ª é a placa inteira (nada fica vazio atrás), as outras só onde é mais perto. Onde a pessoa estava, a profundidade
  recebe a do entorno (anel em volta), para não sobrar um "buraco" em relevo.
- **Pessoa** num plano ~0,6 à frente da placa; os quadros RGBA são misturados entre si (pré-multiplicado) para o
  tempo do vídeo poder ser esticado.
- **Bordas**: `camadas.rampa_borda` em todo plano (3,5% do lado), e a pessoa cortada pela borda do quadro original
  some aos poucos (rampa de 4,5% nas laterais, 3,5% no topo).
- **Tamanho**: `cobrir` (quanto o plano cobre o quadro) ≥ 1,05; com a câmera girando, 1,1–1,25.
- **Tempo do vídeo**: chaves (tempo do filme → tempo do take) com o último quadro **congelado no mais nítido**.
- **Janela**: o set só existe de (início − 0,3 s) até (corte + 0,02 s); o anterior some antes de a câmera passar por ele.

## Fotos

O mesmo caminho com 1 quadro: recorte, placa preenchida, fatias. Foto muito pequena ou ruim não vira set: vira
Polaroid (receita-polaroids.md).
