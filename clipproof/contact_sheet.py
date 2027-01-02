"""Dense visual contact-sheet generator for multimodal AI agent video QA.

Extracts evenly spaced frames every `interval_s` seconds (up to `max_frames`)
and stitches them into one grid image (timestamp badges via optional Pillow, or
pure FFmpeg `tile` fallback with zero extra Python packages).
"""

from __future__ import annotations

import math
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any

from .inspect_video import VideoInspectionError, assert_distinct_paths, probe_streams, require_binary

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def _try_stitch_pillow(
    frame_paths: list[tuple[float, Path]],
    out_path: Path,
    cols: int,
    tile_w: int,
) -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False

    if not frame_paths:
        return False

    first = Image.open(frame_paths[0][1]).convert("RGB")
    fw, fh = first.size
    tile_h = max(1, int(round(tile_w * (fh / max(1, fw)))))
    pad = 10
    header_h = 46
    rows = math.ceil(len(frame_paths) / cols)
    canvas_w = cols * (tile_w + pad) + pad
    canvas_h = header_h + rows * (tile_h + pad) + pad

    canvas = Image.new("RGB", (canvas_w, canvas_h), (13, 17, 26))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    for fp in ("/System/Library/Fonts/SFNSMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"):
        if Path(fp).exists():
            try:
                font = ImageFont.truetype(fp, 16)
                break
            except Exception:
                pass

    draw.text((pad, 14), f"ClipProof Dense QA Sheet  •  {len(frame_paths)} frames", fill=(241, 245, 249), font=font)

    for idx, (ts, fpath) in enumerate(frame_paths):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_w + pad)
        y = header_h + pad + r * (tile_h + pad)
        tile = Image.open(fpath).convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        canvas.paste(tile, (x, y))
        label = f"{ts:05.2f}s"
        draw.rectangle([x + 6, y + 6, x + 84, y + 30], fill=(10, 14, 24))
        draw.text((x + 12, y + 10), label, fill=(34, 211, 238), font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, quality=92)
    return True


def build_contact_sheet(
    video: Path,
    out_path: Path,
    interval_s: float = 1.0,
    cols: int = 5,
    tile_w: int = 240,
    max_frames: int = 120,
    overwrite: bool = False,
    relative_path: bool = False,
) -> dict[str, Any]:
    """Generate a dense contact sheet at fixed intervals so LLMs can visually audit sampled frames."""
    if not (isinstance(interval_s, (int, float)) and math.isfinite(interval_s) and interval_s > 0):
        raise VideoInspectionError("interval_s must be a finite number > 0")
    if type(cols) is not int or not (1 <= cols <= 12):
        raise VideoInspectionError("cols must be an integer between 1 and 12")
    if type(tile_w) is not int or not (80 <= tile_w <= 1080):
        raise VideoInspectionError("tile_w must be an integer between 80 and 1080")
    if type(max_frames) is not int or not (1 <= max_frames <= 300):
        raise VideoInspectionError("max_frames must be an integer between 1 and 300")
    if out_path.suffix.lower() not in IMAGE_SUFFIXES:
        raise VideoInspectionError(f"output path must be an image ({sorted(IMAGE_SUFFIXES)}), got '{out_path.suffix}'")

    ffmpeg = require_binary("ffmpeg")
    meta = probe_streams(video)
    src_path = Path(meta["resolved_file"])
    assert_distinct_paths(src_path, out_path)
    dst_path = out_path.resolve()
    if dst_path.exists() and not overwrite:
        raise VideoInspectionError(f"output image already exists (pass --overwrite to replace): {out_path}")

    duration = max(0.05, meta["duration_s"])
    timestamps: list[float] = []
    t = 0.0
    truncated = False
    while t < duration:
        if len(timestamps) >= max_frames:
            truncated = True
            break
        timestamps.append(round(t, 3))
        t += interval_s
    if not timestamps:
        timestamps = [0.0]

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        extracted: list[tuple[float, Path]] = []
        for idx, ts in enumerate(timestamps):
            frame_file = tmp_dir / f"f_{idx:04d}.jpg"
            proc = subprocess.run(
                [
                    ffmpeg, "-hide_banner", "-loglevel", "error",
                    "-ss", f"{ts:.3f}", "-i", meta["file"],
                    "-frames:v", "1", "-q:v", "3", str(frame_file),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0 and frame_file.is_file():
                extracted.append((ts, frame_file))

        if not extracted:
            raise VideoInspectionError("failed to extract any frames from video")

        stitched_with = "pillow_with_timestamps"
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".clipproof-sheet-", suffix=dst_path.suffix, dir=str(dst_path.parent))
        os.close(fd)
        tmp_img = Path(tmp_name)
        try:
            if not _try_stitch_pillow(extracted, tmp_img, cols=cols, tile_w=tile_w):
                stitched_with = "ffmpeg_tile_no_timestamps"
                rows = math.ceil(len(extracted) / cols)
                proc = subprocess.run(
                    [
                        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                        "-framerate", "1", "-i", str(tmp_dir / "f_%04d.jpg"),
                        "-vf", f"scale={tile_w}:-2,tile={cols}x{rows}:padding=6:color=0x0d111a",
                        "-frames:v", "1", str(tmp_img),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if proc.returncode != 0 or not tmp_img.is_file():
                    raise VideoInspectionError(f"ffmpeg tile stitch failed: {proc.stderr.strip()}")
            if overwrite:
                os.replace(tmp_img, dst_path)
            else:
                try:
                    os.link(tmp_img, dst_path)
                except FileExistsError as exc:
                    raise VideoInspectionError(
                        f"output image already exists (pass --overwrite to replace): {out_path}"
                    ) from exc
        finally:
            if tmp_img.exists():
                tmp_img.unlink()

    return {
        "video": video.name if relative_path else str(src_path),
        "output": out_path.name if relative_path else str(dst_path),
        "frames": len(extracted),
        "interval_s": interval_s,
        "truncated_at_max_frames": truncated,
        "timestamps": [ts for ts, _ in extracted],
        "renderer": stitched_with,
    }
