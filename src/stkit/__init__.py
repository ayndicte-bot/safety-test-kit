# -*- coding: utf-8 -*-
"""safety-test-kit — small, dependency-free tooling for safety-critical test evidence.

Modules
-------
lcov    : parse gcov/lcov ``.info`` files (line / function / branch).
gate    : apply thresholds and documented exemptions, emit a gate verdict.
dut     : a simulated AURIX-like safety DUT (reset profiles, snapshot, integrity check).
runner  : execute interface-level cases from JSON, emit JUnit XML + evidence.
report  : Markdown / HTML / JSON renderers.
cli     : ``stkit cov`` / ``stkit run`` / ``stkit demo``.
"""

__version__ = "0.1.0"
