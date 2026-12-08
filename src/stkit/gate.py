# -*- coding: utf-8 -*-
"""Coverage gate: thresholds + documented exemptions.

The gate deliberately keeps two numbers for every metric:

* raw        — what the toolchain measured (including exempted lines);
* effective  — what the gate is allowed to judge (exempted lines removed).

ISO 26262 does not allow silently deleting uncovered code. Exemptions must
carry a reason and are reported next to the verdict, so the evidence package
shows both the exception and the argument for it.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .lcov import FileCoverage

EPS = 1e-9


@dataclass(frozen=True)
class Thresholds:
    line: float = 100.0
    function: float = 100.0
    branch: float = 100.0

    @classmethod
    def from_dict(cls, data: dict | None) -> "Thresholds":
        data = data or {}
        return cls(
            line=float(data.get("line", 100.0)),
            function=float(data.get("function", 100.0)),
            branch=float(data.get("branch", 100.0)),
        )


@dataclass(frozen=True)
class Exemption:
    file: str
    lines: tuple[int, ...]
    reason: str
    owner: str = ""


@dataclass
class FileResult:
    path: str
    line_hit: int
    line_total: int
    line_exempt: int
    line_pct: float
    function_hit: int
    function_total: int
    function_pct: float
    branch_hit: int
    branch_total: int
    branch_pct: float
    thresholds: Thresholds
    passed: bool
    failures: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "path": self.path,
            "line": {"hit": self.line_hit, "total": self.line_total, "exempt": self.line_exempt, "pct": self.line_pct},
            "function": {"hit": self.function_hit, "total": self.function_total, "pct": self.function_pct},
            "branch": {"hit": self.branch_hit, "total": self.branch_total, "pct": self.branch_pct},
            "thresholds": {"line": self.thresholds.line, "function": self.thresholds.function, "branch": self.thresholds.branch},
            "passed": self.passed,
            "failures": list(self.failures),
        }


@dataclass
class GateResult:
    files: list[FileResult]
    totals: FileResult
    passed: bool
    failures: list[str]
    warnings: list[str]
    thresholds: Thresholds
    exemptions: list[Exemption]

    def as_dict(self) -> dict:
        return {
            "passed": self.passed,
            "thresholds": {"line": self.thresholds.line, "function": self.thresholds.function, "branch": self.thresholds.branch},
            "files": [f.as_dict() for f in self.files],
            "totals": self.totals.as_dict(),
            "failures": list(self.failures),
            "warnings": list(self.warnings),
            "exemptions": [
                {"file": e.file, "lines": list(e.lines), "reason": e.reason, "owner": e.owner}
                for e in self.exemptions
            ],
        }


@dataclass
class GateConfig:
    thresholds: Thresholds = field(default_factory=Thresholds)
    overrides: dict[str, Thresholds] = field(default_factory=dict)
    exemptions: list[Exemption] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict | None) -> "GateConfig":
        data = data or {}
        overrides = {
            str(path): Thresholds.from_dict(cfg)
            for path, cfg in (data.get("overrides") or {}).items()
        }
        exemptions = []
        for item in data.get("exemptions") or []:
            exemptions.append(
                Exemption(
                    file=str(item["file"]),
                    lines=tuple(int(x) for x in item.get("lines", [])),
                    reason=str(item.get("reason", "")),
                    owner=str(item.get("owner", "")),
                )
            )
        return cls(
            thresholds=Thresholds.from_dict(data.get("thresholds")),
            overrides=overrides,
            exemptions=exemptions,
        )


def _pct(hit: int, total: int) -> float:
    if total <= 0:
        return 100.0
    return round(hit * 100.0 / total, 2)


def _match_exemption(path: str, exemptions: list[Exemption]) -> Exemption | None:
    """Match by exact path, path suffix, or basename (in that order)."""
    norm = path.replace("\\", "/")
    for ex in exemptions:
        target = ex.file.replace("\\", "/")
        if norm == target or norm.endswith("/" + target):
            return ex
    base = Path(norm).name
    for ex in exemptions:
        if Path(ex.file.replace("\\", "/")).name == base:
            return ex
    return None


def _thresholds_for(path: str, config: GateConfig) -> Thresholds:
    if path in config.overrides:
        return config.overrides[path]
    base = Path(path.replace("\\", "/")).name
    for key, value in config.overrides.items():
        if Path(key.replace("\\", "/")).name == base:
            return value
    return config.thresholds


def evaluate(files: dict[str, FileCoverage], config: GateConfig | None = None) -> GateResult:
    config = config or GateConfig()
    file_results: list[FileResult] = []
    warnings: list[str] = []
    used_exemptions: set[int] = set()

    all_line_hit = all_line_total = 0
    all_function_hit = all_function_total = 0
    all_branch_hit = all_branch_total = 0

    for path in sorted(files):
        fc = files[path]
        ex = _match_exemption(path, config.exemptions)
        exempt_lines: set[int] = set()
        if ex is not None:
            used_exemptions.add(id(ex))
            for ln in ex.lines:
                if ln in fc.lines:
                    exempt_lines.add(ln)
                else:
                    warnings.append(f"{path}: exempted line {ln} not present in LCOV data")

        line_total_eff = fc.line_total - len(exempt_lines)
        line_hit_eff = sum(1 for ln, cnt in fc.lines.items() if ln not in exempt_lines and cnt > 0)
        line_pct = _pct(line_hit_eff, line_total_eff)
        function_pct = _pct(fc.function_hit, fc.function_total)
        branch_pct = _pct(fc.branch_hit, fc.branch_total)

        th = _thresholds_for(path, config)
        failures: list[str] = []
        if line_pct + EPS < th.line:
            failures.append(f"line {line_pct:.2f}% < {th.line:.2f}%")
        if function_pct + EPS < th.function:
            failures.append(f"function {function_pct:.2f}% < {th.function:.2f}%")
        if branch_pct + EPS < th.branch:
            failures.append(f"branch {branch_pct:.2f}% < {th.branch:.2f}%")

        file_results.append(
            FileResult(
                path=path,
                line_hit=line_hit_eff,
                line_total=line_total_eff,
                line_exempt=len(exempt_lines),
                line_pct=line_pct,
                function_hit=fc.function_hit,
                function_total=fc.function_total,
                function_pct=function_pct,
                branch_hit=fc.branch_hit,
                branch_total=fc.branch_total,
                branch_pct=branch_pct,
                thresholds=th,
                passed=not failures,
                failures=failures,
            )
        )

        all_line_hit += line_hit_eff
        all_line_total += line_total_eff
        all_function_hit += fc.function_hit
        all_function_total += fc.function_total
        all_branch_hit += fc.branch_hit
        all_branch_total += fc.branch_total

    global_th = config.thresholds
    totals = FileResult(
        path="TOTAL",
        line_hit=all_line_hit,
        line_total=all_line_total,
        line_exempt=sum(f.line_exempt for f in file_results),
        line_pct=_pct(all_line_hit, all_line_total),
        function_hit=all_function_hit,
        function_total=all_function_total,
        function_pct=_pct(all_function_hit, all_function_total),
        branch_hit=all_branch_hit,
        branch_total=all_branch_total,
        branch_pct=_pct(all_branch_hit, all_branch_total),
        thresholds=global_th,
        passed=True,
        failures=[],
    )
    for metric, pct, th in (
        ("line", totals.line_pct, global_th.line),
        ("function", totals.function_pct, global_th.function),
        ("branch", totals.branch_pct, global_th.branch),
    ):
        if pct + EPS < th:
            totals.failures.append(f"{metric} {pct:.2f}% < {th:.2f}%")
    totals.passed = not totals.failures

    failures = [f"{f.path}: {msg}" for f in file_results for msg in f.failures]
    failures.extend(totals.failures)
    for ex in config.exemptions:
        if id(ex) not in used_exemptions:
            warnings.append(f"exemption for {ex.file} did not match any LCOV file")

    return GateResult(
        files=file_results,
        totals=totals,
        passed=totals.passed and all(f.passed for f in file_results),
        failures=failures,
        warnings=warnings,
        thresholds=global_th,
        exemptions=list(config.exemptions),
    )
