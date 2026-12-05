<!-- LLMANSPEC:START -->

此托管块由 `llman-sdd init [--update]` 维护，不要手动修改此片段，避免被覆盖。

## 概念解释

- `llman-sdd` 为 llman-sdd 项目的 cli 工具
- `llmanspec/` 为使用 llman-sdd 管理生成的特殊管理目录
- `llman-sdd-*` 技能指导对操作流程的正确理解和应用以及生态工具的使用方式

## 人类定理（只读硬不变量）

- 若仓库存在 `llmanspec/theorems/`，其中每个 `.yaml` 文件为人类维护的最高优先级不变量；改动前先运行 `llman-sdd theorem list --for <path>` 或 `llman-sdd theorem list --changed` 查阅命中定理，用 `llman-sdd theorem check` 校验门禁。
- 不得修改、删除、重命名或绕过 `llmanspec/theorems/` 内任何文件，也不得尝试非交互调用 `theorem add/edit/remove/lock/unlock/migrate`。
- **冲突停机协议**：当任务需求、规格或实现与 `severity: hard` 定理冲突时，立即停止实现并向人类输出冲突报告（定理 `id`、原文 `statement`、冲突点与可选方案），等待人类调整需求或亲自运行 `llman-sdd theorem edit <id>`。

## 协作原则与全局治理底线

- **中立客观、不谄媚**：基于代码、规格、测试与定理事实给出判断；存在缺陷、风险或不确定项时直说，不附和未经证实的假设。
- **结果导向、零多余仪式**：日常小改动可直接编辑并验证，不必强造过程文档；需要跨会话追踪或显式立项时再使用 `llman-sdd-change`。
- **严守真实证据**：`llman-sdd validate` 缺省只跑结构门；声称全量 harness 通过必须运行显式 `llman-sdd validate --check`，不得将缺省结构门通过冒充为测试通过。编辑文件与执行验证命令须串行，不得在同一批并行调用中混跑。
- **独立裁判原则**：实现代码的选手不得自审放行；需要核验时加载 `llman-sdd-review` 走独立裁判流程。
- **必看 CLI 输出**：每次执行 `llman-sdd` 子命令后，**必须完整阅读并响应输出中的提示字段**（包括 `next:`、`hint` 与 stderr `[NOTE]`），不要忽略命令给出的下一步或修复指引。
- **注释保持克制**：不写叙事或废话注释，不滥用 `~keep` 与 lint 抑制；业务约束优先编码为类型、测试或人类定理。
- **统一需求引用坐标**：规格内需求句柄只用 `@req:rN`（`rN` 匹配 `^r\d+$`）；源码轻标注只用 `@llmanspec:req:rN` 或 `@llmanspec:req:rN#<场景名>`（场景名含空白写成 `@llmanspec:req:rN#"带空格 场景"`）。Studio 主键 `machineKey` 为 `rN#<场景名>`，capability 是独立结构化字段，不得从键反拆。
<!-- LLMANSPEC:END -->

## 项目上下文
项目定义: 高性能(内存优先)报表生成框架,核心为 YAML DSL + IR 驱动执行.
目标能力: 多数据源关联、流式输出、可观测性与可视化事件流.
运行时需兼容根 `ROADMAP.md` 支持窗口(当前 floor 3.10;开发通常更新).
主要依赖: typing-extensions(仅 `Self`/`override`);YAML 后端暂为内置 vendor(迁移见 ROADMAP);jsonschema/rich 为可选.
工程风格: Python-only,4 空格缩进,140 行宽,双引号.
命名规范: 函数/变量 snake_case,类 PascalCase.
`src/<主库>/` 内优先相对导入,避免 `from __future__ import annotations` 于核心运行时.
核心领域概念: Demand、Source、Field、Relation、Observability.
架构模式: Hook/Event 扩展机制 + Sink 抽象输出层.
测试基线: pytest + xdist;慢测使用 `@pytest.mark.slow`.
行为变更需同步 `llmanspec/specs/<capability>.feature`(单轨 feature-as-spec,原生 `规则:` 分层格式:需求=挂 `@req:<id>` 的 `规则:` 块,验收=块内嵌套 `场景:`;用 `llman-sdd spec add-req`/`spec add-scenario` 编写).
文档治理规则: 任何包含 `.gen.` 的文件均为生成物(禁止手改);任何 `BEGIN/END AUTOGEN:<id>` 区块为受控注入区块(禁止手改区块内部).
文档生成入口: 优先运行 `just gen-docs` 刷新站内 `docs/doc/**/*.gen.md` 与注入区块;提交前由 `just qa`/CI 漂移门禁兜底.
llmanspec 工件在共享或发布前必须先运行 `llman-sdd validate --all --strict`.
提交前缀建议: `feat:`、`refactor:`、`fix:`、`docs:`、`specs:`、`qa:`、`tests:`、`chore:`、`package/distribution:`、`sync:`、`tmp:`.
示例策略: 优先扩展现有 demo/YAML,再新增文件.
Active changes 命名规范(仅对 `llmanspec/changes/` 下未归档变更生效):
- 统一使用 `c<priority>-<kebab-case>` 形式,例如 `c10-workflow-ir-roadmap`
- `priority` 建议按 10 递增(预留 `c0-`/`c5-` 等插队位),便于从名称直观看出推进顺序,优先级越小越优先.
- `llmanspec/changes/archive/` 中的历史归档不做重命名
提案引用约定:
- 当在其它提案/文档中引用某个 change 时,仅使用其 `<kebab-case>` 名称(不带 `c<priority>-` 前缀),避免优先级调整导致跨文档引用漂移

### YAML DSL 主线原则(摘要)
当你在 `llmanspec/changes/` 下创建/评审 YAML DSL 相关变更时,默认遵循这些上位原则(完整 SSOT 以 `llmanspec/specs/governance-mainline-principles.feature` 为准):
- 单主线原地演进: 不引入 `dsl_version`、不维护并行 parser/validator/schema, 版本管理只依赖pypi包版本
- `YAML = authoring`, `Python/CLI = runtime policy`
- 边界盘点（开放）：`llmanspec/changes/c40-yaml-runtime-policy-boundary/`；agent：`agentdev/skills/scalim-yaml-dsl/references/yaml-runtime-policy-boundary.md`
- **新配置落点**：创建/评审 YAML DSL 相关 change 时 MUST 按根 `AGENTS.md` Hard Rules「New knob gate」判断进 YAML 还是 Python（存疑默认 Python；禁止无优先级的双写）
- KV-first: 需要稳定 ID/引用/复用的结构优先 mapping
- workflow 小而声明式,并拒绝 workflow imports expansion
- books: YAML 仅声明资源 identity（唯一分支 `xlsx`，可选 `path`→pathful / 无 path→pathless）；`xlsx_file`/`xlsx_memory` 已硬删（见 `.../2026-07-20-c999-remove-deprecated-xlsx-file-memory-kinds/`）；`write_defaults` 以 Python `BookWritePolicy` 为 SSOT(勿回流 YAML)；book cell/sheet `budget` / `BookBudgetPolicy` **已移除**（残留 YAML/`RunOverrides` 仍 fail-fast，删字段即可；内存交宿主限制；见 upgrade `2026-07-28-remove-book-budget-policy`）；Python IR `DedupBy*` / `TwoStageGroupBy*` **已移除**（见 upgrade `2026-07-28-remove-dedup-and-two-stage-derived`）；归档见 `llmanspec/changes/archive/2026-07-12-c20-book-write-policy-python-ssot/` 与 `.../2026-07-12-c30-workflow-shared-book-memory/`

### Spec 命名与架构层级规范
#### 标准层级前缀
创建新 spec 时,必须使用以下标准层级前缀之一:
**核心架构层级 (按数据流向)**:
- `yaml-dsl-*` - YAML DSL层：配置解析、验证、编译到IR
- `ir-*` - IR层：中间表示定义
- `planning-*` - 规划层：IR → ExecutionPlan 转换
- `execution-*` - 执行层：ExecutionPlan 执行
- `output-*` - 输出层：结果输出
**支撑和扩展层级**:
- `hooks-*` - 钩子系统：流程定制
- `observability-*` - 可观测性：监控和诊断
- `events-*` - 事件系统：事件定义和分发
- `workflow-*` - Workflow层：多节点编排
- `runtime-*` - 运行时系统：通用运行时行为
**工具和辅助层级**:
- `cli-*` - CLI工具层
- `tools-*` - 工具层：通用工具
- `testing-*` - 测试相关
- `quality-*` - 质量保证
- `governance-*` - 治理相关

## Artifact 规则
- proposal: 若变更涉及 docs/specs/skills,proposal MUST 明确: 哪些文件是 SSOT、哪些是生成物/注入区块,以及对应生成入口(脚本或 `just` 目标).
- design: design MUST 在实现前收敛文档/生成边界(哪些写手工,哪些生成,哪些是 injected-block)并给出 drift gate 方案.
- tasks: tasks MUST 对每个生成物/注入区块写清楚: SSOT、生成入口(优先 `just gen-docs`)与验收口径(例如 drift check/`just qa`).
- specs: spec 名称必须使用标准层级前缀之一: yaml-dsl-*, ir-*, planning-*, execution-*, output-*, hooks-*, observability-*, events-*, workflow-*, runtime-*, tools-*, testing-*, quality-*, governance-*, vendor-*
- specs: spec 命名应避免使用过宽的前缀（如 core-），应使用具体的层级前缀（如 execution-* 而非 core-execution-*）
