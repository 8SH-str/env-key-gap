import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p = Path(tmp.name)
        self.src = self.p / "app.py"
        self.env = self.p / ".env.example"
        self.env.write_text("A=hidden_fixture", encoding="utf8")

    def check(self, code, *flags, path=None):
        proc = subprocess.run([sys.executable, "-I", ROOT / "scripts/check.py",
                               path or self.p, *flags], capture_output=True, text=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        self.assertNotIn("hidden_fixture", proc.stdout + proc.stderr)
        return proc.stdout

    def test_demo(self):
        self.assertEqual(json.loads(self.check(1, path=ROOT / "examples/demo")),
                         json.loads((ROOT / "examples/expected.json").read_text()))

    def test_clean(self):
        self.src.write_text('import os\nos.environ["B"]="x"\n# os.getenv("C")\nos.getenv("A")')
        (self.p / ".env").write_bytes(b"\xff")
        self.check(0)

    def test_alias_stub(self):
        self.src.write_text('from os import environ as e, getenv as g\ng(key="B")\ne["B"]\ne.get("C")')
        self.assertEqual(self.check(1, "--stub"), "B=\nC=\n")

    def test_dynamic_duplicate(self):
        self.env.write_text("\ufeffexport A = 1\nA=2", encoding="utf8")
        self.src.write_text("import os as s\ns.getenv(name)")
        result = json.loads(self.check(1))
        self.assertEqual(result["duplicates"], ["A"])
        self.assertEqual(result["unresolved"][0]["line"], 2)

    def test_empty_template(self):
        self.env.write_bytes(b"")
        self.src.write_text("raise RuntimeError()")
        self.check(0)

    def test_invalid_source(self):
        self.src.write_text("hidden_fixture = (")
        self.assertEqual(self.check(2), "")

    def test_invalid_template(self):
        self.src.write_text("pass")
        self.env.write_text("hidden_fixture")
        self.check(2)

    def test_no_source(self):
        self.check(2)

    def test_no_template(self):
        self.src.write_text("pass")
        self.env.unlink()
        self.check(2)

    def test_exclusions(self):
        (self.p / ".venv").mkdir()
        (self.p / ".venv/bad.py").write_bytes(b"\xff")
        self.src.write_text('import os\nos.getenv("bad-key")')
        self.assertEqual(len(json.loads(self.check(1))["unresolved"]), 1)
