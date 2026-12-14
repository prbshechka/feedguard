from pathlib import Path
import tempfile
import unittest
from sandbox_lab.__main__ import run

class SandboxTests(unittest.TestCase):
    def test_deterministic_scenarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = run(Path(tmp), 20)
        self.assertTrue(report["synthetic_only"])
        self.assertEqual(report["total"], 15)
        self.assertEqual(report["passed"], report["total"], report)
