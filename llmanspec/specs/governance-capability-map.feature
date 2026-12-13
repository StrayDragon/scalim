# language: zh-CN
# purpose: 提供 llmanspec 的 L0 端到端主干流程与 L1 能力层索引，作为其余 107 个能力规格的稳定挂图入口；L2 能力级状态机/决策表按明确目标落地，未评估的能力保持规格+测试。

功能: governance-capability-map

  @req:r1116
  规则: L0 主干流程（配置到输出的端到端路径）
    系统 SHALL 以单一主干图表达从声明入口到输出落盘/可观测性记录的端到端路径，覆盖 demand 与 workflow 两类声明入口。
    该图块 MUST 使用 0 步 `@flow` 大纲；每个分支边 MUST 在 `条件` 列挂载稳定 `@req` 锚点，指向对应能力规格。
    该图块 MUST 只表达标准业务主干，不承载 UI/UX 交互细节。

    @flow
    场景大纲: 配置到输出的主干流程
      例子:
        | 当前步骤 | 分支 | 下一步 | 条件 |
        | [开始] | 声明入口 | YAML 配置加载与校验 | @req:r29 |
        | YAML 配置加载与校验 | demand 声明 | IR 转换 | @req:r60 |
        | YAML 配置加载与校验 | workflow 声明 | Workflow 节点调度 | @req:r130 |
        | IR 转换 | 需求已装配 | 计划构建 | @req:r69 |
        | Workflow 节点调度 | 子运行装配 | 执行编排 | @req:r46 |
        | 计划构建 | 计划已生成 | 执行编排 | @req:r46 |
        | 执行编排 | 结果流 | 输出落盘 | @req:r65 |
        | 执行编排 | 运行事件 | Hook/Event 分发 | @req:r55 |
        | Hook/Event 分发 | 事件已消费 | 可观测性记录 | @req:r62 |
        | 输出落盘 | 落盘完成 | [结束] | @req:r65 |
        | 可观测性记录 | 记录完成 | [结束] | @req:r62 |

  @req:r1117
  规则: L1 能力层索引（按架构层级挂载能力规格）
    系统 SHALL 以 0 步 `@flow` 大纲表达按架构层级划分的能力索引，覆盖 YAML DSL、IR、规划、执行、输出、Workflow、钩子/事件、可观测性、运行时、工具与治理层。
    每个层级节点 MUST 以 `条件` 列挂载该层代表性 `@req` 锚点；`@nodes` 表 MUST 为每个层级节点提供类型、执行方、人类说明与完成标准。
    该图块 MUST 只索引能力层，不强行把未评估的 L2 能力级状态机/决策表升为表格。

    @flow
    场景大纲: 能力层索引
      例子:
        | 当前步骤 | 分支 | 下一步 | 条件 |
        | [开始] | 声明入口 | YAML DSL 层 | @req:r29 |
        | YAML DSL 层 | demand 声明 | IR 层 | @req:r60 |
        | YAML DSL 层 | workflow 声明 | Workflow 层 | @req:r99 |
        | IR 层 | 需求已装配 | 规划层 | @req:r69 |
        | 规划层 | 计划已生成 | 执行层 | @req:r46 |
        | Workflow 层 | 子运行装配 | 执行层 | @req:r46 |
        | 执行层 | 结果流 | 输出层 | @req:r65 |
        | 执行层 | 运行事件 | 钩子/事件层 | @req:r55 |
        | 执行层 | 运行时策略 | 运行时层 | @req:r72 |
        | 钩子/事件层 | 事件已分发 | 可观测性层 | @req:r62 |
        | 运行时层 | 策略已生效 | 输出层 | @req:r65 |
        | 输出层 | 落盘完成 | [结束] | @req:r65 |
        | 可观测性层 | 记录完成 | [结束] | @req:r62 |
        | [开始] | 工具入口 | 工具层 | @req:r80 |
        | 工具层 | CLI 已解析 | YAML DSL 层 | @req:r29 |
        | [开始] | 治理入口 | 治理层 | @req:r47 |
        | 治理层 | 门禁通过 | [结束] | @req:r47 |

    @nodes
    场景大纲: 能力层属性
      例子:
        | 节点 | 类型 | 执行方 | 人类说明 | 完成标准 |
        | YAML DSL 层 | 能力层 | CLI/库 | yaml-dsl-*、demand-dsl、dsl-runtime-structure 等声明与编译能力 | llman-sdd validate --specs --strict 通过 |
        | IR 层 | 能力层 | 库 | ir-* 中间表示定义与装配能力 | llman-sdd validate --specs --strict 通过 |
        | 规划层 | 能力层 | 库 | planning-* 从 IR 到执行计划的规划能力 | llman-sdd validate --specs --strict 通过 |
        | 执行层 | 能力层 | 运行时 | execution-*、parallel-execution 等执行编排能力 | llman-sdd validate --specs --strict 通过 |
        | 输出层 | 能力层 | Sink | output-*、streaming-output 等结果输出能力 | llman-sdd validate --specs --strict 通过 |
        | Workflow 层 | 能力层 | 运行时 | workflow-* 多节点编排与共享资源能力 | llman-sdd validate --specs --strict 通过 |
        | 钩子/事件层 | 能力层 | 扩展点 | hooks-*、events 等扩展与事件分发能力 | llman-sdd validate --specs --strict 通过 |
        | 可观测性层 | 能力层 | 运行时 | observability-*、structured-logging 等诊断能力 | llman-sdd validate --specs --strict 通过 |
        | 运行时层 | 能力层 | 运行时 | runtime-* 通用运行时策略与护栏能力 | llman-sdd validate --specs --strict 通过 |
        | 工具层 | 能力层 | CLI/工具 | cli-*、tools-* 等命令与辅助工具能力 | llman-sdd validate --specs --strict 通过 |
        | 治理层 | 能力层 | 维护者 | governance-*、testing-*、quality-*、examples-* 等治理能力 | llman-sdd validate --specs --strict 通过 |
