# Firmware integrity check - interface-level integration — test evidence

- Result: **PASS** (7/7 passed)
- Duration: 0.1 ms

| Case | Title | Verdict | Duration (ms) |
|---|---|---|---|
| INT-01 | cold reset: snapshot before Mcu_Init keeps the reset cause | PASS | 0.0 |
| INT-02 | warm reset: snapshot carries RSTSTAT=0x2 | PASS | 0.0 |
| INT-03 | corrupted register before snapshot is detected | PASS | 0.0 |
| INT-04 | snapshot after Mcu_Init loses the reset cause | PASS | 0.0 |
| INT-05 | system reset: snapshot valid | PASS | 0.0 |
| INT-06 | application reset: snapshot valid | PASS | 0.0 |
| INT-07 | fault injected after snapshot does not affect the integrity check | PASS | 0.0 |

## Case details

### INT-01 — cold reset: snapshot before Mcu_Init keeps the reset cause

- Steps: reset({"kind": "cold"}) → snapshot → init → integrity_check
- Expected: `{"error_cbk": null, "regs.RSTSTAT": 0, "result_slot.0": 0, "snapshot_valid": true}`
- Actual: `{"error_cbk": null, "regs.RSTSTAT": 0, "result_slot.0": 0, "snapshot_valid": true}`
- Verdict: **PASS**

### INT-02 — warm reset: snapshot carries RSTSTAT=0x2

- Steps: reset({"kind": "warm"}) → snapshot → init → integrity_check
- Expected: `{"result_slot.0": 0, "snapshot.RSTSTAT": 2}`
- Actual: `{"result_slot.0": 0, "snapshot.RSTSTAT": 2}`
- Verdict: **PASS**

### INT-03 — corrupted register before snapshot is detected

- Steps: reset({"kind": "cold"}) → poke({"reg": "SMU_AG", "value": 3735928559}) → snapshot → init → integrity_check
- Expected: `{"error_cbk": 57345, "result_slot.0": 1, "snapshot.SMU_AG": 3735928559}`
- Actual: `{"error_cbk": 57345, "result_slot.0": 1, "snapshot.SMU_AG": 3735928559}`
- Verdict: **PASS**

### INT-04 — snapshot after Mcu_Init loses the reset cause

- Steps: reset({"kind": "cold"}) → init → snapshot → integrity_check
- Expected: `{"error_cbk": 57345, "result_slot.0": 2, "snapshot_valid": false}`
- Actual: `{"error_cbk": 57345, "result_slot.0": 2, "snapshot_valid": false}`
- Verdict: **PASS**

### INT-05 — system reset: snapshot valid

- Steps: reset({"kind": "system"}) → snapshot → init → integrity_check
- Expected: `{"result_slot.0": 0, "snapshot.RSTSTAT": 4}`
- Actual: `{"result_slot.0": 0, "snapshot.RSTSTAT": 4}`
- Verdict: **PASS**

### INT-06 — application reset: snapshot valid

- Steps: reset({"kind": "application"}) → snapshot → init → integrity_check
- Expected: `{"result_slot.0": 0, "snapshot.RSTSTAT": 8}`
- Actual: `{"result_slot.0": 0, "snapshot.RSTSTAT": 8}`
- Verdict: **PASS**

### INT-07 — fault injected after snapshot does not affect the integrity check

- Steps: reset({"kind": "cold"}) → snapshot → poke({"reg": "SMU_AG", "value": 3735928559}) → init → integrity_check
- Expected: `{"error_cbk": null, "regs.SMU_AG": 3735928559, "result_slot.0": 0, "snapshot.RSTSTAT": 1}`
- Actual: `{"error_cbk": null, "regs.SMU_AG": 3735928559, "result_slot.0": 0, "snapshot.RSTSTAT": 1}`
- Verdict: **PASS**
