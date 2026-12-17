# 规格 (llmanspec)

??? note "适用读者"
    - 项目贡献者(改行为/改边界前对齐约束)
    - 需要理解"框架承诺了什么/不承诺什么"的使用方开发者

??? note "维护提示"
    本页内容通常会在以下变更后需要同步检查:

    - `llmanspec/specs/` 的目录结构调整
    - 规格命名/README 入口调整
    - 站内文档与规格之间的边界调整(哪些写在规格,哪些写在站点)

llmanspec 是本仓库对核心行为/边界的"约束性描述",更接近规格而不是教程.

- 规格目录: `llmanspec/specs/`
- 术语表: 项目特有词条按需在 `llmanspec/glossary/` 增补(`llman-sdd glossary init`);llman-sdd 自带术语随 CLI 版本内置
- 校验命令: `llman-sdd validate --all --strict`

## L1 能力层索引

按架构层级维护能力索引；该表是 `governance-capability-map` r1117 的落点，替代图谱形式的索引。

| 层级 | 类型 | 执行方 | 代表性能力 | 验收口径 |
| --- | --- | --- | --- | --- |
| YAML DSL 层 | 能力层 | CLI/库 | `yaml-dsl-*`、`demand-dsl`、`dsl-runtime-structure` 等声明与编译能力 | `llman-sdd validate --specs --strict` 通过 |
| IR 层 | 能力层 | 库 | `ir-*` 中间表示定义与装配能力 | `llman-sdd validate --specs --strict` 通过 |
| 规划层 | 能力层 | 库 | `planning-*` 从 IR 到执行计划的规划能力 | `llman-sdd validate --specs --strict` 通过 |
| 执行层 | 能力层 | 运行时 | `execution-*`、`parallel-execution` 等执行编排能力 | `llman-sdd validate --specs --strict` 通过 |
| 输出层 | 能力层 | Sink | `output-*`、`streaming-output` 等结果输出能力 | `llman-sdd validate --specs --strict` 通过 |
| Workflow 层 | 能力层 | 运行时 | `workflow-*` 多节点编排与共享资源能力 | `llman-sdd validate --specs --strict` 通过 |
| 钩子/事件层 | 能力层 | 扩展点 | `hooks-*`、`events` 等扩展与事件分发能力 | `llman-sdd validate --specs --strict` 通过 |
| 可观测性层 | 能力层 | 运行时 | `observability-*`、`structured-logging` 等诊断能力 | `llman-sdd validate --specs --strict` 通过 |
| 运行时层 | 能力层 | 运行时 | `runtime-*` 通用运行时策略与护栏能力 | `llman-sdd validate --specs --strict` 通过 |
| 工具层 | 能力层 | CLI/工具 | `cli-*`、`tools-*` 等命令与辅助工具能力 | `llman-sdd validate --specs --strict` 通过 |
| 治理层 | 能力层 | 维护者 | `governance-*`、`testing-*`、`quality-*`、`examples-*` 等治理能力 | `llman-sdd validate --specs --strict` 通过 |

常见用法:

- 在改动执行语义、并行边界、安全策略前,先在 `llmanspec/specs/` 找到对应主题的规格对齐预期
- 站内文档偏"怎么用/怎么跑/怎么排查";遇到边界争议,以规格为准
