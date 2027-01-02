"""Technical video inspection via ffprobe + FFmpeg (loudness, black frames, silence).

All subprocess calls use list arguments (never shell=True) and reject symlinks
(including ancestor symlinks) or missing files cleanly.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

BLACK_START_RE = re.compile(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)\s+black_duration:([0-9.]+)")
SILENCE_END_RE = re.compile(r"silence_end:\s*([0-9.]+)\s*\|\s*silence_duration:\s*([0-9.]+)")
LOUDNORM_JSON_RE = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.DOTALL)


class VideoInspectionError(ValueError):
    """Raised when a video file, rules file, path, or FFmpeg/ffprobe binary fails validation."""


def require_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise VideoInspectionError(f"required binary '{name}' not found in PATH")
    return path


def has_symlink_component(path: Path) -> bool:
    """Return True if path itself or any of its existing non-system parent components is a symlink."""
    cur = path
    if cur.is_symlink():
        return True
    # Stop before system root symlinks on macOS (/var -> /private/var, /tmp -> /private/tmp)
    abs_path = Path(os.path.abspath(str(path)))
    for parent in abs_path.parents:
        if str(parent) in {"/", "/var", "/tmp", "/etc"}:
            break
        if parent.is_symlink():
            return True
    return False


def assert_distinct_paths(src: Path, dst: Path) -> None:
    """Prevent overwriting the input file via identical path or hard link."""
    if dst.is_symlink() or has_symlink_component(dst):
        raise VideoInspectionError(f"refusing symlink destination path: {dst}")
    src_res = src.resolve()
    dst_res = dst.resolve()
    if src_res == dst_res:
        raise VideoInspectionError("output path must differ from input video path")
    if dst_res.exists() and os.path.samefile(src_res, dst_res):
        raise VideoInspectionError("output path refers to the same file (hard link) as input video")


def validate_input_video(video: Path) -> Path:
    if video.is_symlink() or has_symlink_component(video):
        raise VideoInspectionError(f"refusing symlink input video: {video}")
    resolved = video.resolve()
    if not resolved.is_file():
        raise VideoInspectionError(f"video file not found: {video}")
    return resolved


def _parse_fps(raw: str) -> float:
    if "/" in raw:
        num_s, den_s = raw.split("/", 1)
        den = float(den_s)
        return round(float(num_s) / den, 3) if den > 0 else 0.0
    return round(float(raw), 3) if raw else 0.0


def probe_streams(video: Path, relative_path: bool = False) -> dict[str, Any]:
    """Read container and stream metadata with ffprobe."""
    ffprobe = require_binary("ffprobe")
    target = validate_input_video(video)
    proc = subprocess.run(
        [ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(target)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise VideoInspectionError(f"ffprobe failed: {proc.stderr.strip() or 'invalid media'}")

    data = json.loads(proc.stdout)
    streams = data.get("streams", [])
    v_streams = [s for s in streams if s.get("codec_type") == "video"]
    a_streams = [s for s in streams if s.get("codec_type") == "audio"]
    if not v_streams:
        raise VideoInspectionError("no video stream found in file")

    vs = v_streams[0]
    fmt = data.get("format", {})
    width = int(vs.get("width") or 0)
    height = int(vs.get("height") or 0)
    duration = float(fmt.get("duration") or vs.get("duration") or 0.0)
    fps = _parse_fps(str(vs.get("avg_frame_rate") or vs.get("r_frame_rate") or "0/1"))
    aspect = round(width / height, 4) if height > 0 else 0.0

    audio_info: dict[str, Any] | None = None
    if a_streams:
        as0 = a_streams[0]
        a_dur_raw = as0.get("duration")
        a_dur = round(float(a_dur_raw), 3) if a_dur_raw is not None else None
        audio_info = {
            "codec": as0.get("codec_name", ""),
            "sample_rate": int(as0.get("sample_rate") or 0),
            "channels": int(as0.get("channels") or 0),
            "duration_s": a_dur,
        }

    return {
        "file": video.name if relative_path else str(target),
        "resolved_file": str(target),
        "width": width,
        "height": height,
        "aspect_ratio": aspect,
        "fps": fps,
        "duration_s": round(duration, 3),
        "video_codec": vs.get("codec_name", ""),
        "pix_fmt": vs.get("pix_fmt", ""),
        "has_audio": audio_info is not None,
        "audio": audio_info,
        "metadata_tags": sorted((fmt.get("tags") or {}).keys()),
    }


def analyze_loudness(
    video: Path,
    start_s: float | None = None,
    end_s: float | None = None,
    target_lufs: float = -14.0,
    true_peak_dbtp: float = -1.0,
    lra: float = 11.0,
) -> dict[str, Any] | None:
    """Measure integrated LUFS, true peak (dBTP), and LRA via FFmpeg loudnorm pass 1."""
    ffmpeg = require_binary("ffmpeg")
    target = validate_input_video(video)
    af_parts: list[str] = []
    if start_s is not None or end_s is not None:
        trim_args: list[str] = []
        if start_s is not None:
            trim_args.append(f"start={start_s:.3f}")
        if end_s is not None:
            trim_args.append(f"end={end_s:.3f}")
        af_parts.append("atrim=" + ":".join(trim_args))
        af_parts.append("asetpts=PTS-STARTPTS")
    af_parts.append(f"loudnorm=I={target_lufs}:TP={true_peak_dbtp}:LRA={lra}:print_format=json")

    cmd = [
        ffmpeg, "-hide_banner", "-nostats", "-vn",
        "-i", str(target),
        "-af", ",".join(af_parts),
        "-f", "null", "-",
    ]

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise VideoInspectionError(
            f"ffmpeg loudness analysis failed (exit {proc.returncode}): {proc.stderr.strip()[-240:]}"
        )
    matches = LOUDNORM_JSON_RE.findall(proc.stderr)
    if not matches:
        return None
    raw = json.loads(matches[-1])

    def _f(key: str) -> float | None:
        val = raw.get(key)
        if val in (None, "-inf", "inf", "nan"):
            return None
        try:
            return round(float(val), 2)
        except ValueError:
            return None

    return {
        "integrated_lufs": _f("input_i"),
        "true_peak_dbtp": _f("input_tp"),
        "lra_lu": _f("input_lra"),
        "threshold": _f("input_thresh"),
        "raw": raw,
    }


def detect_black_and_silence(
    video: Path,
    black_min_s: float = 0.25,
    silence_db: int = -45,
    silence_min_s: float = 0.8,
) -> dict[str, Any]:
    """Detect black frames and silent audio segments in one fast FFmpeg pass."""
    ffmpeg = require_binary("ffmpeg")
    target = validate_input_video(video)
    proc = subprocess.run(
        [
            ffmpeg, "-hide_banner", "-nostats", "-i", str(target),
            "-vf", f"blackdetect=d={black_min_s}:pix_th=0.10",
            "-af", f"silencedetect=noise={silence_db}dB:d={silence_min_s}",
            "-f", "null", "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise VideoInspectionError(
            f"ffmpeg black/silence detector failed (exit {proc.returncode}): {proc.stderr.strip()[-240:]}"
        )
    stderr = proc.stderr
    black_segments = [
        {"start_s": round(float(s), 3), "end_s": round(float(e), 3), "duration_s": round(float(d), 3)}
        for s, e, d in BLACK_START_RE.findall(stderr)
    ]
    silence_segments = [
        {"end_s": round(float(e), 3), "duration_s": round(float(d), 3)}
        for e, d in SILENCE_END_RE.findall(stderr)
    ]
    return {
        "black_segments": black_segments,
        "black_total_s": round(sum(b["duration_s"] for b in black_segments), 3),
        "silence_segments": silence_segments,
        "silence_total_s": round(sum(s["duration_s"] for s in silence_segments), 3),
    }


def inspect_video(video: Path, deep: bool = True, relative_path: bool = False) -> dict[str, Any]:
    """Full inspection report: stream metadata, loudness, black frames, and silence."""
    info = probe_streams(video, relative_path=relative_path)
    info.pop("resolved_file", None)
    if deep:
        info["loudness"] = analyze_loudness(video) if info["has_audio"] else None
        info["anomalies"] = detect_black_and_silence(video)
    return info
