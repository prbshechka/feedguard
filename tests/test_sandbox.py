from pathlib import Path
import tempfile
import unittest
import subprocess
from unittest.mock import patch
from sandbox_lab.__main__ import run, execute

class SandboxTests(unittest.TestCase):
    def test_deterministic_scenarios(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = run(Path(tmp), 20)
        self.assertTrue(report["synthetic_only"])
        self.assertEqual(report["total"], 15)
        self.assertEqual(report["passed"], report["total"], report)

    def test_missing_findings_cannot_pass(self):
        with patch("sandbox_lab.__main__.subprocess.run",
                   return_value=subprocess.CompletedProcess([], 0, "{}", "")):
            report = execute("missing", ["audit", "ignored"], 0, {})
        self.assertFalse(report["passed"])

    def test_timeout_returns_failed_scenario(self):
        with patch("sandbox_lab.__main__.subprocess.run",
                   side_effect=subprocess.TimeoutExpired([], 120)):
            report = execute("timeout", ["audit", "ignored"], 0, {})
        self.assertFalse(report["passed"])
        self.assertIn("timed out", report["feed_error"])
