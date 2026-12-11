"""The validator must reject problems whose reference solution fails, duplicate titles and bad schemas."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]


class ValidatorTests(unittest.TestCase):
    def test_rejects_failing_duplicate_and_incomplete_problems(self):
        cands = json.loads((ROOT / "dsa/build/candidates.json").read_text())["problems"]
        good, broken, dup, thin = (json.loads(json.dumps(p)) for p in cands[:4])
        broken["solution"] = broken["solution"].replace("return", "return None and", 1)  # wrong answers
        dup["title"] = good["title"].upper()                                                # duplicate title (case-insensitive)
        thin["tests"] = thin["tests"][:2]                                                    # too few tests
        big = json.loads(json.dumps(cands[4]))
        big["tests"][0]["expected"] = 2**60                                                  # not exact in JavaScript
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "c.json").write_text(json.dumps({"problems": [good, broken, dup, thin, big], "rejected": []}))
            env = {**os.environ, "DSA_CANDIDATES": str(d / "c.json"), "DSA_OUT": str(d / "out"), "DSA_REPORT": str(d / "r.md")}
            proc = subprocess.run([sys.executable, str(ROOT / "dsa/validate.py")], env=env, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            index = json.loads((d / "out/index.json").read_text())
            self.assertEqual([p["id"] for p in index["problems"]], [good["id"]])
            report = (d / "r.md").read_text()
            self.assertIn("failed", report)
            self.assertIn("duplicate title", report)
            self.assertIn("2 tests (need 5-10)", report)
            self.assertIn("beyond ±2^53", report)


if __name__ == "__main__":
    unittest.main()
