<div align="center">

<br />

<img src="assets/clipproof-icon.png" alt="Ícone ClipProof" width="84" />

<h1>ClipProof — Guia em Português</h1>

<h3>Pegue tela preta, áudio baixo e formato errado antes de postar.</h3>

<p>
  QA e masterização de vídeo <strong>100% offline</strong> com Python + FFmpeg para Reels, TikTok, Shorts e YouTube —<br />
  com prancha visual real de 1s, gate determinístico e áudio medido em <strong>-14 LUFS</strong>.
</p>

<p>
  <a href="README.md">
    <img src="https://img.shields.io/badge/English-README-1f2937?style=for-the-badge" alt="English README" />
  </a>
</p>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.png">
  <img src="assets/hero-light.png" alt="ClipProof nos temas Claro e Escuro com prancha real do vídeo de exemplo" width="100%" />
</picture>

</div>

<br />

---

<div align="center">

<h2>Prova real no vídeo de exemplo incluso</h2>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/clipproof-live-dark.gif">
  <source media="(prefers-color-scheme: light)" srcset="assets/clipproof-live-light.gif">
  <img src="assets/clipproof-live-light.gif" alt="Fluxo real do ClipProof detectando 1s de tela preta em 05.00s-06.00s e -38.85 LUFS, masterizando para -13.95 LUFS e aprovando com EXIT 0" width="880" />
</picture>

</div>

<br />

---

<div align="center">

<h2>Inspecione. Bloqueie erros. Masterize offline.</h2>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/modes-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/modes-light.png">
  <img src="assets/modes-light.png" alt="Prancha visual, gate determinístico e masterização -14 LUFS em 2 passagens" width="100%" />
</picture>

</div>

<br />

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

**Pré-requisitos:** Python 3.9+ e `ffmpeg`/`ffprobe` instalados (`brew install ffmpeg` no Mac). Tudo roda **100% local** (nenhum vídeo seu é enviado para a internet).

```bash
git clone https://github.com/marcusvinicius-io/ClipProof.git
cd ClipProof

# 1. Conferir se o FFmpeg está pronto
python3 -B -m clipproof.cli doctor

# 2. Testar agora no vídeo de exemplo incluso (saída 1 é o esperado!)
python3 -B -m clipproof.cli report examples/sample_broken_reel.mp4 --lang pt

# 3. Gerar a prancha visual de 1 quadro por segundo
python3 -B -m clipproof.cli sheet examples/sample_broken_reel.mp4 -o prancha.jpg --interval 1.0 --cols 4

# 4. Cortar o trecho limpo, mirar áudio em -14 LUFS e conferir de novo (agora saída 0!)
python3 -B -m clipproof.cli master examples/sample_broken_reel.mp4 -o final.mp4 --start 0 --end 4.9
python3 -B -m clipproof.cli report final.mp4 --lang pt
```

> [!NOTE]
> O detector padrão de tela preta considera trechos `>= 0.25s`, e masterizar o áudio não remove um corte preto no meio do vídeo — primeiro corrija o corte no editor e depois rode o `gate`/`report` novamente.

## Licença

MIT — código aberto, 100% offline e sem telemetria.
