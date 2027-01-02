<div align="center">

<br />

<img src="assets/clipproof-icon.png" alt="ClipProof Icon" width="92" />

<h1>ClipProof</h1>

<h3>Catch broken AI video renders before you post.</h3>

<p>
  Detect dead black frames, quiet audio (<code>-38 LUFS</code>), bad pixel formats &amp; draft tags —<br />
  generate timestamped contact sheets and master cleanly to <strong>-14 LUFS</strong>, 100% offline with local FFmpeg.
</p>

<p>
  <a href="#quick-start">
    <img src="https://img.shields.io/badge/Quick_Start-Python_+_FFmpeg-f59e0b?style=for-the-badge&logo=ffmpeg&logoColor=white" alt="Quick Start Python and FFmpeg" />
  </a>
  &nbsp;
  <a href="#see-it-in-action">
    <img src="https://img.shields.io/badge/Watch_QA_Flow-Real_Measurements-8b5cf6?style=for-the-badge" alt="Watch Real QA Flow" />
  </a>
  &nbsp;
  <a href="GUIA-PT-BR.md">
    <img src="https://img.shields.io/badge/Português-Guia_BR-1f2937?style=for-the-badge" alt="Guia em Português" />
  </a>
</p>

<p>
  <sub>Python 3.9+ &amp; FFmpeg &nbsp;·&nbsp; Zero Required Pip Deps &nbsp;·&nbsp; 100% Offline &nbsp;·&nbsp; 4 Agent Skills &nbsp;·&nbsp; MIT License</sub>
</p>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.png">
  <img src="assets/hero-light.png" alt="ClipProof offline video QA contact sheet and -14 LUFS mastering in Light and Dark themes" width="100%" />
</picture>

</div>

<br />

---

<div align="center">

<h2 id="see-it-in-action">Text-only AI agents can't watch an MP4. ClipProof can.</h2>

<p>
  An FFmpeg or AI video render can exit <code>0</code> while shipping a 1-second black gap, quiet audio, or wrong pixel format.<br />
  Watch ClipProof catch, inspect, master, and verify the bundled <code>examples/sample_broken_reel.mp4</code>.
</p>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/clipproof-live-dark.gif">
  <source media="(prefers-color-scheme: light)" srcset="assets/clipproof-live-light.gif">
  <img src="assets/clipproof-live-light.gif" alt="Real measured ClipProof workflow on sample_broken_reel.mp4: blocking 1.00s black gap and -38.85 LUFS, showing real 1s contact sheet, mastering to -13.95 LUFS, and passing exit 0" width="900" />
</picture>

<p>
  <sub>Real measured values &amp; FFmpeg 1-second contact sheet generated from <code>examples/sample_broken_reel.mp4</code> (<a href="assets/feat-sheet.png">view raw full-res sheet</a>).</sub>
</p>

</div>

<br />

---

<div align="center">

<h2>Inspect. Gate. Master. All offline.</h2>

</div>

<br />

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🎞️ Dense Contact Sheets (<code>sheet</code>)</h3>
      <p>Samples frames at fixed intervals (<code>1.0s</code>, <code>0.5s</code>, up to <code>--max-frames</code>) into one visual grid for human or multimodal vision review — crisp timestamp badges with optional Pillow, pure FFmpeg <code>tile</code> fallback without Pillow.</p>
    </td>
    <td width="50%" valign="top">
      <h3>🚦 Deterministic Pre-Publish Gate (<code>gate</code> / <code>report</code>)</h3>
      <p>Checks resolution, FPS, <code>yuv420p</code>, duration, EBU R128 loudness, true peak, audio truncation, disallowed draft tags, black segments (<code>&gt;= 0.25s</code>), and silence (<code>&gt;= 0.8s</code>). Detector crash returns <code>EXIT 2</code> (never approves unmeasured video).</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🎚️ Measured 2-Pass <code>-14 LUFS</code> Master (<code>master</code>)</h3>
      <p>Measures pass-1 loudness on the exact trimmed window, applies 2-pass EBU R128 <code>loudnorm</code>, converts to <code>yuv420p</code> + <code>+faststart</code>, strips draft metadata (<code>-map_metadata -1</code>), and writes atomically (refusing overwrite without <code>--overwrite</code>).</p>
    </td>
    <td width="50%" valign="top">
      <h3>🤖 4 Bundled Agent Skills</h3>
      <p>Install directly into <strong>Claude Code</strong> and <strong>OpenAI Codex</strong> with <code>clipproof install-skills --target all</code>. Supports Reels 9:16, TikTok 9:16, YouTube 16:9, or any custom <code>--rules rules.json</code>.</p>
    </td>
  </tr>
</table>

<br />

---

<div align="center">

<h2 id="features">Three steps from draft MP4 to publish-ready video.</h2>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/modes-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/modes-light.png">
  <img src="assets/modes-light.png" alt="ClipProof contact sheet, deterministic gate, and 2-pass -14 LUFS mastering in Light and Dark themes" width="100%" />
</picture>

</div>

<br />

---

<div align="center">

<h2 id="quick-start">Quick Start (With Included Sample Reel)</h2>

<p><strong>Prerequisites:</strong> Python 3.9+ and <code>ffmpeg</code> / <code>ffprobe</code> on <code>PATH</code> (<code>brew install ffmpeg</code> on macOS). Optional: <code>pip install Pillow</code> for timestamp badges.</p>

</div>

```bash
git clone https://github.com/marcusvinicius-io/ClipProof.git
cd ClipProof
pip install -e .

# 1. Verify FFmpeg/ffprobe availability
clipproof doctor

# 2. Run a plain-language QA report on the included sample clip (EN or PT-BR)
clipproof report examples/sample_broken_reel.mp4 --lang en
clipproof report examples/sample_broken_reel.mp4 --lang pt

# 3. Generate a 1-second contact sheet
clipproof sheet examples/sample_broken_reel.mp4 -o qa/sheet.jpg --interval 1.0 --cols 4

# 4. Trim before the 05.00s black gap, master audio to -14 LUFS, and re-check the gate
clipproof master examples/sample_broken_reel.mp4 -o final.mp4 --start 0 --end 4.9
clipproof gate final.mp4 --preset reels-9x16

# 5. Install all 4 Agent Skills for Claude Code / Codex
clipproof install-skills --target all
```

> [!NOTE]
> Mastering audio does not remove internal black gaps — fix internal black cuts in your editor first, then re-run `clipproof gate` to confirm compliance. Pass `--relative` to omit absolute local paths before sharing logs.

<br />

---

<details>
<summary><strong>For Developers — Presets, Exit Codes, Live Terminal Demo &amp; Tests</strong></summary>

<br />

### Built-in Presets (Override Any Key via `--rules custom.json`)

| Preset | Resolution | Pixel Format | FPS | Duration | Target Loudness | Max True Peak | Max Black |
|---|---|---|---|---|---|---|---|
| `reels-9x16` | `1080×1920` | `yuv420p` | `29–61` | `3–90s` | `-14.0 ± 2.5 LUFS` | `<= -1.0 dBTP` | `<= 0.4s` |
| `tiktok-9x16` | `1080×1920` | `yuv420p` | `29–61` | `5–180s` | `-14.0 ± 2.5 LUFS` | `<= -1.0 dBTP` | `<= 0.4s` |
| `youtube-16x9` | `1920×1080` | `yuv420p` | `23.5–61` | `5–7200s` | `-14.0 ± 2.5 LUFS` | `<= -1.0 dBTP` | `<= 0.8s` |

- **Exit `0`:** Passed (`publish_ready`), environment ready (`doctor`), or command succeeded.
- **Exit `1`:** QA gate failed (`blocked_qa`) or `doctor` found missing `ffmpeg`/`ffprobe`.
- **Exit `2`:** Invalid input/rules, symlink/hardlink/overwrite refusal, or FFmpeg detector/processing failure (a failed detector never passes as `0s`).

### Live FFmpeg Terminal Demo &amp; Pipeline Flowchart

<p align="center">
  <img src="assets/clipproof-demo.gif" alt="Live FFmpeg terminal demo of clipproof gate, master, and re-gate on sample_broken_reel.mp4" width="860" />
</p>

<p align="center">
  <img src="assets/workflow-flowchart.png" alt="ClipProof end-to-end video QA flowchart" width="100%" />
</p>

### Running Tests Locally

```bash
python3 -B -m unittest discover -s tests -v
```

Real FFmpeg integration tests verify black-frame detection, detector-crash handling (`exit 2`), `yuv444p` rejection, contact-sheet generation, overwrite protection, and 2-pass `-14 LUFS` mastering. See [CONTRIBUTING.md](CONTRIBUTING.md).

</details>

<br />

---

<div align="center">
  <p><strong>MIT License</strong> — see <a href="LICENSE">LICENSE</a></p>
  <p><sub>More free open-source tools by <a href="https://github.com/marcusvinicius-io">marcusvinicius-io</a>: <a href="https://github.com/marcusvinicius-io/LidAwake">LidAwake</a> &nbsp;·&nbsp; <a href="https://github.com/marcusvinicius-io/SmartBot">SmartBot</a> &nbsp;·&nbsp; <a href="https://github.com/marcusvinicius-io/AgentStack">AgentStack</a></sub></p>
</div>
