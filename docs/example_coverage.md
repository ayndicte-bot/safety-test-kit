# Firmware integrity coverage gate — PASS

Thresholds: line ≥ 100% · function ≥ 100% · branch ≥ 90%

| File | Line | Function | Branch | Verdict |
|---|---|---|---|---|
| src/fw_integrity.c | 49/49 (100.00%) | 3/3 (100.00%) | 9/10 (90.00%) | PASS |
| src/mcu_init.c | 20/20 (100.00%) | 2/2 (100.00%) | 4/4 (100.00%) | PASS |
| src/safe_state.c | 15/15 (100.00%) | 2/2 (100.00%) | 2/2 (100.00%) | PASS |
| **TOTAL** | 84/84 (100.00%) | 7/7 (100.00%) | 15/16 (93.75%) | **PASS** |

Exempted lines: 1 (reported, not hidden).

## Exemptions

| File | Lines | Reason | Owner |
|---|---|---|---|
| src/fw_integrity.c | 42 | defensive default branch, unreachable by design; reviewed 2026-12-09 | safety-test |
