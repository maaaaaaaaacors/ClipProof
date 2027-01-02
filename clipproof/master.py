"""Clean 2-pass EBU R128 loudness mastering (default -14.0 LUFS, TP <= -1.0 dBTP) + metadata strip.

Measures loudness on the exact trimmed window using the requested target before pass 2,
refuses overwriting the input file or existing output files (unless `overwrite=True`),
writes atomically via a temporary file, and strips user tags via `-map_metadata -1`.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any

from .inspect_video import (
    VideoInspectionError,
    analyze_loudness,
    assert_distinct_paths,
    probe_streams,
    require_binary,
)


def master_video(
    video: Path,
    output: Path,
    target_lufs: float = -14.0,
    true_peak_dbtp: float = -1.0,
    lra: float = 11.0,
    start_s: float | None = None,
    end_s: float | None = None,
    fps: int | None = None,
    strip_metadata: bool = True,
    overwrite: bool = False,
    relative_path: bool = False,
) -> dict[str, Any]:
    """Run deterministic 2-pass loudnorm mastering and export a clean MP4 atomically."""
    for name, val in (("target_lufs", target_lufs), ("true_peak_dbtp", true_peak_dbtp), ("lra", lra)):
        if not (isinstance(val, (int, float)) and math.isfinite(val)):
            raise VideoInspectionError(f"{name} must be a finite number")
    if start_s is not None and (not math.isfinite(start_s) or start_s < 0):
        raise VideoInspectionError("start_s must be a finite number >= 0")
    if end_s is not None and (not math.isfinite(end_s) or end_s <= (start_s or 0.0)):
        raise VideoInspectionError("end_s must be a finite number > start_s")
    if fps is not None and (type(fps) is not int or fps <= 0):
        raise VideoInspectionError("fps must be a positive integer")

    ffmpeg = require_binary("ffmpeg")
    meta = probe_streams(video)
    src = Path(meta["resolved_file"])
    assert_distinct_paths(src, output)
    dst = output.resolve()
    if dst.exists() and not overwrite:
        raise VideoInspectionError(f"output file already exists (pass --overwrite to replace): {output}")

    # Pass 1 measures the exact trimmed window using the requested targets
    loud = (
        analyze_loudness(
            src,
            start_s=start_s,
            end_s=end_s,
            target_lufs=target_lufs,
            true_peak_dbtp=true_peak_dbtp,
            lra=lra,
        )
        if meta["has_audio"]
        else None
    )

    dst.parent.mkdir(parents=True, exist_ok=True)
    suffix = dst.suffix or ".mp4"
    fd, tmp_name = tempfile.mkstemp(prefix=".clipproof-tmp-", suffix=suffix, dir=str(dst.parent))
    os.close(fd)
    tmp_dst = Path(tmp_name)

    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src)]

    vf_parts: list[str] = []
    af_parts: list[str] = []
    if start_s is not None or end_s is not None:
        trim_args: list[str] = []
        if start_s is not None:
            trim_args.append(f"start={start_s:.3f}")
        if end_s is not None:
            trim_args.append(f"end={end_s:.3f}")
        trim_expr = ":".join(trim_args)
        vf_parts.append(f"trim={trim_expr},setpts=PTS-STARTPTS")
        af_parts.append(f"atrim={trim_expr},asetpts=PTS-STARTPTS")

    if fps is not None:
        vf_parts.append(f"fps={fps}")
    vf_parts.append("format=yuv420p")
    cmd += ["-vf", ",".join(vf_parts)]

    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-color_range", "tv", "-movflags", "+faststart"]

    mode = "video_only"
    if meta["has_audio"]:
        if loud and loud.get("integrated_lufs") is not None:
            raw = loud["raw"]
            af_parts.append(
                f"loudnorm=I={target_lufs}:TP={true_peak_dbtp}:LRA={lra}"
                f":measured_I={raw['input_i']}:measured_TP={raw['input_tp']}"
                f":measured_LRA={raw['input_lra']}:measured_thresh={raw['input_thresh']}"
                f":offset={raw.get('target_offset', '0.0')}:linear=true"
            )
            mode = "2pass_loudnorm"
        else:
            af_parts.append(f"loudnorm=I={target_lufs}:TP={true_peak_dbtp}:LRA={lra}")
            mode = "1pass_loudnorm_fallback"
        cmd += ["-af", ",".join(af_parts), "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]

    if strip_metadata:
        cmd += ["-map_metadata", "-1"]

    cmd.append(str(tmp_dst))

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not tmp_dst.is_file():
            raise VideoInspectionError(f"ffmpeg mastering failed: {proc.stderr.strip()}")
        if overwrite:
            os.replace(tmp_dst, dst)
        else:
            try:
                os.link(tmp_dst, dst)
            except FileExistsError as exc:
                raise VideoInspectionError(
                    f"output file already exists (pass --overwrite to replace): {output}"
                ) from exc
    finally:
        if tmp_dst.exists():
            tmp_dst.unlink()

    after_loud = (
        analyze_loudness(dst, target_lufs=target_lufs, true_peak_dbtp=true_peak_dbtp, lra=lra)
        if meta["has_audio"]
        else None
    )
    after_meta = probe_streams(dst)
    return {
        "input": video.name if relative_path else str(src),
        "output": output.name if relative_path else str(dst),
        "audio_mode": mode,
        "target_lufs": target_lufs,
        "target_true_peak_dbtp": true_peak_dbtp,
        "duration_s": after_meta["duration_s"],
        "before_lufs": loud["integrated_lufs"] if loud else None,
        "after_lufs": after_loud["integrated_lufs"] if after_loud else None,
        "after_true_peak_dbtp": after_loud["true_peak_dbtp"] if after_loud else None,
        "stripped_metadata": strip_metadata,
        "next_step": "Re-run `clipproof gate` on the output to verify full QA compliance.",
    }
