# -*- coding: utf-8 -*-
"""Minimal LCOV parser.

Supports the subset emitted by gcov/lcov for C/C++::

    SF:<source file>
    FN:<line>,<name>
    FNDA:<count>,<name>
    DA:<line>,<count>[,<checksum>]
    BRDA:<line>,<block>,<branch>,<taken|-> 
    end_of_record

Only line / function / branch data is retained; LF/LH/BRF/BRH are
recomputed from the records so multiple runs can be merged safely.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Branch:
    line: int
    block: int
    branch: int
    taken: int | None  # None == "-" (branch not executed)


@dataclass
class FileCoverage:
    path: str
    lines: dict[int, int] = field(default_factory=dict)
    functions: dict[str, int] = field(default_factory=dict)
    branches: list[Branch] = field(default_factory=list)

    # -- merge ---------------------------------------------------------
    def merge(self, other: "FileCoverage") -> None:
        for line, count in other.lines.items():
            self.lines[line] = self.lines.get(line, 0) + count
        for name, count in other.functions.items():
            self.functions[name] = self.functions.get(name, 0) + count
        self.branches.extend(other.branches)

    # -- totals --------------------------------------------------------
    @property
    def line_total(self) -> int:
        return len(self.lines)

    @property
    def line_hit(self) -> int:
        return sum(1 for c in self.lines.values() if c > 0)

    @property
    def function_total(self) -> int:
        return len(self.functions)

    @property
    def function_hit(self) -> int:
        return sum(1 for c in self.functions.values() if c > 0)

    @property
    def branch_total(self) -> int:
        return len(self.branches)

    @property
    def branch_hit(self) -> int:
        return sum(1 for b in self.branches if b.taken is not None and b.taken > 0)


def _merge_into(files: dict[str, FileCoverage], fc: FileCoverage) -> None:
    if fc.path in files:
        files[fc.path].merge(fc)
    else:
        files[fc.path] = fc


def parse_lcov(text: str) -> dict[str, FileCoverage]:
    """Parse LCOV text into ``{source_path: FileCoverage}``.

    Malformed numeric records are skipped instead of aborting the whole
    report: a partial gate is still useful, and the caller can inspect the
    resulting totals. (A strict mode can be added later.)
    """
    files: dict[str, FileCoverage] = {}
    current: FileCoverage | None = None

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("SF:"):
            if current is not None:
                _merge_into(files, current)
            current = FileCoverage(path=line[3:].strip())
            continue
        if current is None:
            continue
        if line == "end_of_record":
            _merge_into(files, current)
            current = None
            continue

        try:
            if line.startswith("FN:"):
                body = line[3:]
                lineno, _, name = body.partition(",")
                int(lineno)  # validate
                if name:
                    current.functions.setdefault(name, 0)
            elif line.startswith("FNDA:"):
                body = line[5:]
                count, _, name = body.partition(",")
                if name:
                    current.functions[name] = current.functions.get(name, 0) + int(count)
            elif line.startswith("DA:"):
                parts = line[3:].split(",")
                if len(parts) >= 2:
                    current.lines[int(parts[0])] = current.lines.get(int(parts[0]), 0) + int(parts[1])
            elif line.startswith("BRDA:"):
                parts = line[5:].split(",")
                if len(parts) >= 4:
                    taken = None if parts[3] == "-" else int(parts[3])
                    current.branches.append(
                        Branch(line=int(parts[0]), block=int(parts[1]), branch=int(parts[2]), taken=taken)
                    )
        except ValueError:
            # Skip a malformed record; keep what we already parsed.
            continue

    if current is not None:
        _merge_into(files, current)
    return files


def load_lcov(path: str | Path) -> dict[str, FileCoverage]:
    return parse_lcov(Path(path).read_text(encoding="utf-8", errors="replace"))
