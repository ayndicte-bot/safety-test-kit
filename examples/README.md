# 示例数据

| 文件 | 用途 |
|---|---|
| `lcov/integrity.info` | 三个源文件的 LCOV：`fw_integrity.c` 50 行（第 42 行未覆盖）、10 个分支（9 个命中）；`mcu_init.c`、`safe_state.c` 全命中 |
| `gate.json` | 阈值 line/function 100%、branch 90%；豁免 `fw_integrity.c` 第 42 行并写理由 |
| `gate_strict.json` | branch 100%，用于演示门禁失败（退出码 1） |
| `specs/integrity_cases.json` | 7 条接口级用例：四类复位、快照前/后故障注入、初始化后抓快照 |
| `specs/integrity_cases_fail.json` | 一条故意写错期望的用例，用于演示 JUnit 失败与退出码 1 |

```bash
# 通过
stkit cov --lcov examples/lcov/integrity.info --config examples/gate.json --out reports/coverage

# 失败（branch 93.75% < 100%）
stkit cov --lcov examples/lcov/integrity.info --config examples/gate_strict.json --out reports/coverage-strict

# 7/7 通过
stkit run --spec examples/specs/integrity_cases.json --out reports/evidence

# 1 条失败，JUnit 里能看到 failure
stkit run --spec examples/specs/integrity_cases_fail.json --out reports/evidence-fail
```
