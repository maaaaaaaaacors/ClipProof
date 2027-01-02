from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from clipproof.cli import main


class TestCLIAndSkills(unittest.TestCase):
    def _run(self, *args: str) -> tuple[int, dict]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(list(args))
        return code, json.loads(buf.getvalue())

    def test_doctor_and_install_skills(self) -> None:
        code, doc = self._run("doctor")
        self.assertEqual(code, 0)
        self.assertEqual(len(doc["bundled_skills"]), 4)
        self.assertIn("reels-9x16", doc["presets"])

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skills"
            code2, inst = self._run("install-skills", "--dir", str(dest))
            self.assertEqual(code2, 0)
            self.assertEqual(len(inst["installed"]), 4)
            self.assertTrue((dest / "clipproof-gate" / "SKILL.md").is_file())

    def test_missing_video_returns_exit_2(self) -> None:
        code, err = self._run("inspect", "/nonexistent/video-does-not-exist.mp4")
        self.assertEqual(code, 2)
        self.assertIn("error", err)

    def test_malformed_rules_json_returns_exit_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bad_rules = Path(tmp) / "bad.json"
            bad_rules.write_text("[]", encoding="utf-8")
            code, err = self._run("gate", str(bad_rules), "--rules", str(bad_rules))
            self.assertEqual(code, 2)
            self.assertIn("error", err)


if __name__ == "__main__":
    unittest.main()
