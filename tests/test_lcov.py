# -*- coding: utf-8 -*-
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from stkit.lcov import FileCoverage, parse_lcov  # noqa: E402


class LcovParserTests(unittest.TestCase):
    def test_parse_basic_counts(self):
        text = "\n".join(
            [
                "TN:",
                "SF:src/a.c",
                "FN:1,foo",
                "FNDA:1,foo",
                "FN:10,bar",
                "FNDA:0,bar",
                "DA:1,1",
                "DA:2,0",
                "BRDA:1,0,0,1",
                "BRDA:1,0,1,-",
                "end_of_record",
            ]
        )
        files = parse_lcov(text)
        fc = files["src/a.c"]
        self.assertEqual(fc.line_total, 2)
        self.assertEqual(fc.line_hit, 1)
        self.assertEqual(fc.function_total, 2)
        self.assertEqual(fc.function_hit, 1)
        self.assertEqual(fc.branch_total, 2)
        self.assertEqual(fc.branch_hit, 1)

    def test_merge_same_file(self):
        text = "\n".join(
            [
                "SF:src/a.c",
                "DA:1,1",
                "DA:2,0",
                "end_of_record",
                "SF:src/a.c",
                "DA:2,1",
                "FNDA:1,foo",
                "end_of_record",
            ]
        )
        fc = parse_lcov(text)["src/a.c"]
        self.assertEqual(fc.lines[2], 1)
        self.assertEqual(fc.line_hit, 2)
        self.assertEqual(fc.function_hit, 1)

    def test_malformed_record_is_skipped(self):
        text = "\n".join(
            [
                "SF:src/a.c",
                "DA:not-a-number,1",
                "DA:1,1",
                "end_of_record",
            ]
        )
        fc = parse_lcov(text)["src/a.c"]
        self.assertEqual(fc.line_total, 1)
        self.assertEqual(fc.line_hit, 1)

    def test_unknown_lines_are_ignored(self):
        fc = FileCoverage(path="x.c")
        self.assertEqual(fc.line_total, 0)
        self.assertEqual(fc.branch_hit, 0)


if __name__ == "__main__":
    unittest.main()
