# -*- coding: utf-8 -*-
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from stkit.runner import junit_xml, resolve, run_spec  # noqa: E402


def suite_spec(expect_result=0):
    return {
        "suite": "demo",
        "cases": [
            {
                "id": "IT_01",
                "title": "cold reset",
                "steps": [
                    {"op": "reset", "args": {"kind": "cold"}},
                    {"op": "snapshot"},
                    {"op": "init"},
                    {"op": "integrity_check"},
                ],
                "expect": [{"path": "result_slot.0", "equals": expect_result}],
            }
        ],
    }


class RunnerTests(unittest.TestCase):
    def test_passing_suite(self):
        suite = run_spec(suite_spec(0))
        self.assertTrue(suite.passed)
        self.assertEqual(suite.total, 1)
        self.assertEqual(suite.failed, 0)

    def test_failing_suite(self):
        suite = run_spec(suite_spec(1))
        self.assertFalse(suite.passed)
        self.assertEqual(suite.failed, 1)
        self.assertIn("result_slot.0", suite.results[0].failures[0])

    def test_junit_contains_failure(self):
        xml = junit_xml(run_spec(suite_spec(1)))
        root = ET.fromstring(xml)
        self.assertEqual(root.attrib["tests"], "1")
        self.assertEqual(root.attrib["failures"], "1")
        self.assertIsNotNone(root.find("testcase/failure"))

    def test_unknown_op_fails_case(self):
        spec = {
            "suite": "bad",
            "cases": [{"id": "IT_bad", "steps": [{"op": "nope"}], "expect": []}],
        }
        suite = run_spec(spec)
        self.assertFalse(suite.passed)
        self.assertIn("step error", suite.results[0].failures[0])

    def test_resolve_nested(self):
        state = {"result_slot": [7, 8], "regs": {"RSTSTAT": 1}, "snapshot": None}
        self.assertEqual(resolve(state, "result_slot.0"), 7)
        self.assertEqual(resolve(state, "regs.RSTSTAT"), 1)
        self.assertIsNone(resolve(state, "snapshot.RSTSTAT"))
        self.assertIsNone(resolve(state, "missing.path"))


if __name__ == "__main__":
    unittest.main()
