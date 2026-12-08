# -*- coding: utf-8 -*-
"""JSON-driven interface-level test runner with evidence output.

A case is a list of DUT operations plus expectations on the final state::

    {
      "id": "INT-01",
      "title": "cold reset: snapshot before init",
      "steps": [
        {"op": "reset", "args": {"kind": "cold"}},
        {"op": "snapshot"},
        {"op": "init"},
        {"op": "integrity_check"}
      ],
      "expect": [
        {"path": "result_slot.0", "equals": 0},
        {"path": "error_cbk", "equals": null},
        {"path": "regs.RSTSTAT", "equals": 0}
      ]
    }

Assertions live on interface artifacts (result slot, error callback, register
readback, snapshot validity), never on private internals. Fault injection is
only a stimulus; it is not the assertion target.
"""
from __future__ import annotations

import json
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from .dut import SafetyDut


@dataclass
class CaseResult:
    case_id: str
    title: str
    passed: bool
    steps: list[dict]
    expected: dict
    actual: dict
    failures: list[str]
    duration_ms: float

    def as_dict(self) -> dict:
        return {
            "id": self.case_id,
            "title": self.title,
            "passed": self.passed,
            "steps": self.steps,
            "expected": self.expected,
            "actual": self.actual,
            "failures": list(self.failures),
            "duration_ms": round(self.duration_ms, 3),
        }


@dataclass
class SuiteResult:
    suite: str
    results: list[CaseResult]
    passed: bool
    duration_ms: float

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if not r.passed)

    def as_dict(self) -> dict:
        return {
            "suite": self.suite,
            "passed": self.passed,
            "total": self.total,
            "failed": self.failed,
            "duration_ms": round(self.duration_ms, 3),
            "cases": [r.as_dict() for r in self.results],
        }


def resolve(state: dict, path: str):
    """Resolve ``result_slot.0`` / ``regs.RSTSTAT`` / ``snapshot_valid``."""
    cur = state
    for part in path.split("."):
        if cur is None:
            return None
        if isinstance(cur, dict):
            cur = cur.get(part)
        elif isinstance(cur, list):
            try:
                cur = cur[int(part)]
            except (ValueError, IndexError):
                return None
        else:
            return None
    return cur


def run_case(case: dict) -> CaseResult:
    started = time.perf_counter()
    dut = SafetyDut()
    steps_log: list[dict] = []
    failures: list[str] = []

    try:
        for step in case.get("steps", []):
            op = step.get("op")
            args = step.get("args") or {}
            method = getattr(dut, op, None) if isinstance(op, str) else None
            if method is None:
                raise ValueError(f"unknown op: {op!r}")
            result = method(**args) if args else method()
            steps_log.append({"op": op, "args": args, "result": result})
    except Exception as exc:  # noqa: BLE001 - a broken case must fail loudly
        failures.append(f"step error: {type(exc).__name__}: {exc}")

    state = dut.state()
    expected = {e["path"]: e.get("equals") for e in case.get("expect", [])}
    actual = {path: resolve(state, path) for path in expected}
    for path, want in expected.items():
        got = actual[path]
        if got != want:
            failures.append(f"{path}: expected {want!r}, got {got!r}")

    return CaseResult(
        case_id=str(case.get("id", "<no-id>")),
        title=str(case.get("title", "")),
        passed=not failures,
        steps=steps_log,
        expected=expected,
        actual=actual,
        failures=failures,
        duration_ms=(time.perf_counter() - started) * 1000.0,
    )


def run_spec(spec: dict) -> SuiteResult:
    started = time.perf_counter()
    results = [run_case(case) for case in spec.get("cases", [])]
    return SuiteResult(
        suite=str(spec.get("suite", "interface-level suite")),
        results=results,
        passed=all(r.passed for r in results),
        duration_ms=(time.perf_counter() - started) * 1000.0,
    )


def junit_xml(suite: SuiteResult) -> str:
    root = ET.Element(
        "testsuite",
        {
            "name": suite.suite,
            "tests": str(suite.total),
            "failures": str(suite.failed),
            "errors": "0",
            "time": f"{suite.duration_ms / 1000.0:.3f}",
        },
    )
    for case in suite.results:
        tc = ET.SubElement(
            root,
            "testcase",
            {
                "classname": suite.suite,
                "name": case.case_id,
                "time": f"{case.duration_ms / 1000.0:.3f}",
            },
        )
        if not case.passed:
            failure = ET.SubElement(tc, "failure", {"message": "; ".join(case.failures)})
            failure.text = "\n".join(case.failures)
    ET.indent(root)
    return ET.tostring(root, encoding="unicode")


def evidence_markdown(suite: SuiteResult) -> str:
    lines: list[str] = []
    lines.append(f"# {suite.suite} — test evidence")
    lines.append("")
    lines.append(f"- Result: **{'PASS' if suite.passed else 'FAIL'}** ({suite.total - suite.failed}/{suite.total} passed)")
    lines.append(f"- Duration: {suite.duration_ms:.1f} ms")
    lines.append("")
    lines.append("| Case | Title | Verdict | Duration (ms) |")
    lines.append("|---|---|---|---|")
    for r in suite.results:
        verdict = "PASS" if r.passed else "FAIL"
        lines.append(f"| {r.case_id} | {r.title} | {verdict} | {r.duration_ms:.1f} |")
    lines.append("")
    lines.append("## Case details")
    for r in suite.results:
        lines.append("")
        lines.append(f"### {r.case_id} — {r.title}")
        lines.append("")
        steps = " → ".join(f"{s['op']}({json.dumps(s['args'], ensure_ascii=False)})" if s["args"] else s["op"] for s in r.steps)
        lines.append(f"- Steps: {steps}")
        lines.append(f"- Expected: `{json.dumps(r.expected, ensure_ascii=False, sort_keys=True)}`")
        lines.append(f"- Actual: `{json.dumps(r.actual, ensure_ascii=False, sort_keys=True)}`")
        lines.append(f"- Verdict: **{'PASS' if r.passed else 'FAIL'}**")
        if r.failures:
            for msg in r.failures:
                lines.append(f"  - {msg}")
    lines.append("")
    return "\n".join(lines)


def write_suite_reports(suite: SuiteResult, outdir: str | Path) -> dict[str, Path]:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    paths = {
        "markdown": out / "evidence.md",
        "json": out / "evidence.json",
        "junit": out / "junit.xml",
    }
    paths["markdown"].write_text(evidence_markdown(suite), encoding="utf-8")
    paths["json"].write_text(json.dumps(suite.as_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    paths["junit"].write_text(junit_xml(suite), encoding="utf-8")
    return paths
