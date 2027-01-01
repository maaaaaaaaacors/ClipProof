---
name: clipproof-gate
description: "Run a deterministic pre-publish video QA gate (exit 0/1/2) against Reels, TikTok, YouTube, or custom JSON rules before shipping."
---

# ClipProof Gate — Pre-Publish Video QA

Run the pre-publish gate before claiming a video render is ready:

```sh
clipproof gate path/to/final.mp4 --preset reels-9x16
```

- **Exit `0` (`publish_ready`):** Resolution, FPS, duration, loudness, true peak, black-frame ceiling, and silence ratio all pass. Follow up with `clipproof-sheet` visual inspection.
- **Exit `1` (`blocked_qa`):** Read `failures[]` and fix every reported defect (use `clipproof master` for loudness/trim fixes). Never declare a video ready while `gate` exits `1`.
- **Exit `2`:** Fix invalid input path, missing FFmpeg binary, or malformed rules JSON.
