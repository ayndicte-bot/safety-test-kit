# -*- coding: utf-8 -*-
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from stkit.dut import ERROR_INTEGRITY, RESULT_FAIL, RESULT_INVALID_SNAPSHOT, RESULT_PASS, SafetyDut  # noqa: E402


class SafetyDutTests(unittest.TestCase):
    def test_snapshot_before_init_passes(self):
        dut = SafetyDut()
        dut.reset("cold")
        dut.snapshot()
        dut.init()
        result = dut.integrity_check()
        self.assertEqual(result["result"], RESULT_PASS)
        self.assertIsNone(dut.error_cbk)
        self.assertEqual(dut.read("RSTSTAT"), 0)

    def test_fault_before_snapshot_detected(self):
        dut = SafetyDut()
        dut.reset("cold")
        dut.poke("SMU_AG", 0xDEADBEEF)
        dut.snapshot()
        dut.init()
        result = dut.integrity_check()
        self.assertEqual(result["result"], RESULT_FAIL)
        self.assertEqual(dut.error_cbk, ERROR_INTEGRITY)
        self.assertEqual(dut.result_slot[0], RESULT_FAIL)

    def test_snapshot_after_init_is_invalid(self):
        dut = SafetyDut()
        dut.reset("cold")
        dut.init()
        dut.snapshot()
        result = dut.integrity_check()
        self.assertEqual(result["result"], RESULT_INVALID_SNAPSHOT)
        self.assertEqual(dut.error_cbk, ERROR_INTEGRITY)

    def test_fault_after_snapshot_does_not_affect_integrity_check(self):
        dut = SafetyDut()
        dut.reset("cold")
        dut.snapshot()
        dut.poke("SMU_AG", 0xDEADBEEF)
        dut.init()
        result = dut.integrity_check()
        self.assertEqual(result["result"], RESULT_PASS)
        self.assertEqual(dut.read("SMU_AG"), 0xDEADBEEF)

    def test_reset_profiles(self):
        for kind, rststat in (("cold", 1), ("warm", 2), ("system", 4), ("application", 8)):
            dut = SafetyDut()
            dut.reset(kind)
            snap = dut.snapshot()
            self.assertEqual(snap["RSTSTAT"], rststat)

    def test_unknown_reset_kind(self):
        with self.assertRaises(ValueError):
            SafetyDut().reset("brownout")


if __name__ == "__main__":
    unittest.main()
