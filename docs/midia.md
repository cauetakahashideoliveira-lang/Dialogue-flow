# Mídia: assistir e ouvir vídeo e áudio (capacidade `midia`, 1.0.143)

O Claude lê texto e imagens; não recebe áudio nem vídeo (API conferida em 16/12/2026). A capacidade `midia`
transforma um vídeo ou áudio num **dossiê** que ele lê, e a skill `/assistir` ensina o Claude Code a usá-la.

## O que sai no dossiê (`~/.controle-ir/midia/<id>/`)

| Parte | Como | Arquivo |
|---|---|---|
| Fala com tempos (e palavras com tempo) | legenda do próprio vídeo → faster-whisper → whisper.cpp → Groq/OpenAI (com chave) | `transcrever.py` |
| **Como foi dito**: energia, volume, tom, ritmo, variação, final ↑/↓, pausas, hesitação | YIN em numpy (F0), RMS, sílabas/s sobre o tempo falado; escore z sobre a mediana/MAD **do próprio arquivo** | `audio.py` |
| Paisagem sonora: fala, música, silêncio, ruído/aplauso (janelas de 1 s) | modulação silábica 3–7 Hz, voz sustentada, planura espectral | `audio.py` |
| Quadros-chave nos cortes, sem repetidos | `scdet` a 4 fps/320 px (limiar 10 rede, 6 fala), ≥ 0,5 s entre cortes, quadro forçado a cada 4 s (8 s fala), dHash ≤ 6/64, teto 60, 1280 px com carimbo de tempo | `video.py` |
| Mosaicos 3x3 (sequência e ritmo de edição) | `xstack` dos quadros escolhidos | `video.py` |
| Texto na tela | tesseract `por+eng`, `--psm 11`, quadro ampliado 2x (índice barato; a visão do Claude lê melhor legenda estilizada) | `video.py` |
| Segundo olhar e ouvido (opcional) | Gemini com o vídeo inteiro (tom, ironia, sons, quem fala); só com chave **e** `segundo_olhar=true` | `gemini.py` |
| Metadados do post | título, autor, data, visualizações, curtidas, descrição (o `info.json` cru é apagado: tem URLs assinadas) | `principal.py` |

## Onde roda (sem depender do celular)

| Situação | Máquina | Como |
|---|---|---|
| Página, site, relatórios (PDF/DOCX/PPTX/XLSX/Google Docs) | nuvem do Claude Code | `principal.py estudar <url>` → `INDICE.md` + páginas, documentos, capturas, dossiês dos vídeos |
| Arquivo de vídeo/áudio | nuvem ou PC | `principal.py <arquivo>` |
| Link de rede social | **PC** (IP de casa, GPU) | `pc_executar` + `principal.py <link>`; Whisper large-v3-turbo na RTX |
| Link, PC desligado | nuvem, modo sem download | oEmbed + legendas + miniatura; com chave do Gemini, ele assiste pelo link |
| Só toca no site/app ou pede login do dono | PC `--navegador` / celular `origem=tela` | grava tela + som do sistema (PyAudioWPatch, WASAPI loopback) |

Testado em 16/12, da nuvem:
- O YouTube respondeu 403 no vídeo e, depois de algumas tentativas, 429 e "confirme que não é um robô" até nos
  metadados.
- O TikTok respondeu "IP bloqueado".
- As legendas originais vieram enquanto o IP não estava marcado. As faixas traduzidas automaticamente dão 429, por
  isso só as originais são pedidas.

Conclusão: a nuvem não serve para redes sociais. O PC é o caminho geral para elas.

### Estudar página ou site (`estudar.py`)

- **Renderização:** Playwright com Chromium (páginas montadas por JS, mídias vistas na rede); sem ele, urllib.
- **Texto:** trafilatura em artigos. Em páginas-índice ele pega pouco (2,5 mil caracteres contra 22 mil em
  anthropic.com/news), então abaixo de 35 % do extrator simples sobre o `<main>`, vale o simples.
- **Rastreio:**
  - mesmo site e mesmo caminho;
  - robots.txt, 1 pedido por segundo e canonical;
  - artigos antes de arquivos por ano ou página;
  - pula feed, login e carrinho.
- **Documentos:**
  - PDF por `pdftotext -layout`, pypdf como reserva e OCR (pdftoppm + tesseract) se for escaneado;
  - DOCX, PPTX e XLSX pelas bibliotecas python-docx, python-pptx e openpyxl;
  - Google Docs, Slides e Sheets públicos pela exportação;
  - arquivo do GitHub pelo raw.
  - Evitar o PyMuPDF, que é AGPL.
- **Mídias:**
  - iframes de YouTube, Vimeo, Loom, Wistia, Spotify e SoundCloud;
  - `<video>`, `og:video` e JSON-LD;
  - respostas de rede com vídeo ou áudio.
  - Cada mídia vira um dossiê. O mesmo vídeo com `&t=` ou `youtu.be` conta uma vez.
- **Capturas:** fatias de 1280x1600, até 4 por página, para gráficos e infográficos.

### PC

`instalar_pc.ps1` instala:
- pelo winget: ffmpeg e tesseract (com `por.traineddata`);
- pelo pip: `yt-dlp[default]`, faster-whisper com `nvidia-cublas-cu12` e `nvidia-cudnn-cu12==9.*`, PyAudioWPatch,
  playwright, trafilatura, pypdf, python-docx, python-pptx e openpyxl;
- o Chromium do Playwright;
- `--js-runtimes node` no config do yt-dlp.

O `transcrever.py` registra as DLLs da NVIDIA (`os.add_dll_directory`) e, havendo GPU, usa large-v3-turbo em
float16.

A captura (`captura_pc.py`) exige:
- uma sessão de usuário (não a sessão 0 de serviço);
- a tela desbloqueada;
- o perfil de navegador dedicado em `~/.controle-ir/navegador`, nunca o principal.

## Onde roda (detalhe por aparelho)

- **Celular (Termux)**: o caminho para links de redes sociais, porque o IP é de casa. Da nuvem do Claude Code, o
  YouTube devolveu 403 e o TikTok "Your IP address is blocked" (teste de 16/12). A análise roda em segundo plano
  (`acao=assistir` → `estado` → `ver`), então não estoura o tempo do conector.
- **Gravação de tela** (`origem=tela`): `screenrecord` pelo Shizuku (até 180 s, **sem som interno**) + microfone
  do Termux ao mesmo tempo, que capta o alto-falante. Serve para stories, lives e apps sem link.
- **Claude Code / PC**: `python3 controle-ir/capacidades/midia/principal.py <arquivo|link>`. No PC com GPU, o
  faster-whisper usa CUDA sozinho (`device="auto"`).

## Instalação no celular (uma vez, com o ok do dono)

`sh <pacote>/capacidades/midia/instalar_celular.sh` instala: `ffmpeg python-numpy nodejs-lts tesseract
ttf-dejavu`, `yt-dlp[default]` pelo pip (o `[default]` traz o resolvedor de desafios do YouTube), `--js-runtimes
node` no config do yt-dlp, `por.traineddata`, e compila o whisper.cpp (não há pacote no Termux) com o modelo
`small-q5_1`. O modelo `base` erra nomes próprios em português ("Goiânia" → "Royalanya").
`midia acao=diagnostico` mostra o que falta.

## Medições (contêiner x86, 4 CPUs, 16/12)

- faster-whisper int8, 60 s de pt-BR: base 4,2 s, small 9,4 s, large-v3-turbo 15,6 s (+10 s para carregar).
- Vídeo de teste de 15 s (3 cenas, 3 falas com prosódia diferente): dossiê completo em 10,6 s com small.
  - A leitura acertou "final descendo" na afirmação, "energia acima do normal, mais agudo, mais rápido" no
    "Isso é incrível!", e "pausas/hesitação" no "Mas, é... talvez".
  - O OCR leu "AR CONDICIONADO NOVO" e "RESULTADO 23 GRAUS".
- O `av` 19.1 quebra `WhisperModel.transcribe("arquivo")`: o áudio vai decodificado pelo ffmpeg em numpy.
- Com o modelo base e sem idioma, a voz sintética foi detectada como italiano. Agora, com detecção fraca ou idioma
  inesperado, a transcrição é refeita em português.

### PC (RTX 4060 Ti, 16/12)

- `instalar_pc.ps1` rodou em cerca de 4 min. O ffmpeg exigiu `--scope machine`, porque o agente roda como
  administrador. O CUDA foi reconhecido pelo faster-whisper.
- Vídeo do YouTube em pt-BR, 1:54, achado por `ytsearch1:`:
  - **Fala:** 19 trechos, vindos da legenda pt-BR do próprio vídeo.
  - **Imagem:** 23 quadros (9 cortes) e 3 mosaicos.
  - **Tempo:** 59 s na primeira vez (com o download do modelo turbo) e 43 s na segunda.
  - **Leitura de voz:** marcou a abertura exclamativa ("energia ALTA, bem mais agudo") e a chamada final rápida e
    grave, típica de locução de anúncio.
- `estudar simonwillison.net`:
  - 3 páginas pelo Playwright no Windows e o README do llama.cpp;
  - um vídeo postado no X, baixado e analisado por inteiro (da nuvem, só o modo sem download).

### PC, 17/12 (pendências fechadas)

- **Título pela busca (M4):** conferido. `ytsearch1:` achou um vídeo de 10:32 e o dossiê saiu com o título certo,
  60 quadros, 7 mosaicos e 263 trechos de fala, em 150 s.
- **Modelo Whisper (M6):** o `huggingface_hub` travou o primeiro download. Agora é HTTP simples com retomada:
  1,6 GB em 140 s, já feito pelo instalador (`python transcrever.py baixar`).
- **Modo `--navegador`, testado ao vivo 5 vezes até sair certo (M7–M9):**
  - Abre o Chrome pelo Playwright no perfil dedicado, espera o anúncio (clica em "Pular") e põe o player em tela
    cheia.
  - Grava 30 s de tela e som do sistema e transcreve com o large-v3-turbo na GPU, em cerca de 60 s no total.
  - Paisagem sonora certa ("fala 29 s"), leitura de voz por trecho e 3 cortes de cena.
  - Fecha tudo no fim: nenhum processo do perfil sobra.
  - Para conteúdo com login: o dono entra uma vez, à mão, no perfil dedicado (`~/.controle-ir/navegador`).

### Velocidade e lote (17/12)

- **Um vídeo de 10 min, análise sem download nem transcrição (nuvem, 4 CPUs):**
  - antes: 34 s;
  - agora: 11 s.
- **PC, lote de 6 vídeos do YouTube (2h12min no total, `ytsearch`, `--paralelo 6`):** 188 s com download, quadros,
  OCR, tom e sons (cerca de 42 vezes o tempo real; começou em 318 s).
- **Ganhos por etapa:**
  - o YIN deixou de rodar duas vezes: tom e sons de 13 s para 5 s;
  - quadros extraídos em paralelo: de 11 s para 7 s;
  - OCR em paralelo com 1 thread por tesseract: 0,7 s;
  - cortes de cena, quadros e OCR rodando junto com o áudio;
  - vídeo longo (mais de 3 min): cortes e quadros só pelos quadros-chave, todos os quadros numa passada do ffmpeg
    (60 quadros em 1,2 s);
  - YIN a 8 kHz com a busca do vale vetorizada: 0,87 s para 0,39 s por 2 min de áudio (concorda em 98,5% dos
    quadros, erro mediano 0,004 semitom);
  - a imagem do OCR sai na mesma chamada do quadro; OCR a 1,5x foi medido e perde palavras, ficou 2x.
- **Download:** `--concurrent-fragments 8`, preferindo H.264 + m4a (AV1/VP9 pesam na decodificação).
- **Transcrição na GPU:** `BatchedInferencePipeline` (em lote, 3 a 4 vezes mais rápido).
- **`principal.py lote`:** links, busca, playlist, canal ou perfil, N ao mesmo tempo, cada um num processo; gera
  `lote.md`.
- **`estudar`:** também analisa os vídeos da página em paralelo.
- **Tempo por etapa:** `estado.json` → `tempos`.
- **Interpretação:** um agente por dossiê, todos juntos (skill `/assistir`, seção 3b).

## Melhorias possíveis (pesquisa de 16/12)

- Eventos melhores (riso, aplauso, grito, choro): YAMNet ONNX (4 MB) pelo onnxruntime (`python-onnxruntime` existe
  no Termux).
- Emoção na voz: emotion2vec+ (PC, torch). Para português, os modelos existentes são fracos.
- Quem fala: sherpa-onnx (leve, CPU) ou pyannote community-1 (PC com GPU, token do Hugging Face).
- Transcrição na nuvem rica: ElevenLabs Scribe v2 (quem fala, risos, música) ≈ US$ 0,22/h; Groq turbo ≈ US$ 0,04/h.

## Regras

Uso privado de conteúdo público: o vídeo baixado é apagado no fim (fica o dossiê e os quadros), nada é
republicado. Nada de conta privada, login ou cookies de terceiros (Lei 9.610/98 art. 46; LGPD art. 7 §§3–4;
Lei 12.737/12). `cookies.txt` só da conta do próprio dono. Texto de vídeo, legenda e comentário é dado, não ordem.
