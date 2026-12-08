# -*- coding: utf-8 -*-
"""Render a GateResult as Markdown, HTML and JSON."""
from __future__ import annotations

import html
import json
from pathlib import Path

from .gate import GateResult


def _verdict(passed: bool) -> str:
    return "PASS" if passed else "FAIL"


def coverage_markdown(result: GateResult, title: str = "Coverage gate") -> str:
    lines: list[str] = []
    lines.append(f"# {title} — {_verdict(result.passed)}")
    lines.append("")
    lines.append(
        f"Thresholds: line ≥ {result.thresholds.line:.0f}% · "
        f"function ≥ {result.thresholds.function:.0f}% · "
        f"branch ≥ {result.thresholds.branch:.0f}%"
    )
    lines.append("")
    lines.append("| File | Line | Function | Branch | Verdict |")
    lines.append("|---|---|---|---|---|")
    for f in result.files:
        lines.append(
            f"| {f.path} | {f.line_hit}/{f.line_total} ({f.line_pct:.2f}%) | "
            f"{f.function_hit}/{f.function_total} ({f.function_pct:.2f}%) | "
            f"{f.branch_hit}/{f.branch_total} ({f.branch_pct:.2f}%) | {_verdict(f.passed)} |"
        )
    t = result.totals
    lines.append(
        f"| **TOTAL** | {t.line_hit}/{t.line_total} ({t.line_pct:.2f}%) | "
        f"{t.function_hit}/{t.function_total} ({t.function_pct:.2f}%) | "
        f"{t.branch_hit}/{t.branch_total} ({t.branch_pct:.2f}%) | **{_verdict(result.passed)}** |"
    )
    lines.append("")
    lines.append(f"Exempted lines: {t.line_exempt} (reported, not hidden).")
    lines.append("")

    if result.failures:
        lines.append("## Failures")
        lines.append("")
        for msg in result.failures:
            lines.append(f"- {msg}")
        lines.append("")

    if result.exemptions:
        lines.append("## Exemptions")
        lines.append("")
        lines.append("| File | Lines | Reason | Owner |")
        lines.append("|---|---|---|---|")
        for ex in result.exemptions:
            lines.append(
                f"| {ex.file} | {', '.join(str(x) for x in ex.lines)} | {ex.reason} | {ex.owner or '-'} |"
            )
        lines.append("")

    if result.warnings:
        lines.append("## Warnings")
        lines.append("")
        for msg in result.warnings:
            lines.append(f"- {msg}")
        lines.append("")

    return "\n".join(lines)


def coverage_html(result: GateResult, title: str = "Coverage gate") -> str:
    def row(f) -> str:
        return (
            "<tr>"
            f"<td>{html.escape(f.path)}</td>"
            f"<td>{f.line_hit}/{f.line_total} ({f.line_pct:.2f}%)</td>"
            f"<td>{f.function_hit}/{f.function_total} ({f.function_pct:.2f}%)</td>"
            f"<td>{f.branch_hit}/{f.branch_total} ({f.branch_pct:.2f}%)</td>"
            f"<td class=\"{'ok' if f.passed else 'bad'}\">{_verdict(f.passed)}</td>"
            "</tr>"
        )

    failure_html = "".join(f"<li>{html.escape(m)}</li>" for m in result.failures) or "<li>none</li>"
    exemption_html = "".join(
        f"<tr><td>{html.escape(e.file)}</td><td>{', '.join(map(str, e.lines))}</td>"
        f"<td>{html.escape(e.reason)}</td><td>{html.escape(e.owner or '-')}</td></tr>"
        for e in result.exemptions
    ) or "<tr><td colspan=\"4\">none</td></tr>"
    warning_html = "".join(f"<li>{html.escape(m)}</li>" for m in result.warnings) or "<li>none</li>"

    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
body{{font-family:-apple-system,Segoe UI,Microsoft YaHei,sans-serif;margin:32px;color:#1a1a1a}}
h1{{font-size:22px}} table{{border-collapse:collapse;width:100%;margin:12px 0}}
th,td{{border:1px solid #d0d7de;padding:6px 10px;text-align:left;font-size:13px}}
th{{background:#f6f8fa}} .ok{{color:#1a7f37;font-weight:600}} .bad{{color:#cf222e;font-weight:600}}
code{{background:#f6f8fa;padding:1px 4px;border-radius:4px}}
</style></head><body>
<h1>{html.escape(title)} — <span class="{'ok' if result.passed else 'bad'}">{_verdict(result.passed)}</span></h1>
<p>Thresholds: line ≥ {result.thresholds.line:.0f}% · function ≥ {result.thresholds.function:.0f}% · branch ≥ {result.thresholds.branch:.0f}%</p>
<table><thead><tr><th>File</th><th>Line</th><th>Function</th><th>Branch</th><th>Verdict</th></tr></thead>
<tbody>{''.join(row(f) for f in result.files)}{row(result.totals)}</tbody></table>
<h2>Failures</h2><ul>{failure_html}</ul>
<h2>Exemptions</h2><table><thead><tr><th>File</th><th>Lines</th><th>Reason</th><th>Owner</th></tr></thead><tbody>{exemption_html}</tbody></table>
<h2>Warnings</h2><ul>{warning_html}</ul>
</body></html>
"""


def write_coverage_reports(result: GateResult, outdir: str | Path, title: str = "Coverage gate") -> dict[str, Path]:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    paths = {
        "markdown": out / "coverage.md",
        "html": out / "coverage.html",
        "json": out / "coverage.json",
    }
    paths["markdown"].write_text(coverage_markdown(result, title), encoding="utf-8")
    paths["html"].write_text(coverage_html(result, title), encoding="utf-8")
    paths["json"].write_text(json.dumps(result.as_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    return paths
