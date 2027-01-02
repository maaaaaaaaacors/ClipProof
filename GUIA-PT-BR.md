# ClipProof — Guia Rápido em Português (Celular & Computador)

> **No celular?** Você não precisa instalar nada agora para ver o ClipProof funcionando. Veja a prova real abaixo e salve o repositório com **⭐ Star** se quiser testar depois no computador.

## O problema em 1 imagem real

Este exemplo abaixo é a grade real gerada por `clipproof sheet` em cima do vídeo de teste [`examples/sample_broken_reel.mp4`](examples/sample_broken_reel.mp4). O FFmpeg exportou sem erro, mas existe **1 segundo inteiro de tela preta entre `05.00s` e `06.00s`**, além de áudio muito baixo (`-38.85 LUFS`) e tag de rascunho:

<p align="center">
  <img src="assets/clipproof-sheet-scan.gif" alt="Grade visual real de 8 quadros revelando 1 segundo de tela preta entre 05.00s e 06.00s" width="100%" />
</p>

## Relatório real em português (`clipproof report`)

```text
ClipProof QA Report — sample_broken_reel.mp4 (preset: reels-9x16)
Resultado: BLOQUEADO (4 problema(s) encontrado(s))
Formato: 1080x1920 | 30.0 fps | 8.0s | yuvj420p
Audio: -38.85 LUFS | Peak -34.31 dBTP
Tela preta: 1.0s
  Trechos pretos: 5.00s–6.00s (1.00s)
```

## Como testar no seu computador (Mac, Linux ou Windows)

**Pré-requisitos:** Python 3.9+ e `ffmpeg`/`ffprobe` instalados (`brew install ffmpeg` no Mac). Tudo roda **100% local** (nenhum vídeo seu é enviado para a internet). Você pode rodar **sem precisar de `pip`** após baixar ou clonar:

```bash
git clone https://github.com/marcusvinicius-io/ClipProof.git
cd ClipProof

# 1. Conferir se o FFmpeg está pronto
python3 -B -m clipproof.cli doctor

# 2. Testar agora no vídeo de exemplo incluso (relatório em português — código de saída 1 é o esperado!)
python3 -B -m clipproof.cli report examples/sample_broken_reel.mp4 --lang pt

# 3. Gerar a prancha visual de 1 quadro por segundo
python3 -B -m clipproof.cli sheet examples/sample_broken_reel.mp4 -o prancha.jpg --interval 1.0 --cols 4

# 4. Cortar o trecho limpo, mirar áudio em -14 LUFS e conferir de novo (agora saída 0!)
python3 -B -m clipproof.cli master examples/sample_broken_reel.mp4 -o final.mp4 --start 0 --end 4.9
python3 -B -m clipproof.cli report final.mp4 --lang pt
```

*(Opcional: se tiver `pip` em ambiente virtual, rode `pip install -e .` para usar o comando curto `clipproof`.)*

*(Observação honesta: o detector padrão de tela preta considera trechos `>= 0.25s`, e masterizar o áudio não remove um corte preto no meio do vídeo — primeiro corrija o corte no editor e depois rode o `gate`/`report` novamente.)*
