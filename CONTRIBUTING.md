# Contributing to ClipProof

Contributions are welcome — especially new platform presets, subtitle burn-in QA checks, freeze-frame detection, and agent hook integrations.

## Principles
1. **Zero required pip dependencies.** ClipProof runs on stock Python 3.9+ and system `ffmpeg`/`ffprobe` (Pillow is optional for timestamp labels on contact sheets).
2. **Real FFmpeg tests.** Every bug fix or check should include a synthetic FFmpeg test verifying both passing and failing clips.
3. **Fail closed on unsafe paths.** Never use `shell=True` and never follow symlinks blindly.

## Running Tests

```bash
python3 -B -m unittest discover -s tests -v
```
