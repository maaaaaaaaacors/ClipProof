"""Unified CLI entrypoint for ClipProof."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
from typing import Sequence

from . import __version__
from .contact_sheet import build_contact_sheet
from .gate import PRESETS, evaluate_gate, format_human_report, load_rules
from .inspect_video import VideoInspectionError, inspect_video
from .installer import available_skills, install_skills
from .master import master_video


def _print_json(data: object) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clipproof",
        description="ClipProof — Offline video QA, dense contact sheets, and -14 LUFS mastering for AI agents.",
    )
    parser.add_argument("--version", action="version", version=f"clipproof {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # 1. inspect
    p_ins = sub.add_parser("inspect", help="Inspect resolution, FPS, loudness (LUFS/TP), black frames, and silence")
    p_ins.add_argument("video", type=Path)
    p_ins.add_argument("--fast", action="store_true", help="Skip loudness & black/silence pass (ffprobe only)")
    p_ins.add_argument("--relative", action="store_true", help="Report video filename instead of full path")

    # 2. sheet
    p_sh = sub.add_parser("sheet", help="Generate a dense timestamped contact sheet for multimodal LLM review")
    p_sh.add_argument("video", type=Path)
    p_sh.add_argument("-o", "--output", type=Path, required=True, help="Output JPG/PNG path")
    p_sh.add_argument("--interval", type=float, default=1.0, help="Seconds between frames (default: 1.0)")
    p_sh.add_argument("--cols", type=int, default=5, help="Columns in grid (default: 5)")
    p_sh.add_argument("--tile-width", type=int, default=240, help="Width of each tile in px (default: 240)")
    p_sh.add_argument("--max-frames", type=int, default=120, help="Max frames sampled into sheet (default: 120)")
    p_sh.add_argument("--overwrite", action="store_true", help="Overwrite an existing output image")
    p_sh.add_argument("--relative", action="store_true", help="Report filenames instead of full paths")

    # 3. gate
    p_gt = sub.add_parser("gate", help="Run pre-publish QA gate against platform preset or custom JSON rules")
    p_gt.add_argument("video", type=Path)
    p_gt.add_argument("--preset", choices=sorted(PRESETS), default="reels-9x16")
    p_gt.add_argument("--rules", type=Path, help="Optional JSON file overriding preset thresholds")

    # 4. report (human-friendly PT-BR / EN summary)
    p_rp = sub.add_parser("report", help="Run local QA gate and print a plain-language report (PT-BR or EN)")
    p_rp.add_argument("video", type=Path)
    p_rp.add_argument("--preset", choices=sorted(PRESETS), default="reels-9x16")
    p_rp.add_argument("--rules", type=Path, help="Optional JSON file overriding preset thresholds")
    p_rp.add_argument("--lang", choices=["pt", "en"], default="pt")

    # 5. master
    p_ms = sub.add_parser("master", help="Trim, normalize to -14 LUFS (2-pass EBU R128), and strip metadata")
    p_ms.add_argument("video", type=Path)
    p_ms.add_argument("-o", "--output", type=Path, required=True)
    p_ms.add_argument("--lufs", type=float, default=-14.0)
    p_ms.add_argument("--tp", type=float, default=-1.0)
    p_ms.add_argument("--start", type=float, default=None)
    p_ms.add_argument("--end", type=float, default=None)
    p_ms.add_argument("--fps", type=int, default=None)
    p_ms.add_argument("--keep-metadata", action="store_true")
    p_ms.add_argument("--overwrite", action="store_true", help="Overwrite an existing output video")
    p_ms.add_argument("--relative", action="store_true", help="Report filenames instead of full paths")

    # 5. install-skills
    p_sk = sub.add_parser("install-skills", help="Install 4 ClipProof Agent Skills into Claude Code / Codex")
    p_sk.add_argument("--target", choices=["claude", "codex", "agents", "all"], default="claude")
    p_sk.add_argument("--dir", type=Path, dest="custom_dir")
    p_sk.add_argument("--overwrite", action="store_true")

    # 6. doctor
    sub.add_parser("doctor", help="Check Python, FFmpeg/ffprobe, Pillow, and bundled Agent Skills")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "inspect":
            _print_json(inspect_video(args.video, deep=not args.fast, relative_path=args.relative))
            return 0
        if args.command == "sheet":
            _print_json(
                build_contact_sheet(
                    args.video,
                    args.output,
                    interval_s=args.interval,
                    cols=args.cols,
                    tile_w=args.tile_width,
                    max_frames=args.max_frames,
                    overwrite=args.overwrite,
                    relative_path=args.relative,
                )
            )
            return 0
        if args.command == "gate":
            rules = load_rules(preset=args.preset, rules_file=args.rules)
            code, report = evaluate_gate(args.video, rules)
            _print_json(report)
            return code
        if args.command == "report":
            rules = load_rules(preset=args.preset, rules_file=args.rules)
            code, report = evaluate_gate(args.video, rules)
            print(format_human_report(args.video, args.preset, code, report, lang=args.lang))
            return code
        if args.command == "master":
            _print_json(
                master_video(
                    args.video,
                    args.output,
                    target_lufs=args.lufs,
                    true_peak_dbtp=args.tp,
                    start_s=args.start,
                    end_s=args.end,
                    fps=args.fps,
                    strip_metadata=not args.keep_metadata,
                    overwrite=args.overwrite,
                    relative_path=args.relative,
                )
            )
            return 0
        if args.command == "install-skills":
            _print_json(install_skills(target=args.target, custom_dir=args.custom_dir, overwrite=args.overwrite))
            return 0
        if args.command == "doctor":
            has_pillow = False
            try:
                import PIL  # noqa: F401
                has_pillow = True
            except ImportError:
                pass
            ff_bin = shutil.which("ffmpeg")
            fp_bin = shutil.which("ffprobe")
            ready = bool(ff_bin and fp_bin)
            _print_json({
                "version": __version__,
                "python": sys.version.split()[0],
                "ffmpeg": ff_bin,
                "ffprobe": fp_bin,
                "ready": ready,
                "pillow_timestamps": has_pillow,
                "presets": sorted(PRESETS),
                "bundled_skills": available_skills(),
            })
            return 0 if ready else 1
    except (VideoInspectionError, json.JSONDecodeError, ValueError, FileNotFoundError) as exc:
        _print_json({"error": str(exc)})
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
