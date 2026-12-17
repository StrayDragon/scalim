---
depends_on: []
title: 核心链路与架构层图谱覆盖提升
---

> 一句话描述: 把 llman-sdd 图谱 tag 从“核心链路稀疏挂图”推进到核心链路全覆盖、架构层近全覆盖，并给高 ROI 核心算法补状态机、决策表与分级下钻；边缘业务与 YAML 字段解析细节不做。

## Why

现状复核（2026-12）：

- 108 个能力规格中仅 9 个含图谱块（8.3%）。
- `docs/doc/dev/coverage-policy.md` 的 10 条核心链路中 7 条有 L2 图（70%）。
- 11 个架构层中 5–7 层有 L2 图（45%–64%）。
- `src/scalim` 370 个 py 文件无 `@llmanspec` 锚点；全仓 840 个 `@req` 仅 41 个有绑定（4.9%）。

图谱目前集中在少数状态机/决策表，核心算法流程（adaptive 调度、rowwise fusion、dense batch、输出组合、工作流共享容器等）缺少可解析的架构化表达。目标是把“有意义的出图”推进到核心链路与架构层尽可能高的比例，不设数量上限，也不为凑数给边缘能力补图。

## What Changes

- **批次 1（核心链路与架构层缺口，12 个图谱）**：
  - `yaml-dsl-compiler-frontend`：静态编译 → 运行时链接的 `@flow`。
  - `ir-source-relations`、`ir-field-compute`：关系链与派生字段计算的 `@flow`。
  - `execution-structure`：执行编排主干的 `@flow`。
  - `performance-observability`：性能观测采集的 `@flow`。
  - `planning-deterministic-ordering`：稳定顺序契约的 `@flow`。
  - `runtime-pruning`：依赖裁剪的 `@flow`。
  - `hooks-events`：事件分发与策略信号的 `@flow`。
  - `observability-run-stats`：run_stats 聚合的 `@flow`。
  - `observability-observer-concurrency`：事件回放顺序的 `@state`。
  - `structured-logging`：日志路由的 `@decision_table`。
  - `runtime-policy-normalization`：policy 归一化的 `@decision_table`。
- **批次 2（执行层核心算法，12 个图谱）**：
  - `execution-adaptive-guardrails`、`execution-call-by-memoization`、`execution-error-taxonomy`、`execution-hotpath-fastpaths`：`@decision_table`。
  - `execution-compute-rowwise-fusion`、`execution-derived-outputs`、`execution-output-composition`、`execution-refloader-chunk-parallelism`：`@flow`。
  - `execution-dense-batch`、`execution-concurrency-safety`、`execution-safety-single-writer`、`parallel-execution`：`@state`。
- **批次 3（IR/输出/工作流/可观测，11 个图谱）**：
  - `ir-key-normalization`、`output-sink-contracts`、`output-sink-fastpath`：`@decision_table`。
  - `streaming-output`、`workflow-shared-output-containers`、`workflow-intermediate-store`、`workflow-cache-pool`、`workflow-replay-bundle`、`observability-flow-visualization`：`@flow` 或 `@state`。
  - `output-mode-api`：输出模式选择的 `@decision_table`。
  - `yaml-dsl-callable-preflight`：preflight 校验的 `@flow`。
- **L3 下钻**：对 `parallel-execution`、`execution-compute-rowwise-fusion`、`workflow-shared-output-containers`、`execution-preload-cache` 用 `@nodes` 的 `引用` 列挂子图，控制顶层图 5–9 个核心节点。
- **排除项**：YAML schema/字段解析、imports、模板变量、资源字段细节；CLI、LSP、文档、示例、工具、治理组织类能力；`execution-micro-tunes` 等纯调参细节。工具层暂不补图，架构层按 10/11 收口。

## Capabilities

### Modified Capabilities

- 批次 1 的 12 个能力规格。
- 批次 2 的 12 个能力规格。
- 批次 3 的 11 个能力规格。

### New Capabilities

- 无新增能力；只在既有能力规格内补 0 步图谱块与对应 `@req` 规则。

## Impact

- `llmanspec/specs/*.feature`：新增 35 个图谱块及对应 `@req`。
- `docs/doc/dev/coverage-policy.md`：更新 L1/L2/L3 基线、图谱块计数与未绑定数。
- `docs/doc/specs/index.md` 与生成物：按 `just gen-docs` 刷新。
- 门禁：`llman-sdd validate --specs --strict`、`llman-sdd studio validate --specs`、`scripts/check-spec-graph-anchors.py --check`、`scripts/check-spec-bindings.py`、`just llmanspec-check`。
- 不涉及生产代码行为变更；图谱只对齐已有实现与测试。
