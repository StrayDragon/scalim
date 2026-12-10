# Proposal: output write strategy series (merged)

> 合并自 `llmanspec/notplan/` 的 4 份写出策略草案（c10 / c20 / c30 / c40）。
> 合并方式：各草案原文逐字拼接，未改写内容。

---

## 子提案（c10）：c10-output-write-path-decision-matrix

# Proposal: output write path decision matrix

> 一句话描述: 固化「run_demand / workflow / IR → 哪个 sink」决策矩阵与形状推荐，澄清有手动无自动，避免把 `ExcelColumnResidency` 误当成 YAML books 开关。

> **状态（2026-08-11）**：文档已落地到站点页与 perf 判断链路；本目录为 draft 壳，便于日后用 `llman-sdd-specs` 补 specs/checklist 行。

## Why

集成方与 agent 常误以为：

- 在 `DemandRunRuntimeOptions.excel_column_residency=WINDOW` 下 YAML books 会变列式流式；
- 或框架会按宽表/长表自动选行/列 sink。

实际：YAML books 强制行式；WINDOW 仅 IR `excel`+`streaming=False`；**无自动选型**。

## What Changes

- 人类文档：`docs/doc/getting-started/excel-column-residency.md` 增加「run_demand/workflow 能设什么」与形状推荐表。
- 判断链路：`llmanspec/notplan/2026-08-11-perf-roi-judgment-chain.md` §9。
- Agent 指引可交叉引用上述页（`streaming-column-excel-guidance.md`）。
- **无运行时行为变更。**

## Capabilities

### Modified Capabilities

- `governance-docs` / getting-started：写出路径决策矩阵为公开口径 SSOT。

## Impact

- 降低假开关与错误 WINDOW 用法；不改变默认写出路径。
- 后续 D3 策略面收敛应引用本矩阵，避免双源。

---

## 子提案（c20）：c20-streaming-column-excel-write-column-aligned

# Proposal: streaming-column-excel write_column_aligned

> 一句话描述: 为 `StreamingColumnExcelSink` 补齐 `write_column_aligned`，与 pipeline 列模式 prefer-aligned 对称，避免 WINDOW 路径上多余的 `dict(zip)`。

> **状态（2026-08-11）**：主路径已实现；本壳记录动机与验收，供归档引用。

## Why

列模式 pipeline 在 `SupportsWriteColumnAligned` 时走 aligned；`StreamingColumnExcelSink`（WINDOW）此前只有 `write_column(Mapping)`，导致工厂/路径仍先 `dict(zip(row_ids, values))`。相对 WINDOW 的 GB 级降峰这是次要 MB 级分配，但是对称缺口。

## What Changes

- `StreamingColumnExcelSink.write_column_aligned(field_key, row_ids, values)`：按 zip 填窗并 flush；长度不一致 fail-fast。
- 与 `write_column` 共享 `_write_field_at_row`；值等价 + 多 batch 行为不变。
- 测试：aligned vs dict 产物相等；len mismatch。

## Impact

- 不增峰；不改默认 HOLD；YAML books 仍行式。
- ROI：每批每列少一次中间 dict（相对 WINDOW 主收益为次要）。

---

## 子提案（c30）：c30-output-write-layout-python-policy

# Proposal: output write layout Python policy

> 一句话描述: 用闭集 Python 策略（`OutputWriteLayout` 或等价）统一解释「行流式 / 列 HOLD / 列 WINDOW」，工厂单一入口校验互斥；不进 YAML；默认保守。

> **状态（2026-08-11）**：已转正为 active SDD `llmanspec/changes/c30-output-write-layout-python-policy/`（Branch binding + Specs landing）；本 notplan 副本仅作指针，以 active change 为准。

## Why

今日写出布局分散在：

- `OutputSpec.streaming`（IR）
- `ExcelColumnResidency`（仅 excel+非 streaming）
- YAML `output_composition` 强制行式

用户/agent 难发现「该设哪个」；非法组合 fail-fast 文案不统一。需要 **可发现的 Python SSOT**，而不是再往 YAML 加字段。

## What Changes（设计方向）

1. **闭集 Enum**（候选名 `OutputWriteLayout`，`StrEnum`）：
   - `ROW_STREAM` — 行式文件 sink（对齐今日 `streaming=True` / YAML books）
   - `COLUMN_HOLD` — 列式缓存到 close（今日 excel/csv `streaming=False` + HOLD）
   - `COLUMN_WINDOW` — 列式行窗（今日 excel `streaming=False` + WINDOW；CSV 若无 WINDOW 语义则 fail-fast 或映射到 HOLD 并文档化）
2. **挂点**：`DemandRunRuntimeOptions`（及 `ExecutionRequest`）；**禁止** YAML authoring。
3. **工厂**：`_create_file_sink` 以 layout 为第一解释；与 `output_composition` 冲突时 fail-fast（ROW_STREAM only）。
4. **迁移**：保留 `OutputSpec.streaming` + `excel_column_residency` 一段窗口，归一到 layout；双写时文档化优先级（显式 layout > 旧字段组合 > 默认）。
5. **默认**：有 composition → `ROW_STREAM`；纯 IR 无 layout → 保持今日默认（行若 streaming 默认 true；列 HOLD）。

## 非目标

- YAML `write.streaming` / residency 字段
- 静默自动按行列数切换 layout
- memo / 跨批 cache

## Capabilities

### New Capabilities

- `runtime-output-write-layout`：闭集写出布局策略与互斥校验。

### Modified Capabilities

- `yaml-dsl-runtime-policy-boundary`：确认 layout 仅 Python
- `output-sink-contracts`：工厂选择与 fail-fast 文案

## Impact

- 自定义面：一个 Enum 表达三种意图；手写 sink 仍可绕过。
- 平衡：默认不变更行为；opt-in 显式 layout。
- 转正门控：非法组合测试全集；capability-matrix + review-checklist 行；New knob gate 记录。

## 与 D4 关系

D4 advisory 只建议「可试 COLUMN_WINDOW」，**不**自动改 layout。

---

## 子提案（c40）：c40-output-write-layout-advisory

# Proposal: output write layout advisory

> 一句话描述: 在 `run_stats` / bench 观测中输出写出布局 **建议**（如宽表可试 IR 列式 WINDOW），默认不改写出行为；opt-in 自动切换另案且须 RSS 门控。

> **状态（2026-08-11）**：**搁置实现**。L1 `run_stats` hint / auto **不做**；调优知识改走 **docs + `agentdev/skills`**（quick）。草案 change 已撤回。研究页仍保留：[`research/write-layout-advisory-explainer.html`](research/write-layout-advisory-explainer.html)。D3 `OutputWriteLayout` 已落地（c30）。

## Why

内存优先下「自主」不应等于静默改 sink：误切 HOLD↔WINDOW / 行↔列会改变峰与语义可解释性。  
需要先有 **可观测建议**，让运维/集成方自己决定是否改 `DemandRunRuntimeOptions.output_write_layout` / IR。

**现行交付偏好**：用文档/skills 让人与 agent **显式选型**，暂不接 run_stats 机器 hint。

## 信息完备性（额外探索结论）

| 时机 | 可得信息 | 足以？ |
|------|----------|--------|
| 装配前 | format / streaming / composition / n_fields / 显式 layout | 够做 **非法组合 fail-fast** 与粗风险标签 |
| 计划期 | target fields、batch_size | 粗估 `n_fields × ?rows`；总行数常未知（流式） |
| 跑后 | 已写行数、write 耗时、peak RSS（若观测） | 够做 **事后建议**；sink 已选定，不宜中途改 |
| 缺口 | 单元格平均体积、磁盘/IO、是否二次 `List[dict]` | 启发式会骗人 |

**结论**：信息够 L1 **advisory**，不够默认 **auto**。错切代价不对称；YAML books 无 WINDOW 位（最多建议迁 IR）。

梯子：L0 显式 Enum（c30）→ L1 建议（本草案，**搁置**）→ L2 opt-in auto（另案+门控）→ L3 默认 auto（不做）。

## What Changes（设计方向 — 搁置）

### L1 建议字段 schema（草案）

挂点候选：`run_stats.hints.write_layout`（或 `notes[]` 一条 typed hint）。仅 `bench` / `bench_plus` / 显式 opt-in；`baseline` 默认关闭。

```json
{
  "write_layout_hint": {
    "suggested": "column_window",
    "current_effective": "column_hold",
    "reason_code": "wide_excel_peak_risk",
    "reason_detail": "n_fields*n_rows=1200000 exceeds threshold",
    "action": "set DemandRunRuntimeOptions(output_write_layout=OutputWriteLayout.COLUMN_WINDOW)",
    "safe": true
  }
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| `suggested` | `str \| null` | `row_stream` / `column_hold` / `column_window` / null |
| `current_effective` | `str` | 本次实际 effective layout（`.value`） |
| `reason_code` | `str` | 闭集短码：`wide_excel_peak_risk` / `composition_row_only` / `already_optimal` / `insufficient_shape` |
| `reason_detail` | `str` | 人类可读，可含阈值与观测数 |
| `action` | `str` | 可复制的 Python 改法；composition 路径 **禁止** 写「设 WINDOW」 |
| `safe` | `bool` | false=仅信息（如 composition 需迁 IR），true=直接改 options 合法 |

**绝不**在默认路径改 sink。

启发式（初稿，须校准；现作文档阈值参考）：
- IR excel + effective `column_hold` + `n_fields * n_rows` 超约 **百万格** → 可建议 `column_window`
- composition/books → 勿建议 WINDOW；引导迁 IR
- 已是 `column_window` 或显式 layout → 已最优
- 行数未知且无 peak 观测 → 信息不足

### 小样本双跑实验（不进主路径）

| 项 | 约定 |
|----|------|
| 入口 | 离线脚本 `scripts/bench_output_write_layout_dual_run.py`（`--preset small|medium`） |
| 产出 | `.tmp/evidence/c40-write-layout-dual-run/*.json`（不入库） |
| medium 摘要 | RSS H/W ≈ 2.5–4.9×；墙钟 W/H ≈ 1.02；业务行数相等 |

## 非目标

- 默认自动切换 layout
- YAML 配置阈值
- 与 memo / overlap cache 绑定
- 在主路径为 advisory 双跑写出
- **（现行）实现 L1 run_stats hint** — 搁置

## 正确性（文档应强调）

合法 IR 列式路径下 HOLD↔WINDOW **业务格子等价**；xlsx 字节不必相等；非法组合 fail-fast。详见 research HTML。

## Research

- [`research/write-layout-advisory-explainer.html`](research/write-layout-advisory-explainer.html)
