# -*- coding: utf-8 -*-
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from stkit.gate import Exemption, GateConfig, Thresholds, evaluate  # noqa: E402
from stkit.lcov import Branch, FileCoverage  # noqa: E402


def make_file(path, lines, functions=None, branches=None):
    return FileCoverage(
        path=path,
        lines=dict(lines),
        functions=dict(functions or {}),
        branches=list(branches or []),
    )


class GateTests(unittest.TestCase):
    def test_exemption_excludes_line_from_effective_denominator(self):
        files = {"src/a.c": make_file("src/a.c", {1: 1, 2: 0, 3: 1})}
        config = GateConfig(
            thresholds=Thresholds(line=100, function=100, branch=100),
            exemptions=[Exemption(file="src/a.c", lines=(2,), reason="defensive")],
        )
        result = evaluate(files, config)
        self.assertTrue(result.passed)
        self.assertEqual(result.files[0].line_total, 2)
        self.assertEqual(result.files[0].line_pct, 100.0)
        self.assertEqual(result.files[0].line_exempt, 1)

    def test_branch_threshold_fails(self):
        files = {
            "src/a.c": make_file(
                "src/a.c",
                {1: 1},
                branches=[Branch(1, 0, 0, 1), Branch(1, 0, 1, 0)],
            )
        }
        result = evaluate(files, GateConfig(thresholds=Thresholds(line=100, function=100, branch=100)))
        self.assertFalse(result.passed)
        self.assertTrue(any("branch" in f for f in result.failures))

    def test_per_file_override(self):
        files = {
            "src/a.c": make_file(
                "src/a.c",
                {1: 1},
                branches=[Branch(1, 0, 0, 1), Branch(1, 0, 1, 0)],
            )
        }
        config = GateConfig(
            thresholds=Thresholds(line=100, function=100, branch=100),
            overrides={"src/a.c": Thresholds(line=100, function=100, branch=40)},
        )
        result = evaluate(files, config)
        # The file passes under its override, but the global total still
        # enforces 100% — overrides never silently relax the aggregate gate.
        self.assertTrue(result.files[0].passed)
        self.assertEqual(result.files[0].thresholds.branch, 40)
        self.assertFalse(result.passed)

    def test_global_threshold_can_be_relaxed(self):
        files = {
            "src/a.c": make_file(
                "src/a.c",
                {1: 1},
                branches=[Branch(1, 0, 0, 1), Branch(1, 0, 1, 0)],
            )
        }
        config = GateConfig(thresholds=Thresholds(line=100, function=100, branch=40))
        self.assertTrue(evaluate(files, config).passed)

    def test_missing_exemption_line_warns(self):
        files = {"src/a.c": make_file("src/a.c", {1: 1})}
        config = GateConfig(exemptions=[Exemption(file="src/a.c", lines=(99,), reason="x")])
        result = evaluate(files, config)
        self.assertTrue(any("not present" in w for w in result.warnings))

    def test_total_threshold(self):
        files = {
            "a.c": make_file("a.c", {1: 1}),
            "b.c": make_file("b.c", {1: 0}),
        }
        result = evaluate(files, GateConfig(thresholds=Thresholds(line=100, function=100, branch=100)))
        self.assertFalse(result.passed)
        self.assertEqual(result.totals.line_pct, 50.0)


if __name__ == "__main__":
    unittest.main()
