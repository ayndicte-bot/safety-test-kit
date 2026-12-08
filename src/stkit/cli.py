# -*- coding: utf-8 -*-
"""Command line interface: ``stkit cov`` / ``stkit run`` / ``stkit demo``."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .gate import GateConfig, evaluate
from .lcov import load_lcov
from .report import write_coverage_reports
from .runner import run_spec, write_suite_reports


def _cmd_cov(args: argparse.Namespace) -> int:
    files = load_lcov(args.lcov)
    if not files:
        print(f"error: no coverage records in {args.lcov}", file=sys.stderr)
        return 2
    config = GateConfig()
    if args.config:
        config = GateConfig.from_dict(json.loads(Path(args.config).read_text(encoding="utf-8")))
    result = evaluate(files, config)
    paths = write_coverage_reports(result, args.out, args.title)

    t = result.totals
    print(f"Coverage gate: {'PASS' if result.passed else 'FAIL'}")
    print(
        f"TOTAL line {t.line_hit}/{t.line_total} ({t.line_pct:.2f}%)  "
        f"function {t.function_hit}/{t.function_total} ({t.function_pct:.2f}%)  "
        f"branch {t.branch_hit}/{t.branch_total} ({t.branch_pct:.2f}%)"
    )
    if result.failures:
        for msg in result.failures:
            print(f"  FAIL {msg}")
    for label, path in paths.items():
        print(f"  {label}: {path}")
    return 0 if result.passed else 1


def _cmd_run(args: argparse.Namespace) -> int:
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    suite = run_spec(spec)
    paths = write_suite_reports(suite, args.out)
    print(f"Suite: {suite.suite} - {'PASS' if suite.passed else 'FAIL'} ({suite.total - suite.failed}/{suite.total})")
    for case in suite.results:
        if not case.passed:
            print(f"  FAIL {case.case_id}: {'; '.join(case.failures)}")
    for label, path in paths.items():
        print(f"  {label}: {path}")
    return 0 if suite.passed else 1


def _cmd_demo(args: argparse.Namespace) -> int:
    examples = Path(args.examples)
    required = [
        examples / "lcov" / "integrity.info",
        examples / "gate.json",
        examples / "specs" / "integrity_cases.json",
    ]
    missing = [str(p) for p in required if not p.exists()]
    if missing:
        print("error: demo fixtures not found (run from the repository root):", file=sys.stderr)
        for p in missing:
            print(f"  missing {p}", file=sys.stderr)
        return 2

    out = Path(args.out)
    print("== coverage gate ==")
    cov_rc = _cmd_cov(
        argparse.Namespace(
            lcov=str(required[0]),
            config=str(required[1]),
            out=str(out / "coverage"),
            title="Firmware integrity coverage gate",
        )
    )
    print("== interface-level tests ==")
    run_rc = _cmd_run(
        argparse.Namespace(
            spec=str(required[2]),
            out=str(out / "evidence"),
        )
    )
    if cov_rc == 0 and run_rc == 0:
        print(f"\ndemo OK - reports under {out}")
        return 0
    print("\ndemo FAILED", file=sys.stderr)
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stkit", description="Safety-critical test evidence toolkit")
    parser.add_argument("--version", action="version", version=f"stkit {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    cov = sub.add_parser("cov", help="evaluate an LCOV file against a coverage gate")
    cov.add_argument("--lcov", required=True, help="path to a gcov/lcov .info file")
    cov.add_argument("--config", help="gate config JSON (thresholds / overrides / exemptions)")
    cov.add_argument("--out", default="reports/coverage", help="output directory")
    cov.add_argument("--title", default="Coverage gate", help="report title")
    cov.set_defaults(func=_cmd_cov)

    run = sub.add_parser("run", help="run JSON interface-level cases against the simulated DUT")
    run.add_argument("--spec", required=True, help="path to a suite JSON file")
    run.add_argument("--out", default="reports/evidence", help="output directory")
    run.set_defaults(func=_cmd_run)

    demo = sub.add_parser("demo", help="run the bundled coverage + interface-test examples")
    demo.add_argument("--examples", default="examples", help="fixtures directory")
    demo.add_argument("--out", default="reports", help="output directory")
    demo.set_defaults(func=_cmd_demo)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
