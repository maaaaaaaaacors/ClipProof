"""Pre-publish video QA gate with platform presets and deterministic exit codes.

Exit codes:
  0 -> Video passes every technical and audio/visual QA rule.
  1 -> One or more QA rules failed (exact failing rules & observed values returned).
  2 -> Invalid input, missing file, unknown preset, or malformed/non-finite rules JSON.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .inspect_video import VideoInspectionError, has_symlink_component, inspect_video

PRESETS: dict[str, dict[str, Any]] = {
    "reels-9x16": {
        "width": 1080,
        "height": 1920,
        "min_fps": 29.0,
        "max_fps": 61.0,
        "min_duration_s": 3.0,
        "max_duration_s": 90.0,
        "allowed_pix_fmts": ["yuv420p"],
        "require_audio": True,
        "target_lufs": -14.0,
        "lufs_tolerance": 2.5,
        "max_true_peak_dbtp": -1.0,
        "max_black_s": 0.4,
        "max_silence_ratio": 0.5,
        "max_audio_shortfall_s": 0.5,
        "disallow_metadata_tags": ["title", "artist", "comment"],
    },
    "tiktok-9x16": {
        "width": 1080,
        "height": 1920,
        "min_fps": 29.0,
        "max_fps": 61.0,
        "min_duration_s": 5.0,
        "max_duration_s": 180.0,
        "allowed_pix_fmts": ["yuv420p"],
        "require_audio": True,
        "target_lufs": -14.0,
        "lufs_tolerance": 2.5,
        "max_true_peak_dbtp": -1.0,
        "max_black_s": 0.4,
        "max_silence_ratio": 0.5,
        "max_audio_shortfall_s": 0.5,
        "disallow_metadata_tags": ["title", "artist", "comment"],
    },
    "youtube-16x9": {
        "width": 1920,
        "height": 1080,
        "min_fps": 23.5,
        "max_fps": 61.0,
        "min_duration_s": 5.0,
        "max_duration_s": 7200.0,
        "allowed_pix_fmts": ["yuv420p"],
        "require_audio": True,
        "target_lufs": -14.0,
        "lufs_tolerance": 2.5,
        "max_true_peak_dbtp": -1.0,
        "max_black_s": 0.8,
        "max_silence_ratio": 0.5,
        "max_audio_shortfall_s": 0.5,
    },
}

INT_KEYS = {"width", "height"}
FLOAT_KEYS = {
    "min_fps", "max_fps", "min_duration_s", "max_duration_s",
    "target_lufs", "lufs_tolerance", "max_true_peak_dbtp",
    "max_black_s", "max_silence_ratio", "max_audio_shortfall_s",
}
BOOL_KEYS = {"require_audio"}
LIST_STR_KEYS = {"disallow_metadata_tags", "allowed_pix_fmts"}
ALLOWED_RULE_KEYS = INT_KEYS | FLOAT_KEYS | BOOL_KEYS | LIST_STR_KEYS


def validate_rules(rules: dict[str, Any]) -> dict[str, Any]:
    if type(rules) is not dict or not rules:
        raise VideoInspectionError("rules must be a non-empty JSON object")
    for k, v in rules.items():
        if k not in ALLOWED_RULE_KEYS:
            raise VideoInspectionError(f"unknown rule key: '{k}'")
        if k in INT_KEYS:
            if type(v) is not int or v <= 0:
                raise VideoInspectionError(f"rule '{k}' must be a positive integer")
        elif k in FLOAT_KEYS:
            if type(v) not in (int, float) or not math.isfinite(float(v)):
                raise VideoInspectionError(f"rule '{k}' must be a finite number")
            if k in {"min_fps", "max_fps", "min_duration_s", "max_duration_s", "lufs_tolerance",
                     "max_black_s", "max_silence_ratio", "max_audio_shortfall_s"} and float(v) < 0:
                raise VideoInspectionError(f"rule '{k}' must be >= 0")
        elif k in BOOL_KEYS:
            if type(v) is not bool:
                raise VideoInspectionError(f"rule '{k}' must be a boolean")
        elif k in LIST_STR_KEYS:
            if type(v) is not list or not all(type(x) is str and x.strip() for x in v):
                raise VideoInspectionError(f"rule '{k}' must be a list of non-empty strings")
    return rules


def load_rules(preset: str | None = None, rules_file: Path | None = None) -> dict[str, Any]:
    rules: dict[str, Any] = {}
    if preset:
        if preset not in PRESETS:
            raise VideoInspectionError(f"unknown preset '{preset}'; valid: {sorted(PRESETS)}")
        rules.update(PRESETS[preset])
    if rules_file:
        if rules_file.is_symlink() or has_symlink_component(rules_file):
            raise VideoInspectionError(f"refusing symlink rules file: {rules_file}")
        if not rules_file.is_file():
            raise VideoInspectionError(f"rules file not found: {rules_file}")
        raw = json.loads(rules_file.read_text(encoding="utf-8"))
        if type(raw) is not dict:
            raise VideoInspectionError("rules file must contain a JSON object")
        rules.update(raw)
    if not rules:
        rules.update(PRESETS["reels-9x16"])
    return validate_rules(rules)


def evaluate_gate(video: Path, rules: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """Evaluate a video file against validated QA rules. Returns (exit_code, report)."""
    validate_rules(rules)
    report = inspect_video(video, deep=True)
    failures: list[dict[str, Any]] = []

    def _fail(check: str, expected: Any, observed: Any, detail: str) -> None:
        failures.append({"check": check, "expected": expected, "observed": observed, "detail": detail})

    if "width" in rules and report["width"] != rules["width"]:
        _fail("width", rules["width"], report["width"], f"expected width {rules['width']}px, got {report['width']}px")
    if "height" in rules and report["height"] != rules["height"]:
        _fail("height", rules["height"], report["height"], f"expected height {rules['height']}px, got {report['height']}px")
    if "min_fps" in rules and report["fps"] < float(rules["min_fps"]):
        _fail("min_fps", rules["min_fps"], report["fps"], f"fps {report['fps']} below minimum {rules['min_fps']}")
    if "max_fps" in rules and report["fps"] > float(rules["max_fps"]):
        _fail("max_fps", rules["max_fps"], report["fps"], f"fps {report['fps']} above maximum {rules['max_fps']}")
    if "min_duration_s" in rules and report["duration_s"] < float(rules["min_duration_s"]):
        _fail("min_duration_s", rules["min_duration_s"], report["duration_s"], "video shorter than minimum duration")
    if "max_duration_s" in rules and report["duration_s"] > float(rules["max_duration_s"]):
        _fail("max_duration_s", rules["max_duration_s"], report["duration_s"], "video longer than maximum duration")
    if "allowed_pix_fmts" in rules and report.get("pix_fmt") not in rules["allowed_pix_fmts"]:
        _fail(
            "allowed_pix_fmts",
            rules["allowed_pix_fmts"],
            report.get("pix_fmt"),
            f"pixel format '{report.get('pix_fmt')}' not in recommended list {rules['allowed_pix_fmts']}",
        )

    needs_audio_metrics = any(k in rules for k in ("target_lufs", "max_true_peak_dbtp", "max_audio_shortfall_s"))
    if (rules.get("require_audio") or needs_audio_metrics) and not report["has_audio"]:
        _fail("require_audio", True, False, "audio stream is missing")

    loud = report.get("loudness")
    if (rules.get("require_audio") or needs_audio_metrics) and report["has_audio"]:
        audio_info = report.get("audio") or {}
        audio_dur = audio_info.get("duration_s")
        if audio_dur is not None and "max_audio_shortfall_s" in rules:
            shortfall = round(report["duration_s"] - float(audio_dur), 3)
            if shortfall > float(rules["max_audio_shortfall_s"]):
                _fail(
                    "truncated_audio",
                    f"audio shortfall <= {rules['max_audio_shortfall_s']}s",
                    shortfall,
                    f"audio stream ends {shortfall}s before video ({audio_dur}s vs {report['duration_s']}s)",
                )
        if loud is None or loud.get("integrated_lufs") is None:
            _fail("loudness", rules.get("target_lufs"), None, "audio track appears silent or unreadable by loudnorm")
        else:
            if "target_lufs" in rules:
                tol = float(rules.get("lufs_tolerance", 2.0))
                obs_i = loud["integrated_lufs"]
                if abs(obs_i - float(rules["target_lufs"])) > tol:
                    _fail(
                        "integrated_lufs",
                        f"{rules['target_lufs']} ± {tol} LUFS",
                        obs_i,
                        f"integrated loudness {obs_i} LUFS outside target window",
                    )
            if "max_true_peak_dbtp" in rules and loud.get("true_peak_dbtp") is not None:
                obs_tp = loud["true_peak_dbtp"]
                if obs_tp > float(rules["max_true_peak_dbtp"]):
                    _fail(
                        "max_true_peak_dbtp",
                        f"<= {rules['max_true_peak_dbtp']} dBTP",
                        obs_tp,
                        f"true peak {obs_tp} dBTP exceeds ceiling (clipping risk)",
                    )

    if "disallow_metadata_tags" in rules:
        present = {t.lower() for t in report.get("metadata_tags", [])}
        disallowed_found = sorted(t for t in rules["disallow_metadata_tags"] if t.lower() in present)
        if disallowed_found:
            _fail(
                "disallow_metadata_tags",
                f"none of {rules['disallow_metadata_tags']}",
                disallowed_found,
                f"disallowed container metadata tags present: {disallowed_found}",
            )

    anomalies = report.get("anomalies", {})
    if "max_black_s" in rules and anomalies.get("black_total_s", 0.0) > float(rules["max_black_s"]):
        _fail(
            "max_black_s",
            f"<= {rules['max_black_s']}s",
            anomalies["black_total_s"],
            f"detected {anomalies['black_total_s']}s of black frames",
        )
    if "max_silence_ratio" in rules and report["duration_s"] > 0:
        ratio = round(anomalies.get("silence_total_s", 0.0) / report["duration_s"], 3)
        if ratio > float(rules["max_silence_ratio"]):
            _fail(
                "max_silence_ratio",
                f"<= {rules['max_silence_ratio']}",
                ratio,
                f"silent audio covers {int(ratio * 100)}% of video duration",
            )

    passed = len(failures) == 0
    return (0 if passed else 1), {
        "decision": "publish_ready" if passed else "blocked_qa",
        "passed": passed,
        "failure_count": len(failures),
        "failures": failures,
        "summary": {
            "resolution": f"{report['width']}x{report['height']}",
            "pix_fmt": report.get("pix_fmt", ""),
            "fps": report["fps"],
            "duration_s": report["duration_s"],
            "integrated_lufs": loud["integrated_lufs"] if loud else None,
            "true_peak_dbtp": loud["true_peak_dbtp"] if loud else None,
            "black_total_s": anomalies.get("black_total_s", 0.0),
            "black_segments": anomalies.get("black_segments", []),
            "metadata_tags": report.get("metadata_tags", []),
        },
    }


def format_human_report(video: Path, preset: str, code: int, result: dict[str, Any], lang: str = "pt") -> str:
    """Format a plain-language QA summary (Portuguese or English) with exact defect timestamps."""
    s = result["summary"]
    is_pt = lang == "pt"
    status = (
        "APROVADO (pronto para publicar)" if is_pt else "PASSED (publish ready)"
    ) if code == 0 else (
        f"BLOQUEADO ({result['failure_count']} problema(s) encontrado(s))"
        if is_pt
        else f"BLOCKED ({result['failure_count']} issue(s) found)"
    )
    lines = [
        f"ClipProof QA Report — {video.name} (preset: {preset})",
        f"{'Resultado' if is_pt else 'Decision'}: {status}",
        f"{'Formato' if is_pt else 'Format'}: {s['resolution']} | {s['fps']} fps | {s['duration_s']}s | {s['pix_fmt']}",
        f"{'Audio' if is_pt else 'Audio'}: {s['integrated_lufs']} LUFS | Peak {s['true_peak_dbtp']} dBTP",
        f"{'Tela preta' if is_pt else 'Black frames'}: {s['black_total_s']}s",
    ]
    if s.get("black_segments"):
        segs = ", ".join(f"{b['start_s']:.2f}s–{b['end_s']:.2f}s ({b['duration_s']:.2f}s)" for b in s["black_segments"])
        lines.append(f"  {'Trechos pretos' if is_pt else 'Black intervals'}: {segs}")
    if result["failures"]:
        lines.append("")
        lines.append("Problemas encontrados:" if is_pt else "Issues found:")
        pt_labels = {
            "width": "largura fora do padrão",
            "height": "altura fora do padrão",
            "min_fps": "FPS abaixo do mínimo",
            "max_fps": "FPS acima do máximo",
            "min_duration_s": "vídeo mais curto que o mínimo",
            "max_duration_s": "vídeo mais longo que o máximo",
            "allowed_pix_fmts": "formato de cor fora da lista recomendada",
            "require_audio": "faixa de áudio ausente",
            "truncated_audio": "áudio termina antes do vídeo",
            "loudness": "não foi possível medir o volume do áudio",
            "integrated_lufs": "volume fora da faixa alvo",
            "max_true_peak_dbtp": "pico de áudio acima do teto",
            "disallow_metadata_tags": "tags de rascunho presentes no arquivo",
            "max_black_s": "tela preta acima do limite",
            "max_silence_ratio": "silêncio excessivo no vídeo",
        }
        for idx, f in enumerate(result["failures"], 1):
            if is_pt:
                desc = pt_labels.get(f["check"], f["detail"])
                lines.append(f"  {idx}. [{f['check']}] {desc} (esperado: {f['expected']}, observado: {f['observed']})")
            else:
                lines.append(f"  {idx}. [{f['check']}] {f['detail']} (expected: {f['expected']}, observed: {f['observed']})")
        lines.append("")
        lines.append(
            "Proximo passo: corrija os cortes pretos/formato no editor ou rode `clipproof master <video> -o final.mp4` para audio/metadados, e rode o gate novamente."
            if is_pt
            else "Next step: fix internal black gaps in your editor or run `clipproof master <video> -o final.mp4` for audio/metadata, then re-run `clipproof gate`."
        )
    return "\n".join(lines)
