# 覆盖率口径：核心链路 / 关键不变量 / 端到端路径

> 目的：用少量高价值证据回答“关键行为是否被规格、测试与可运行链路覆盖”，避免把 846 个 `@req` 逐条当 KPI。
> 逐 req 代码锚点只作诊断，不作目标；YAML 解析只讲到“parser → IR”，schema/validator 细节按需下钻。

## 1. 三层口径

| 层级 | 度量 | 目标 | 说明 |
| --- | --- | --- | --- |
| L1 核心链路 | 核心 capability 覆盖数 / 核心清单数 | 100% | 每个核心 capability 至少：规格 + 一个直接测试/集成测试；有状态/决策的再配 L2 图 |
| L2 关键不变量 | 有直接测试的不变量数 / 不变量清单数 | 100% | 安全/正确性/性能边界；不要求每个 `@req` 都有锚点 |
| L3 端到端路径 | 可运行测试/示例路径数 / 路径清单数 | 100% | 从输入到输出/观测的真实链路，防止“单测全绿但链路断了” |
| 诊断 | 图谱块数 / 含图谱能力数 | 不设硬上限 | 只用于发现无图区域；不为凑数给边缘能力补图 |

计算方式：

- `L1 = 有规格 + 直接测试的核心 capability 数 / 核心清单数`
- `L2 = 有直接测试的关键不变量数 / 不变量清单数`
- `L3 = 有可运行测试或示例的端到端路径数 / 路径清单数`
- 诊断项：`@req` 代码锚点数、图谱块数、逐 req 未绑定数；只用于发现“完全没证据”的区域，不设 100% 目标。

## 2. 核心链路清单（10）

| # | 核心 capability | 规格 | 直接测试/集成证据 | L2 图 |
| --- | --- | --- | --- | --- |
| 1 | YAML DSL compile → IR | `yaml-dsl-schema` / `yaml-dsl-workflow` | `tests/yaml_dsl/test_yaml_runtime_stages.py`；`tests/yaml_dsl/test_yaml_dsl_workflow.py` | — |
| 2 | Runtime linking + allowlist | `yaml-dsl-allowlist-policy` | `tests/yaml_dsl/test_yaml_resolver_edges.py` | `r1125` |
| 3 | IR relations / compute | `ir-source-relations` / `ir-field-compute` | `tests/execution/test_executor_operator_load_ref_default_cases.py`；`tests/yaml_dsl/test_yaml_converter_transforms.py` | `r1127` / `r1129` / `r1130` |
| 4 | Execution pipeline | `execution-structure` | `tests/execution/test_execution_pipeline.py` | — |
| 5 | Loader retry | `execution-loader-retry` | `tests/execution/test_execution_loader_retry.py` | — |
| 6 | Preload cache | `execution-preload-cache` | `tests/execution/test_preload_cache.py` | — |
| 7 | Output write layout | `runtime-output-write-layout` | `tests/execution/test_output_write_layout.py` | `r1121` |
| 8 | Workflow scheduling | `workflow-stage-scheduling` | `tests/yaml_dsl/test_yaml_dsl_workflow.py::test_workflow_stage_barrier_blocks_next_stage_until_all_nodes_in_stage_terminal` | `r1122` |
| 9 | Guardrails | `runtime-guardrails` | `tests/execution/test_executor_guardrails.py` | `r1126` |
| 10 | Observability | `performance-observability` | `tests/ob/test_perf_metrics.py`；`tests/execution/test_observability_span_coverage.py` | — |

`—` 表示该链路由直接测试覆盖，不单独建图；L2 图只保留 load-bearing 决策面。

## 3. 关键不变量清单（10）

| # | 不变量 | 规格锚点 | 直接测试 |
| --- | --- | --- | --- |
| 1 | YAML 不得 author runtime policy knobs（layout/streaming/allowlist） | `yaml-dsl-runtime-policy-boundary` `r1105` | `tests/yaml_dsl/test_c40_runtime_policy_boundary.py::test_yaml_output_write_layout_rejected_with_python_hint` |
| 2 | allowlist 通配符 / trusted-mode 误启用 fail-fast | `yaml-dsl-allowlist-policy` `r104/r346/r468` | `tests/yaml_dsl/test_yaml_resolver_edges.py::test_resolver_rejects_wildcard_modules_by_default` 等 |
| 3 | callable preflight 失败 fail-fast，不被 quiet 降级 | `runtime-guardrails` `r316` | `tests/yaml_dsl/test_callable_preflight.py` |
| 4 | loader 契约违规（非 Mapping）恒 fail-fast | `runtime-guardrails` `r530` | `tests/execution/test_executor_guardrails.py::test_guardrails_validate_result_contract_fast_fails_for_load_and_load_ref` |
| 5 | retry 只重试 `call()`，generator 迭代异常不重试 | `execution-loader-retry` `r639` | `tests/execution/test_execution_loader_retry.py::test_generator_iteration_error_is_not_retried` |
| 6 | preload cache in-flight 去重 + signature guardrail | `execution-preload-cache` `r641/r686` | `tests/execution/test_preload_cache.py` |
| 7 | output layout 非法组合 fail-fast；composition 强制 row_stream | `runtime-output-write-layout` `r1102/r1104` | `tests/execution/test_output_write_layout.py::test_composition_plus_explicit_column_layout_fails_fast` 等 |
| 8 | stage_barrier 当前 stage 未全终态不得启动下一 stage | `workflow-stage-scheduling` `r341` | `tests/yaml_dsl/test_yaml_dsl_workflow.py::test_workflow_stage_barrier_blocks_next_stage_until_all_nodes_in_stage_terminal` |
| 9 | ref miss default first-match + value_cast | `execution-ref-miss-default-cases` `r287/r411` | `tests/execution/test_executor_operator_load_ref_default_cases.py` |
| 10 | workflow preflight 确定性顺序 + 首错 fail-fast | `yaml-dsl-workflow-lifecycle-pipeline` `r679` | `tests/yaml_dsl/test_workflow_preflight.py::test_workflow_preflight_run_workflow_preflight_fail_fast_stops_on_first_error` |

## 4. 端到端路径清单（6）

| # | 路径 | 可运行证据 |
| --- | --- | --- |
| 1 | YAML demand → IR → plan → execution → CSV sink | `tests/yaml_dsl/test_yaml_dsl.py` |
| 2 | YAML workflow → 多个 demand run → shared resources | `tests/integration/test_demo_big_data_report_workflow_demo.py::test_demo_big_data_report_workflow_demo_smoke` |
| 3 | IR 列式 Excel（buffered） | `tests/execution/test_output_write_layout.py::test_unset_layout_preserves_legacy_sink_types` |
| 4 | IR 列式 Excel（chunked） | 同上参数化用例；`src/scalim/sinks/StreamingColumnExcelSink` |
| 5 | adaptive LoadRef（fan-out/fan-in） | `tests/execution/test_adaptive_loadref_scheduler.py`；`tests/execution/test_execution_pipeline.py` |
| 6 | 观测链路（events/hooks/viz） | `tests/ob/test_viz_hook.py`；`tests/execution/test_observability_span_coverage.py` |

## 5. 当前基线（2026-12）

- 决策面基线：load-bearing 图 15 个；总图谱块 15 个（9 个 `@decision_table`、2 个 `@state`、4 个 `@flow`）。
- 核心决策面预算：≤15 图；当前 15 图，未超预算。
- 覆盖率降为诊断项：15/108 个能力规格含图谱块（13.9%）；不再以覆盖率作为验收指标。
- 锚点策略：只保留 load-bearing 图锚点；非 load-bearing 图不要求锚点，锚点应指向行为入口。
- 决策面指标：决策时延、漂移逃逸、锚点精度待后续度量；本 change 先建立基线。
- 诊断：846 个 `@req`，50 个已绑定（锚点/测试引用）；796 个未绑定。逐 req 不追求 100%。
- YAML 解析：只保留 `parser → IR` 与少量安全/策略边界；`yaml-dsl-schema`/`yaml-dsl-workflow` 的 schema/validator 细节不作为主口径。

## 6. 维护规则

1. 新增核心能力或关键不变量时，先更新本清单，再补一条直接测试/链路证据；不要为了“锚点数量”给每个内部步骤加 `@req`。
2. 规格只写外部可观察行为、边界与不变量；内部实现步骤若不影响行为/风险，不单独升 `@req`。
3. 每轮变更至少跑：`just llmanspec-check`、`llman-sdd studio validate --specs`、`scripts/check-spec-graph-anchors.py --check`、相关测试；合并前跑 `just qa`。
4. 本口径不替代 `just qa` 的全量测试；它只决定“优先补哪类证据”。
