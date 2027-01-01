---
name: clipproof-sheet
description: "Generate a dense timestamped contact sheet (every 1s or 0.5s) so multimodal AI agents can visually audit every second of a video before approval."
---

# ClipProof Sheet — Dense Visual QA Contact Sheet

Never trust automated scene-cut detectors or blind renders alone. Generate a dense contact sheet and inspect it visually before shipping:

```sh
clipproof sheet path/to/video.mp4 -o qa/contact_sheet.jpg --interval 1.0 --cols 5
```

1. Open `qa/contact_sheet.jpg` and inspect every tile chronologically.
2. Check for frozen frames, broken aspect crops, clipped captions, abrupt visual glitches, or black transitions.
3. For fast-paced shorts (< 20s), re-run with `--interval 0.5`.
