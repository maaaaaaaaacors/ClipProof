from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from clipproof.contact_sheet import build_contact_sheet
from clipproof.gate import evaluate_gate, load_rules
from clipproof.master import master_video

HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _make_loud_clip(path: Path) -> None:
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30:duration=4.5",
        "-f", "lavfi", "-i", "sine=frequency=520:sample_rate=48000:duration=4.5",
        "-af", "volume=0.05",
        "-metadata", "title=raw_draft_title",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", str(path),
    ]
    subprocess.run(cmd, check=True)


@unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe required")
class TestSheetAndMaster(unittest.TestCase):
    def test_contact_sheet_and_2pass_mastering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw.mp4"
            mastered = Path(tmp) / "mastered.mp4"
            sheet = Path(tmp) / "qa" / "sheet.jpg"
            _make_loud_clip(raw)

            # Raw clip is too quiet (-28 LUFS) -> gate blocks
            code_before, rep_before = evaluate_gate(raw, load_rules(preset="reels-9x16"))
            self.assertEqual(code_before, 1)
            self.assertTrue(any(f["check"] == "integrated_lufs" for f in rep_before["failures"]))

            # Generate dense contact sheet every 1s
            sh = build_contact_sheet(raw, sheet, interval_s=1.0, cols=5, tile_w=180)
            self.assertTrue(sheet.is_file())
            self.assertGreaterEqual(sh["frames"], 4)

            # Master to -14 LUFS / TP <= -1.0 dBTP + trim to 3.5s
            res = master_video(raw, mastered, target_lufs=-14.0, true_peak_dbtp=-1.0, start_s=0.0, end_s=3.5)
            self.assertEqual(res["audio_mode"], "2pass_loudnorm")
            self.assertIsNotNone(res["after_lufs"])
            self.assertAlmostEqual(res["after_lufs"], -14.0, delta=2.0)
            self.assertLessEqual(res["after_true_peak_dbtp"], -0.9)

            # Mastered clip now passes reels-9x16 gate cleanly
            code_after, rep_after = evaluate_gate(mastered, load_rules(preset="reels-9x16"))
            self.assertEqual(code_after, 0, rep_after)

    def test_hardlink_overwrite_and_trimmed_window_loudness(self) -> None:
        import os
        from clipproof.inspect_video import VideoInspectionError

        with tempfile.TemporaryDirectory() as tmp:
            # Video with 3.5s quiet audio followed by 3.5s very loud audio -> trimming 0..3.5s must measure 0..3.5s!
            mixed = Path(tmp) / "mixed.mp4"
            subprocess.run([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", "testsrc2=size=1080x1920:rate=30:duration=7.0",
                "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=7.0",
                "-af", "volume='if(lt(t,3.5),0.04,3.5)':eval=frame",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(mixed),
            ], check=True)

            # Hardlink pointing to same file must be refused by master
            hard = Path(tmp) / "hardlink.mp4"
            os.link(mixed, hard)
            with self.assertRaises(VideoInspectionError):
                master_video(mixed, hard)

            # Sheet refusing non-image output (e.g. .mp4)
            with self.assertRaises(VideoInspectionError):
                build_contact_sheet(mixed, mixed)

            # Trimming first 3.5s must normalize that quiet window accurately near -14 LUFS (not -42 LUFS!)
            trimmed_out = Path(tmp) / "trimmed.mp4"
            res = master_video(mixed, trimmed_out, target_lufs=-14.0, true_peak_dbtp=-1.0, start_s=0.0, end_s=3.5)
            self.assertIsNotNone(res["after_lufs"])
            self.assertAlmostEqual(res["after_lufs"], -14.0, delta=2.5)

            # Refusing to overwrite existing output without overwrite=True
            with self.assertRaises(VideoInspectionError):
                master_video(mixed, trimmed_out, target_lufs=-14.0)
            sheet_out = Path(tmp) / "s.jpg"
            build_contact_sheet(mixed, sheet_out, interval_s=2.0)
            with self.assertRaises(VideoInspectionError):
                build_contact_sheet(mixed, sheet_out, interval_s=2.0)
            # Explicit overwrite=True succeeds cleanly
            res_ov = build_contact_sheet(mixed, sheet_out, interval_s=2.0, overwrite=True)
            self.assertGreaterEqual(res_ov["frames"], 3)

    def test_concurrent_master_without_overwrite_only_allows_one_winner(self) -> None:
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp) / "raw.mp4"
            shared_out = Path(tmp) / "shared_final.mp4"
            _make_loud_clip(raw)
            repo_root = str(Path(__file__).resolve().parent.parent)
            p1 = subprocess.Popen(
                [sys.executable, "-B", "-m", "clipproof.cli", "master", str(raw), "-o", str(shared_out), "--start", "0", "--end", "3.5"],
                cwd=repo_root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            p2 = subprocess.Popen(
                [sys.executable, "-B", "-m", "clipproof.cli", "master", str(raw), "-o", str(shared_out), "--start", "0", "--end", "4.2"],
                cwd=repo_root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            out1, _ = p1.communicate(timeout=30)
            out2, _ = p2.communicate(timeout=30)
            codes = sorted([p1.returncode, p2.returncode])
            self.assertEqual(codes, [0, 2], f"expected exactly one winner (0) and one refusal (2), got {codes}\n1:{out1}\n2:{out2}")
            self.assertTrue(shared_out.is_file())


if __name__ == "__main__":
    unittest.main()
