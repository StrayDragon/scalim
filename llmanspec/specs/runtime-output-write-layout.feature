# language: zh-CN
# purpose: 闭集 OutputWriteLayout（row_stream/column_buffered/column_chunked）作为 Python SSOT，统一文件 sink 工厂选择与互斥 fail-fast；禁止 YAML authoring 与静默自动切换。
功能: runtime-output-write-layout

  @req:r1101
  规则: OutputWriteLayout is a closed Python StrEnum SSOT
    系统 MUST 提供闭集 `OutputWriteLayout`（`StrEnum`），取值至少包含：`row_stream`、`column_buffered`、`column_chunked`。公共构造/options（如 `DemandRunRuntimeOptions` / `ExecutionRequest`）MUST 仅接受该 Enum（拒 builtin str）。落盘/JSON/状态出站 MUST 使用 builtin `str`（`.value`）。

    场景: 验收示例
      当 调用方以 builtin str 传入 output_write_layout
      那么 系统 MUST 拒绝（TypeError 或等价）
  @req:r1102
  规则: Effective layout resolution priority
    当装配文件 sink（非手写 `ExecutionRequest.sink`）时，系统 MUST 按以下优先级解析 effective layout：1) 显式 `output_write_layout`；2) 由 `OutputSpec.streaming` 与 `ExcelColumnResidency` 按文档化推导表推导；3) 默认（存在 `output_composition` 时为 `row_stream`；否则保持历史默认：行文件 streaming 或列缓冲）。系统 MUST NOT 静默忽略显式 layout。

    场景: 验收示例
      当 显式 column_buffered 且 OutputSpec.streaming=true
      那么 effective layout MUST 为 column_buffered（或在非法组合下 fail-fast，不得静默改回 row_stream）
  @req:r1103
  规则: Factory maps layout to concrete sinks
    对 csv/excel 文件 sink，系统 MUST 按 effective layout 选择实现：`row_stream`→行式 `CSVSink`/`ExcelSink`；`column_buffered`→`ColumnCSVSink`/`ColumnExcelSink`；`column_chunked`→仅 excel 的 `StreamingColumnExcelSink`。手写传入的 `sink` MUST 绕过该映射。

    场景: 验收示例
      当 effective row_stream 且 format=excel
      那么 工厂 MUST 产出行式 ExcelSink（或等价 IRowSink）
      当 effective column_chunked 且 format=excel 且无 composition
      那么 工厂 MUST 产出 StreamingColumnExcelSink
  @req:r1104
  规则: Illegal combinations MUST fail-fast
    下列组合 MUST fail-fast 并给出可诊断提示，MUST NOT 静默降级：`column_chunked` 用于非 excel（含 csv）；effective `column_buffered` 或 `column_chunked` 与 `output_composition`（YAML books 行组合）同时存在。`ExcelColumnResidency.CHUNKED` 与 composition 的既有 fail-fast MUST 保持或被本规则覆盖且文案不弱化。

    场景: 验收示例
      当 format=csv 且显式 column_chunked
      那么 系统 MUST fail-fast
      当 存在 output_composition 且显式 column_buffered 或 column_chunked
      那么 系统 MUST fail-fast
  @req:r1105
  规则: YAML MUST NOT author write layout knobs
    YAML authoring MUST NOT 声明 `output_write_layout` / residency / streaming sink 实现字段。出现时 MUST fail-fast（与 runtime policy boundary 一致）。

    场景: 验收示例
      当 demand YAML 声明 output_write_layout 或 write.streaming
      那么 validate/parse MUST fail-fast
  @req:r1106
  规则: Unset layout MUST not change historical sink selection
    当调用方未设置显式 `output_write_layout` 时，系统 MUST 选择与本 change 之前相同的 concrete sink 类型（对相同 streaming/residency/composition 输入）。

    场景: 验收示例
      当 未设 output_write_layout 的历史 streaming/residency 组合
      那么 concrete sink 类型 MUST 与变更前一致

  @req:r1121
  规则: Effective layout 决策表
    系统 SHALL 以 0 步 `@decision_table` 表达未设显式 `output_write_layout` 时的 effective layout 推导；前 4 列为条件，末列为唯一结论。
    决策表 MUST 与 `resolve_output_write_layout` / `validate_output_write_layout_combos` 的既有语义一致；显式 layout 优先级与 YAML 禁止字段由 r1102/r1105 约束，不在本表重复。

    @decision_table
    场景大纲: effective layout 推导
      例子:
        | 格式 | 流式 | 驻留 | 组合 | 结论 |
        | excel | true | buffered | no | row_stream |
        | excel | true | chunked | no | fail-fast（CHUNKED 仅列式） |
        | excel | true | buffered | yes | row_stream |
        | excel | true | chunked | yes | fail-fast（composition 与 CHUNKED 互斥） |
        | excel | false | buffered | no | column_buffered |
        | excel | false | chunked | no | column_chunked |
        | excel | false | buffered | yes | row_stream |
        | excel | false | chunked | yes | fail-fast（composition 与 CHUNKED 互斥） |
        | csv | true | buffered | no | row_stream |
        | csv | true | chunked | no | row_stream |
        | csv | true | buffered | yes | row_stream |
        | csv | true | chunked | yes | fail-fast（composition 与 CHUNKED 互斥） |
        | csv | false | buffered | no | column_buffered |
        | csv | false | chunked | no | column_buffered |
        | csv | false | buffered | yes | row_stream |
        | csv | false | chunked | yes | fail-fast（composition 与 CHUNKED 互斥） |
