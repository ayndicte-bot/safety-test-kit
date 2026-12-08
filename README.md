# safety-test-kit

**脱敏自真实整车项目的实验性个人实现，不是完整工程工具。** 面向安全关键软件场景的两个小工具，零第三方依赖：

1. **覆盖率门禁**：解析 gcov/lcov 的 `.info`，按阈值判定，豁免必须写理由并出现在报告里；
2. **接口级测试证据**：用 JSON 描述用例，在模拟的安全 DUT 上执行，断言只落在接口产物（结果槽、错误回调、寄存器回读、快照有效性），输出 JUnit XML + Markdown 证据报告。

## 背景（脱敏说明）

作者在真实整车项目里独立搭建过一套批量单元测试流水线：让模型调用 MATLAB `.m` 脚本，对 220 个模块批量执行 build / run / report，并汇总覆盖率与测试报告。本仓库是这套流程的**脱敏最小实现**：不含客户模型、代码、数据或 220 模块的工程配置，只保留“覆盖率门禁 + 接口级证据”两个可以独立验证的环节。

它对应真实项目里的什么：

| 环节 | 真实项目（脱敏描述） | 本仓库 |
|---|---|---|
| 调度 | 220 模块队列，逐单元 build / run / report | 单次 CLI |
| 用例 | Simulink Design Verifier 自动生成 | JSON 手写 |
| 覆盖 | 模型 / 代码覆盖率汇总 | LCOV line / function / branch |
| 报告 | DOCX + 汇总 | Markdown / JUnit / JSON |
| 异常 | DV 不兼容、宽向量、报告超时、断点续跑 | 只做最小失败路径 |

因此，仓库里的规模数字（3 个模拟源文件、7 条用例、26 个测试）只代表这个最小实现；真实项目的 220 模块流程不在仓库内，也不能据此推断本仓库能直接处理那个规模。

## 范围与边界（先读这一段）

这个仓库是个人开源实现，用来证明测试设计、断言位置和工具链，不是产品，也不是工程交付物。

- **验证范围很小**：只在本仓库自带的 3 个模拟源文件、7 条接口级用例、1 个模拟 DUT 上跑过；**本仓库的代码没有在真实 ECU、HIL 台架、量产工程或客户项目上验证**。作者在真实项目中做过类似流程，但那是另一套工程实现，代码不在这里。
- **只做覆盖率门禁**：支持 LCOV 的 line / function / branch；**不支持 MC/DC、需求追溯、目标板插桩、多配置/多版本管理**。
- **不是完整工程工具**：没有数据库、用户系统、Web 平台、并行执行、报告归档、权限管理；不替代 VectorCAST、Polyspace、Testwell CTC++ 等商业工具。
- **不能作为认证证据**：不构成 ISO 26262 / IEC 61508 / EN 50128 的验证证据，也不代表任何真实项目的覆盖率结论。
- **DUT 是模拟模型**：只复现“四类复位 + 快照时序 + 故障注入”的教学结构，不映射任何真实产品、客户寄存器或测试用例编号。

如果这些边界对你的用途不够，应该用商业工具或真实台架，而不是这个仓库。

## 为什么做这个

功能安全测试最常见的两个问题：

- **覆盖率是截图，不是门禁**：报告里写着 100%，但没人能证明它会在不达标时失败；
- **豁免没有留痕**：某几行没覆盖，口头说“防御性代码”，评审时找不到理由和签字。

这个工具把两件事变成可执行行为：门禁失败返回非零退出码；豁免带 `reason` / `owner`，并在报告里单独列出，原始覆盖率也保留。

## 功能

| 命令 | 作用 | 输出 |
|---|---|---|
| `stkit cov` | 解析 LCOV，应用阈值 / 单文件覆盖 / 豁免 | `coverage.md`、`coverage.html`、`coverage.json`；不达标退出码 1 |
| `stkit run` | 执行 JSON 接口级用例，断言接口产物 | `evidence.md`、`evidence.json`、`junit.xml`；失败退出码 1 |
| `stkit demo` | 跑仓库自带示例 | `reports/coverage/*`、`reports/evidence/*` |

## 快速开始

```bash
python -m pip install -e .
stkit demo
```

不安装也可以（在仓库根目录）：

```bash
# Windows PowerShell
$env:PYTHONPATH="src"; python -m stkit demo

# Linux / macOS
PYTHONPATH=src python -m stkit demo
```

预期输出：

```text
== coverage gate ==
Coverage gate: PASS
TOTAL line 84/84 (100.00%)  function 7/7 (100.00%)  branch 15/16 (93.75%)
== interface-level tests ==
Suite: Firmware integrity check - interface-level integration - PASS (7/7)
demo OK - reports under reports
```

## 覆盖率门禁

```bash
stkit cov \
  --lcov examples/lcov/integrity.info \
  --config examples/gate.json \
  --out reports/coverage
```

`gate.json`：

```json
{
  "thresholds": { "line": 100, "function": 100, "branch": 90 },
  "overrides": { "src/mcu_init.c": { "branch": 85 } },
  "exemptions": [
    {
      "file": "src/fw_integrity.c",
      "lines": [42],
      "reason": "defensive default branch, unreachable by design; reviewed 2026-12-09",
      "owner": "safety-test"
    }
  ]
}
```

报告同时给出 **raw** 与 **effective** 两个口径：豁免行从 effective 分母中移除，但会单独列出；单文件 override 不会悄悄放宽全局汇总门禁（汇总仍按 `thresholds` 判定）。

示例报告见 [docs/example_coverage.md](docs/example_coverage.md)。

## 接口级测试证据

用例是 JSON，步骤是对 DUT 的操作，`expect` 只允许指向接口产物：

```json
{
  "id": "INT-04",
  "title": "snapshot after init loses the reset cause",
  "steps": [
    { "op": "reset", "args": { "kind": "cold" } },
    { "op": "init" },
    { "op": "snapshot" },
    { "op": "integrity_check" }
  ],
  "expect": [
    { "path": "result_slot.0", "equals": 2 },
    { "path": "error_cbk", "equals": 57345 },
    { "path": "snapshot_valid", "equals": false }
  ]
}
```

```bash
stkit run --spec examples/specs/integrity_cases.json --out reports/evidence
```

JUnit XML 可直接进 CI；Markdown 证据含每条用例的步骤、期望、实际和判定，适合贴进评审包。示例见 [docs/example_evidence.md](docs/example_evidence.md)。

## 模拟 DUT

`stkit/dut.py` 是一个寄存器级的小模型，复现了固件完整性校验测试里最关键的三件事：

- 冷 / 暖 / 系统 / 应用四类复位后，`RSTSTAT`、`SMU_AG`、`STMEM`、`MTU` 的初值不同；
- 快照必须在初始化之前抓：初始化会写 `RSTCON`，并通过 `RSTCON2.CLRC` 清 `RSTSTAT`，晚抓就丢复位原因；
- 校验不一致时写结果槽并调用错误回调 `0x0000E001`，代表一条失败上报链的终点。

模型是 clean-room 的：不含任何客户代码、寄存器映射或测试用例编号，只用于演示测试设计与工具链。

内置 7 条用例覆盖：冷/暖/系统/应用四类复位、快照前故障注入、初始化之后抓快照、快照后故障注入（证明快照时序）。

## 项目结构

```text
src/stkit/
  lcov.py      LCOV 解析与合并
  gate.py      阈值 / override / 豁免 / 汇总判定
  report.py    Markdown / HTML / JSON
  dut.py       模拟安全 DUT（四类复位、快照、完整性校验）
  runner.py    JSON 用例执行、JUnit XML、证据报告
  cli.py       stkit cov / run / demo
examples/
  lcov/        示例 LCOV
  gate.json    门禁配置（带一条豁免）
  specs/       接口级用例（含一条故意失败的演示）
tests/         26 个 unittest 用例
```

## 测试

```bash
python -m unittest discover -s tests -v
```

覆盖：LCOV 解析/合并/畸形行、门禁阈值/override/豁免告警、四类复位、快照时序、故障注入、用例执行、JUnit XML、CLI 退出码。

## CI

`.github/workflows/ci.yml` 在 Python 3.10 / 3.11 / 3.12 上跑：

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
stkit demo --out reports
```

## 局限

- DUT 是模拟模型，不连接真实台架；它的价值是证明测试设计、断言位置和工具链，不是证明某个 ECU 的实际覆盖率。
- LCOV 只解析 line / function / branch；MC/DC 需要编译器或商业工具输出，工具预留了 `branch` 口径但没有 MC/DC 专用模型。
- 没有 Web dashboard、没有数据库、没有用户系统——刻意保持小，方便读懂和改。
- 不替代商业工具，也不构成任何安全认证证据。

## License

MIT，见 [LICENSE](LICENSE)。
