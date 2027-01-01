<div align="center">

<h1>
  <img src="assets/clipproof-icon.png" alt="ClipProof" width="60" valign="middle" /> ClipProof
</h1>

<p>
  <a href="https://github.com/maaaaaaaaacors/ClipProof/stargazers"><img src="https://img.shields.io/github/stars/maaaaaaaaacors/ClipProof?style=flat-square&color=8b5cf6&label=stars" alt="GitHub stars"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-10b981?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/python-3.9%2B-3b82f6?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/pip_dependencies-0-22d3ee?style=flat-square" alt="Zero Pip Dependencies">
  <img src="https://img.shields.io/badge/works_with-Claude_Code_%7C_Codex_%7C_FFmpeg-8b5cf6?style=flat-square" alt="Claude Code, Codex, FFmpeg">
</p>

<h2>Stop shipping AI videos your agent never actually checked.</h2>

<p>
  <strong>Open source. Zero required pip dependencies. 100% offline.</strong><br/>
  ClipProof gives AI video &amp; coding agents (Claude Code, OpenAI Codex, custom pipelines) an offline QA gate, dense timestamped contact sheets for multimodal vision review, black-frame &amp; silence detection, and 2-pass <code>-14 LUFS</code> EBU R128 mastering via FFmpeg—plus 4 bundled <code>SKILL.md</code> protocols.
</p>

<table>
<tr>
<td align="center" width="25%"><h3>0 pip deps</h3>Python 3.9+ &amp; FFmpeg<br><sub>Optional Pillow adds crisp timestamps</sub></td>
<td align="center" width="25%"><h3>5 Presets</h3>Reels · TikTok · YouTube · Shorts · LinkedIn<br><sub>Or pass custom JSON QA rules</sub></td>
<td align="center" width="25%"><h3>-14.0 LUFS</h3>2-pass EBU R128<br><sub>True Peak &lt;= -1.0 dBTP + clean metadata</sub></td>
<td align="center" width="25%"><h3>4 Skills</h3>installed in 1 command<br><sub>Claude Code · Codex · <code>.agents/skills</code></sub></td>
</tr>
</table>

<p>
  <strong><a href="#install-in-30-seconds">Install</a> · <a href="#the-problem-in-one-render">The Problem</a> · <a href="#features">Features</a> · <a href="#pipeline-flowchart">Pipeline</a> · <a href="#presets--exit-codes">Presets &amp; Exit Codes</a> · <a href="#works-great-with-smartbot">Companion Kit</a></strong>
</p>

<br/>

<img src="assets/clipproof-hero.png" alt="ClipProof 3D isometric editing console scanning a 9:16 vertical frame beside storyboard tiles and loudness waveform" width="900" />

</div>

---

## The Problem in One Render

Whether your pipeline renders videos with FFmpeg, Remotion, Blender, or AI generators (Veo, Sora, Kling, Runway), text-only agents are **blind to the final MP4**:

<table>
<tr>
<th width="50%">Blind video bot · "Exported final.mp4!"</th>
<th width="50%">ClipProof-equipped agent · Verified (exit 0)</th>
</tr>
<tr>
<td valign="top">

**You:** *"Render the 9:16 Reel at 30fps and get it ready to post."*

**Bot:**
> Done! `final.mp4` rendered with exit code 0.

**What actually shipped:**
- 1.8 seconds of dead black frames between cuts
- Audio at `-26 LUFS` or clipping past `+0.4 dBTP`
- Wrong resolution or `yuv444p` (black screen on iOS)
- Raw draft metadata tags left inside the container
- Agent never saw a single frame of the rendered video

</td>
<td valign="top">

**You:** *"Render the 9:16 Reel at 30fps and get it ready to post."*

**ClipProof workflow:**
1. **`clipproof inspect`** measures FPS, codec, LUFS, true peak, audio duration, black frames &amp; silence
2. **`clipproof sheet`** samples frames at fixed intervals (up to `--max-frames`, default 120; timestamp badges via optional Pillow) into 1 visual grid for your multimodal LLM to inspect
3. **`clipproof gate --preset reels-9x16`** blocks broken renders (`exit 1`) with exact failing checks—including truncated audio and disallowed tags (`title`/`artist`/`comment`)
4. **`clipproof master`** trims, measures pass-1 loudness on the exact trimmed window, runs 2-pass `-14 LUFS`, strips user metadata (`-map_metadata -1`), and then you re-run **`clipproof gate`** (`exit 0`)

</td>
</tr>
</table>

**Same generator. Same FFmpeg. Proof before publishing.**

---

## Features

<table>
<tr>
<td width="46%" valign="middle">

### Pre-Publish Video QA Gate

Run `clipproof gate` against built-in presets (`reels-9x16`, `tiktok-9x16`, `youtube-16x9`) or your own JSON rules. It exits `1` (`blocked_qa`) with exact expected vs. observed metrics whenever resolution, FPS, duration, loudness, true peak, black frames, or silence fail.

[Gate source](clipproof/gate.py) · [Skill →](clipproof/skills_data/clipproof-gate/SKILL.md)

</td>
<td width="54%">
  <img src="assets/feat-gate.png" alt="clipproof gate blocking a draft video with 3 exact defects and passing after mastering" width="100%" />
</td>
</tr>
<tr>
<td width="46%" valign="middle">

### Dense Visual QA Sheets for Multimodal LLMs

Never trust automated scene-cut detectors alone. `clipproof sheet` samples frames every `1.0s` (or `0.5s`, up to `--max-frames`, default `120`) into a single visual contact sheet—rendering crisp timestamp badges when Pillow is installed, or falling back to a pure FFmpeg `tile` grid with zero pip dependencies.

[Sheet source](clipproof/contact_sheet.py) · [Skill →](clipproof/skills_data/clipproof-sheet/SKILL.md)

</td>
<td width="54%">
  <img src="assets/feat-sheet.png" alt="clipproof sheet generating a dense 1-second contact sheet catching a black frame at 6 seconds" width="100%" />
</td>
</tr>
<tr>
<td width="46%" valign="middle">

### Full Technical X-Ray in One Command

`clipproof inspect` combines `ffprobe` metadata, EBU R128 integrated loudness / true peak measurement, black-frame detection, and silence detection into one clean JSON report—all offline with symlink rejection and zero `shell=True` calls.

[Inspector source](clipproof/inspect_video.py) · [Skill →](clipproof/skills_data/clipproof-inspect/SKILL.md)

</td>
<td width="54%">
  <img src="assets/feat-inspect.png" alt="clipproof inspect JSON report showing resolution, FPS, EBU R128 loudness, and zero anomalies" width="100%" />
</td>
</tr>
<tr>
<td width="46%" valign="middle">

### Broadcast-Clean 2-Pass `-14 LUFS` Mastering

When a draft fails loudness, true peak, duration, or user-metadata checks, `clipproof master` trims cleanly, measures pass-1 loudness on the **exact trimmed window**, runs linear **2-pass EBU R128 `loudnorm`** (`-14.0 LUFS`, `TP <= -1.0 dBTP`), encodes mobile-safe `yuv420p` + `+faststart`, strips user tags (`-map_metadata -1`), and refuses to overwrite your input (including via hard links or symlinks). Re-run `clipproof gate` afterward to confirm `publish_ready`.

[Master source](clipproof/master.py) · [Skill →](clipproof/skills_data/clipproof-master/SKILL.md)

</td>
<td width="54%">
  <img src="assets/feat-master.png" alt="clipproof master normalizing audio from -26.4 LUFS to -14.0 LUFS and stripping metadata" width="100%" />
</td>
</tr>
<tr>
<td width="46%" valign="middle">

### Plug Into Claude Code &amp; Codex in 10 Seconds

One command copies all 4 correlated video QA `SKILL.md` protocols directly into `~/.claude/skills/`, `~/.codex/skills/`, or `~/.agents/skills/`—ready for any coding or content-automation agent.

[Installer source](clipproof/installer.py) · [Install guide →](#install-in-30-seconds)

</td>
<td width="54%">
  <img src="assets/feat-skills.png" alt="clipproof install-skills installing all 4 ClipProof SKILL.md files" width="100%" />
</td>
</tr>
</table>

---

## Pipeline Flowchart

<p align="center">
  <img src="assets/workflow-flowchart.png" alt="ClipProof end-to-end video QA and mastering flowchart" width="100%" />
</p>

<details>
<summary>View interactive Mermaid flowchart</summary>

```mermaid
flowchart LR
    R["1. Raw Render"] --> I["2. clipproof inspect"]
    I --> S["3. clipproof sheet<br/>(dense 1s visual grid)"]
    S --> G{"4. clipproof gate"}
    G -- "Exit 0: publish_ready" --> OK["Verified Video Ready"]
    G -- "Exit 1: blocked_qa" --> M["5. clipproof master<br/>(2-pass -14 LUFS + strip metadata)"]
    M --> G
```

</details>

---

## Install in 30 Seconds

**Prerequisites:** Python 3.9+ and `ffmpeg` / `ffprobe` on your `PATH` (`brew install ffmpeg` on macOS, `apt install ffmpeg` on Ubuntu/Debian). Optional: `pip install Pillow` for timestamp badges on contact sheets (otherwise ClipProof falls back to pure FFmpeg `tile` stitching).

```bash
git clone https://github.com/maaaaaaaaacors/ClipProof.git
cd ClipProof
pip install -e .
clipproof doctor
```

*(Prefer zero installation? Replace `clipproof` with `python3 -m clipproof.cli` in any command below.)*

### Install the 4 Agent Skills

```bash
clipproof install-skills --target claude   # ~/.claude/skills/
clipproof install-skills --target codex    # ~/.codex/skills/
clipproof install-skills --target all      # Claude Code + Codex + ~/.agents/skills/
```

### Run the Full QA Loop on Any Video

```bash
# 1. Inspect technical specs, loudness, black frames, and silence
clipproof inspect draft.mp4

# 2. Generate a 1-second contact sheet for visual agent review
clipproof sheet draft.mp4 -o qa/sheet.jpg --interval 1.0 --cols 5

# 3. Run the pre-publish gate (reels-9x16 | tiktok-9x16 | youtube-16x9)
clipproof gate draft.mp4 --preset reels-9x16

# 4. Master audio to -14 LUFS / <= -1.0 dBTP and strip metadata
clipproof master draft.mp4 -o final.mp4 --lufs -14.0 --tp -1.0 --fps 30
clipproof gate final.mp4 --preset reels-9x16
```

---

## Presets &amp; Exit Codes

| Preset | Resolution | FPS | Duration | Target Loudness | Max True Peak | Max Black |
|---|---|---|---|---|---|---|
| `reels-9x16` | `1080×1920` | `29–61` | `3–90s` | `-14.0 ± 2.5 LUFS` | `<= -1.0 dBTP` | `<= 0.4s` |
| `tiktok-9x16` | `1080×1920` | `29–61` | `5–180s` | `-14.0 ± 2.5 LUFS` | `<= -1.0 dBTP` | `<= 0.4s` |
| `youtube-16x9` | `1920×1080` | `23.5–61` | `5–7200s` | `-14.0 ± 2.5 LUFS` | `<= -1.0 dBTP` | `<= 0.8s` |
| `youtube-shorts-9x16` | `1080×1920` | `29–61` | `3–60s` | `-14.0 ± 2.5 LUFS` | `<= -1.0 dBTP` | `<= 0.4s` |
| `linkedin-16x9` | `1920×1080` | `23.5–61` | `5–7200s` | `-14.0 ± 2.5 LUFS` | `<= -1.0 dBTP` | `<= 0.8s` |

Override any threshold with `--rules custom_rules.json`.

| Exit Code | Meaning |
|---|---|
| `0` | Passed (`publish_ready`), environment ready (`doctor`), or command succeeded |
| `1` | QA gate failed (`blocked_qa`) — inspect `failures[]` — or `doctor` found missing `ffmpeg`/`ffprobe` |
| `2` | Invalid input path, symlink/hardlink refused, missing FFmpeg binary, or malformed/non-finite rules JSON |

---

## Works Great With SmartBot

Running multi-agent workflows? Pair **ClipProof** (video QA gates) with **[SmartBot](https://github.com/maaaaaaaaacors/SmartBot)** (versioned agent memory, delivery contract verification, secret-safe impact tracing, and SHA-256 rollbacks).

---

## Tests &amp; Contributing

```bash
python3 -B -m unittest discover -s tests -v
```

Real FFmpeg integration tests generate synthetic clips in temporary directories to verify black-frame detection, silence/loudness failures, dense contact-sheet rendering, and 2-pass `-14 LUFS` mastering. See [CONTRIBUTING.md](CONTRIBUTING.md) to contribute.

## License

MIT — see [LICENSE](LICENSE).
