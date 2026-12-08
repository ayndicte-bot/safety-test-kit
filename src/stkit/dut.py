# -*- coding: utf-8 -*-
"""A simulated safety DUT for interface-level test cases.

The model mirrors a typical firmware integrity check on an AURIX-like MCU:

* four reset classes (cold / warm / system / application) leave different
  initial values in the safety registers;
* a snapshot must be taken *before* ``init()``; ``init()`` writes RSTCON and
  clears RSTSTAT via RSTCON2.CLRC, so a late snapshot loses the reset cause;
* ``integrity_check()`` compares the snapshot with the expected profile; a
  mismatch is reported through the result slot and the error callback
  ``0x0000E001``, which stands in for a failure report chain.

The model is deliberately small and clean-room: no customer code, register
map, or case IDs are reproduced. It exists to demonstrate test design and
tooling, not to model any specific product.
"""
from __future__ import annotations

from dataclasses import dataclass

RESULT_PASS = 0
RESULT_FAIL = 1
RESULT_INVALID_SNAPSHOT = 2
ERROR_INTEGRITY = 0x0000E001

PROFILES: dict[str, dict[str, int]] = {
    "cold": {"RSTSTAT": 0x00000001, "SMU_AG": 0xA5A50000, "STMEM": 0x12345678, "MTU": 0x0F0F0F0F},
    "warm": {"RSTSTAT": 0x00000002, "SMU_AG": 0x5A5A0000, "STMEM": 0x87654321, "MTU": 0xF0F0F0F0},
    "system": {"RSTSTAT": 0x00000004, "SMU_AG": 0x11112222, "STMEM": 0x33334444, "MTU": 0x55556666},
    "application": {"RSTSTAT": 0x00000008, "SMU_AG": 0xAAAABBBB, "STMEM": 0xCCCCDDDD, "MTU": 0xEEEEFFFF},
}


@dataclass
class SafetyDut:
    """Small register-level model with reset profiles and an integrity snapshot."""

    regs: dict[str, int] = None  # type: ignore[assignment]
    reset_cause: str = "cold"
    initialized: bool = False
    snapshot_data: dict[str, int] | None = None
    snapshot_valid: bool = False
    snapshot_after_init: bool = False
    result_slot: list[int] = None  # type: ignore[assignment]
    error_cbk: int | None = None

    def __post_init__(self) -> None:
        self.regs = {}
        self.result_slot = [0, 0, 0, 0]
        self.reset("cold")

    # -- stimulus ------------------------------------------------------
    def reset(self, kind: str = "cold") -> None:
        if kind not in PROFILES:
            raise ValueError(f"unknown reset kind: {kind}")
        self.regs = dict(PROFILES[kind])
        self.reset_cause = kind
        self.initialized = False
        self.snapshot_data = None
        self.snapshot_valid = False
        self.snapshot_after_init = False
        self.result_slot = [0, 0, 0, 0]
        self.error_cbk = None

    def poke(self, reg: str, value: int) -> None:
        if reg not in self.regs:
            raise KeyError(reg)
        self.regs[reg] = int(value)

    def init(self) -> None:
        """Simulate MCU init: clear the reset status after capturing it."""
        self.initialized = True
        self.regs["RSTSTAT"] = 0

    # -- observation ---------------------------------------------------
    def snapshot(self) -> dict[str, int]:
        self.snapshot_data = dict(self.regs)
        if self.initialized:
            self.snapshot_valid = False
            self.snapshot_after_init = True
        else:
            self.snapshot_valid = True
            self.snapshot_after_init = False
        return dict(self.snapshot_data)

    def read(self, reg: str) -> int | None:
        return self.regs.get(reg)

    def integrity_check(self) -> dict:
        if self.snapshot_data is None or not self.snapshot_valid:
            self.result_slot[0] = RESULT_INVALID_SNAPSHOT
            self.error_cbk = ERROR_INTEGRITY
            return {"result": RESULT_INVALID_SNAPSHOT, "error": ERROR_INTEGRITY, "mismatch": ["snapshot_invalid"]}

        expected = PROFILES[self.reset_cause]
        mismatch = [k for k, v in expected.items() if self.snapshot_data.get(k) != v]
        if mismatch:
            self.result_slot[0] = RESULT_FAIL
            self.error_cbk = ERROR_INTEGRITY
            return {"result": RESULT_FAIL, "error": ERROR_INTEGRITY, "mismatch": mismatch}

        self.result_slot[0] = RESULT_PASS
        self.error_cbk = None
        return {"result": RESULT_PASS, "error": None, "mismatch": []}

    def state(self) -> dict:
        return {
            "reset_cause": self.reset_cause,
            "initialized": self.initialized,
            "snapshot_valid": self.snapshot_valid,
            "snapshot_after_init": self.snapshot_after_init,
            "snapshot": dict(self.snapshot_data) if self.snapshot_data is not None else None,
            "result_slot": list(self.result_slot),
            "error_cbk": self.error_cbk,
            "regs": dict(self.regs),
        }
