---
name: clipproof-master
description: "Trim cleanly, normalize audio with 2-pass EBU R128 loudnorm (-14 LUFS / TP <= -1.0 dBTP), and strip container metadata via FFmpeg."
---

# ClipProof Master — Clean 2-Pass -14 LUFS Export

When a clip fails loudness, true peak, duration, or metadata checks, master it cleanly into a new output file (never overwrite the raw input in place):

```sh
clipproof master raw.mp4 -o mastered.mp4 --lufs -14.0 --tp -1.0 --fps 30
```

After mastering, always re-run `clipproof gate mastered.mp4` and visually inspect a fresh `clipproof sheet` before declaring done.
