---
name: clipproof-inspect
description: "Run an offline ffprobe + EBU R128 loudness + black-frame + silence X-ray on any video before editing or reviewing."
---

# ClipProof Inspect — Technical Video X-Ray

Before approving, cutting, or publishing an AI-generated or edited video, run:

```sh
clipproof inspect path/to/video.mp4
```

Check:
- Exact `width`, `height`, `fps`, `duration_s`, and `has_audio`.
- `loudness.integrated_lufs` (target `-14.0 LUFS` for Reels/TikTok/YouTube) and `true_peak_dbtp` (must stay `<= -1.0 dBTP` to prevent clipping).
- `anomalies.black_total_s` and `anomalies.silence_total_s` for dead frames or dropped audio.
