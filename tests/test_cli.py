# -*- coding: utf-8 -*-
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from stkit.cli import main  # noqa: E402


class CliTests(unittest.TestCase):
    def test_cov_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = main(
                [
                    "cov",
                    "--lcov",
                    str(REPO / "examples" / "lcov" / "integrity.info"),
                    "--config",
                    str(REPO / "examples" / "gate.json"),
                    "--out",
                    tmp,
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue((Path(tmp) / "coverage.md").exists())
            self.assertTrue((Path(tmp) / "coverage.html").exists())

    def test_cov_fail_on_strict_branch(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = main(
                [
                    "cov",
                    "--lcov",
                    str(REPO / "examples" / "lcov" / "integrity.info"),
                    "--config",
                    str(REPO / "examples" / "gate_strict.json"),
                    "--out",
                    tmp,
                ]
            )
            self.assertEqual(rc, 1)

    def test_run_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = main(
                [
                    "run",
                    "--spec",
                    str(REPO / "examples" / "specs" / "integrity_cases.json"),
                    "--out",
                    tmp,
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue((Path(tmp) / "junit.xml").exists())
            self.assertTrue((Path(tmp) / "evidence.md").exists())

    def test_run_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            rc = main(
                [
                    "run",
                    "--spec",
                    str(REPO / "examples" / "specs" / "integrity_cases_fail.json"),
                    "--out",
                    tmp,
                ]
            )
            self.assertEqual(rc, 1)

    def test_demo(self):
        old = os.getcwd()
        try:
            os.chdir(REPO)
            with tempfile.TemporaryDirectory() as tmp:
                rc = main(["demo", "--out", tmp])
                self.assertEqual(rc, 0)
                self.assertTrue((Path(tmp) / "coverage" / "coverage.md").exists())
                self.assertTrue((Path(tmp) / "evidence" / "evidence.md").exists())
        finally:
            os.chdir(old)


if __name__ == "__main__":
    unittest.main()
