from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from clipproof.gate import evaluate_gate, load_rules
from clipproof.inspect_video import VideoInspectionError, inspect_video

HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _make_clip(path: Path, width: int, height: int, fps: int, dur_s: float, color: str, volume: float) -> None:
    src_video = f"color=c={color}:s={width}x{height}:r={fps}:d={dur_s}" if color == "black" else f"testsrc2=size={width}x{height}:rate={fps}:duration={dur_s}"
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", src_video,
        "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={dur_s}",
        "-af", f"volume={volume}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", str(path),
    ]
    subprocess.run(cmd, check=True)


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe required")
class TestInspectAndGate(unittest.TestCase):
    def test_new_platform_presets_accept_matching_clips_and_reject_wrong_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for preset, width, height, duration in (
                ("youtube-shorts-9x16", 1080, 1920, 4.0),
                ("linkedin-16x9", 1920, 1080, 5.0),
            ):
                with self.subTest(preset=preset):
                    clip = Path(tmp) / f"{preset}.mp4"
                    _make_clip(clip, width, height, 30, duration, "testsrc", 2.2)
                    code, report = evaluate_gate(clip, load_rules(preset=preset))
                    self.assertEqual(code, 0, report)
                    other = "linkedin-16x9" if width < height else "youtube-shorts-9x16"
                    code, report = evaluate_gate(clip, load_rules(preset=other))
                    self.assertEqual(code, 1, report)
                    self.assertTrue(any(f["check"] == "width" for f in report["failures"]))

    def test_broken_clip_blocked_by_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.mp4"
            # Wrong aspect (640x360), pure black frames, quiet audio -> must fail multiple checks
            _make_clip(bad, 640, 360, 24, 3.0, color="black", volume=0.002)

            info = inspect_video(bad, deep=True)
            self.assertEqual(info["width"], 640)
            self.assertGreaterEqual(info["anomalies"]["black_total_s"], 2.0)

            code, rep = evaluate_gate(bad, load_rules(preset="reels-9x16"))
            self.assertEqual(code, 1)
            self.assertEqual(rep["decision"], "blocked_qa")
            checks = {f["check"] for f in rep["failures"]}
            self.assertIn("width", checks)
            self.assertIn("height", checks)
            self.assertIn("max_black_s", checks)

    def test_clean_clip_passes_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "good.mp4"
            _make_clip(good, 1080, 1920, 30, 4.0, color="testsrc", volume=2.2)

            code, rep = evaluate_gate(good, load_rules(preset="reels-9x16"))
            self.assertEqual(code, 0, rep)
            self.assertEqual(rep["decision"], "publish_ready")

    def test_symlink_input_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            real = Path(tmp) / "real.mp4"
            link = Path(tmp) / "link.mp4"
            _make_clip(real, 320, 240, 30, 1.0, color="testsrc", volume=0.2)
            link.symlink_to(real)
            with self.assertRaises(VideoInspectionError):
                inspect_video(link, deep=False)

    def test_disallowed_metadata_truncated_audio_and_invalid_rules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # 1. Disallowed metadata tag `title` must fail gate
            tagged = Path(tmp) / "tagged.mp4"
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30:duration=4.0",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=4.0",
                "-af", "volume=2.2", "-metadata", "title=draft_leak",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(tagged),
            ], check=True)
            code_t, rep_t = evaluate_gate(tagged, load_rules(preset="reels-9x16"))
            self.assertEqual(code_t, 1)
            self.assertTrue(any(f["check"] == "disallow_metadata_tags" for f in rep_t["failures"]))

            # 2. 6s video with only 1.5s audio must fail `truncated_audio`
            trunc = Path(tmp) / "trunc.mp4"
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30:duration=6.0",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1.5",
                "-af", "volume=2.2",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(trunc),
            ], check=True)
            code_a, rep_a = evaluate_gate(trunc, load_rules(preset="reels-9x16"))
            self.assertEqual(code_a, 1)
            self.assertTrue(any(f["check"] == "truncated_audio" for f in rep_a["failures"]))

            # 3. Malformed / NaN / wrong-type rules must raise VideoInspectionError (exit 2)
            for bad_patch in (
                {"max_black_s": "nan"},
                {"max_black_s": float("nan")},
                {"require_audio": []},
                {"min_fps": []},
                {"min_fps": "abc"},
            ):
                rules_file = Path(tmp) / "r.json"
                import json
                if bad_patch.get("max_black_s") != bad_patch.get("max_black_s"):
                    with self.assertRaises(VideoInspectionError):
                        evaluate_gate(tagged, bad_patch)
                else:
                    rules_file.write_text(json.dumps(bad_patch), encoding="utf-8")
                    with self.assertRaises(VideoInspectionError):
                        load_rules(preset="reels-9x16", rules_file=rules_file)


if __name__ == "__main__":
    unittest.main()
