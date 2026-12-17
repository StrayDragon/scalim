# language: zh-CN
# purpose: 提供 llmanspec 的 L1 能力层索引表，作为其余能力规格的稳定挂图入口；L2 能力级状态机/决策表按明确目标落地，未评估的能力保持规格+测试。

功能: governance-capability-map

  @req:r1117
  规则: L1 能力层索引表（按架构层级挂载能力规格）
    系统 SHALL 在 `docs/doc/specs/index.md` 维护按架构层级划分的能力索引表，覆盖 YAML DSL、IR、规划、执行、输出、Workflow、钩子/事件、可观测性、运行时、工具与治理层。
    每个层级 MUST 列出类型、执行方、代表性能力规格与验收口径。
    该表 MUST 只索引能力层，不强行把未评估的 L2 能力级状态机/决策表升为表格。

    场景: 索引表可检索
      假如 维护者查看 `docs/doc/specs/index.md`
      当 按架构层级检索能力
      那么 MUST 能找到 11 个层级与对应能力规格
