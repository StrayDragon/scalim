<!-- LLMANSPEC:START -->

<!-- 由 `llman-sdd init [--update]` 自动维护 -->

> `llman-sdd` 是本项目 SDD 工作流 CLI，以 `llmanspec/` 承载项目定理、高层规格、术语表与变更规划，并按场景加载 `llman-sdd-*` 技能。

## 最高优先级：项目定理（人类维护，只读）

- **严格只读**：`llmanspec/theorems/` 存放由人类独占维护的硬不变量。**严禁**修改、删除、解锁、绕过其中文件，或非交互调用定理写命令。
- **动手前先查**：规划、立项与改码前运行 `llman-sdd theorem list` 扫描全量索引；命中作用域或语义时运行 `llman-sdd theorem show <id>` 或直读 `.yaml`；校验运行 `llman-sdd theorem check --deny-changes --run-verify`。
- **冲突停机协议**：规划、规格或实现与 `severity: hard` 定理冲突时，**立即停工**并向人类报告定理 `id`、原文、冲突点与可选方案，等待裁决（人类如需调整可执行 `llman-sdd theorem edit <id>`）。
- **默认分支禁写规格**：任何 `llmanspec/specs/` 改动必须在非默认特性分支完成并提交。

## 任务分流与资产路由

| 场景 | 动作与对应技能 |
| --- | --- |
| 日常小改 / 单点修复 | 核对未违背定理与已有 `specs/` 后直接编码测试，无需立项；注释保持克制（不滥用 `~keep` 与 lint 抑制） |
| 核心状态、主流程、多条件规则矩阵或老项目梳理 | 走 `llman-sdd-specs` 以 `@state`/`@flow`/`@decision_table` 先图后码，经人类在 Studio 确认后再大规模编码 |
| 跨会话、多任务 `depends_on` 或栈式分支 | 走 `llman-sdd-change` 在 `llmanspec/changes/<id>/` 自由规划并绑定 `sdd/` 分支 |
| Studio 草稿协商、评论修订或代码漂移对账 | 走 `llman-sdd-studio` |
| 非平凡改动合入前核验 | 走 `llman-sdd-review` 派发独立只读裁判（严禁选手自审）；批量自治仅在人类手动触发时走 `llman-sdd-autopilot` |

- **受控目录指引（`llmanspec/**/AGENTS.md`）**：进入对应目录或涉及相关概念时，**主动查阅目录内 `AGENTS.md`**（兼容不会自动加载子目录文件的宿主）：
  - 常驻：`llmanspec/specs/`（行为与图谱锚点）、`llmanspec/changes/`（活跃规划工作区）
  - 按需（目录存在时生效）：`llmanspec/changes_deferred/`（延后提案，移动目录即延后）、`llmanspec/glossary/`（项目术语表，`llman-sdd glossary init` 初始化）、`llmanspec/theorems/`（项目定理）
- **显式术语记号 `[[术语]]`**：输入或文档出现 `[[词]]` 时，先运行 `llman-sdd glossary show <词>` 或 `llman-sdd glossary list` 确认项目定义与 `not` 排除边界再作答；存在 `llmanspec/glossary/` 时规划前宜先跑一次 `llman-sdd glossary list`。
- **llman-sdd 内置术语词扩展**：仅 `@state`/`@flow`/`@decision_table`/`@nodes` 为受控图谱标签；[[图谱标签]] 与 [[锚点标签]] 同属 [[规格标签]]，细则见 `llman-sdd-specs` 技能的图方言参考。
- **稳定锚点原则**：控制面资产（`specs/`、`theorems/`、`glossary/`）优先指向包/目录边界、`@req` 锚点或稳定 CLI 入口，不硬编码易碎的内部实现叶子文件名。

## 收尾门禁与输出铁律

1. **编辑与验证串行**：编辑落盘后再执行验证，不并行混跑。
2. **真实门禁证据**：全量验收须显式执行 `llman-sdd validate --check`（缺省仅结构门），并保留真实输出。
3. **独立裁判**：非平凡改动必经 `llman-sdd-review` 独立只读复验，优先排查项目定理语义违背。
4. **遵循 CLI 动态信号**：完整阅读并遵循命令输出中的 `[hint]`、`[NOTE]`、`[WARNING]` 指引。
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
行为变更需同步 `llmanspec/specs/<capability>.feature`(单轨 feature-as-spec,原生 `规则:` 分层格式:规则=挂 `@req:<id>` 的 `规则:` 块,验收=块内嵌套 `场景:`;用 `llman-sdd spec add-req`/`spec add-scenario` 编写).
术语对齐: llman-sdd 自带术语随 CLI 版本内置;项目特有词条按需在 `llmanspec/glossary/` 增补(`llman-sdd glossary list` 查看).
文档治理规则: 任何包含 `.gen.` 的文件均为生成物(禁止手改);任何 `BEGIN/END AUTOGEN:<id>` 区块为受控注入区块(禁止手改区块内部).
文档生成入口: 优先运行 `just gen-docs` 刷新站内 `docs/doc/**/*.gen.md` 与注入区块;提交前由 `just qa`/CI 漂移门禁兜底.
llmanspec 工件在共享或发布前必须先运行 `llman-sdd validate --all --strict`.
提交前缀建议: `feat:`、`refactor:`、`fix:`、`docs:`、`specs:`、`qa:`、`tests:`、`chore:`、`package/distribution:`、`sync:`、`tmp:`.
示例策略: 优先扩展现有 demo/YAML,再新增文件.
Active changes 命名规范(仅对 `llmanspec/changes/` 下未归档变更生效):
- 统一使用 `c<priority>-<kebab-case>` 形式,例如 `c10-workflow-ir-roadmap`
- `priority` 建议按 10 递增(预留 `c0-`/`c5-` 等插队位),便于从名称直观看出推进顺序,优先级越小越优先.
- 历史归档（归档件见 git 历史）不做重命名
提案引用约定:
- 当在其它提案/文档中引用某个 change 时,仅使用其 `<kebab-case>` 名称(不带 `c<priority>-` 前缀),避免优先级调整导致跨文档引用漂移

### YAML DSL 主线原则(摘要)
当你在 `llmanspec/changes/` 下创建/评审 YAML DSL 相关变更时,默认遵循这些上位原则(完整 SSOT 以 `llmanspec/specs/governance-mainline-principles.feature` 为准):
- 单主线原地演进: 不引入 `dsl_version`、不维护并行 parser/validator/schema, 版本管理只依赖pypi包版本
- `YAML = authoring`, `Python/CLI = runtime policy`
- 边界盘点（开放）：`c40-yaml-runtime-policy-boundary`；agent：`agentdev/skills/scalim-yaml-dsl/references/yaml-runtime-policy-boundary.md`
- **新配置落点**：创建/评审 YAML DSL 相关 change 时 MUST 按根 `AGENTS.md` Hard Rules「New knob gate」判断进 YAML 还是 Python（存疑默认 Python；禁止无优先级的双写）
- KV-first: 需要稳定 ID/引用/复用的结构优先 mapping
- workflow 小而声明式,并拒绝 workflow imports expansion
- books: YAML 仅声明资源 identity（唯一分支 `xlsx`，可选 `path`→pathful / 无 path→pathless）；`xlsx_file`/`xlsx_memory` 已硬删（见 git 历史 `2026-07-20-c999-remove-deprecated-xlsx-file-memory-kinds`）；`write_defaults` 以 Python `BookWritePolicy` 为 SSOT(勿回流 YAML)；book cell/sheet `budget` / `BookBudgetPolicy` **已移除**（残留 YAML/`RunOverrides` 仍 fail-fast，删字段即可；内存交宿主限制；见 upgrade `2026-07-28-remove-book-budget-policy`）；Python IR `DedupBy*` / `TwoStageGroupBy*` **已移除**（见 upgrade `2026-07-28-remove-dedup-and-two-stage-derived`）；归档见 git 历史（`2026-07-12-c20-book-write-policy-python-ssot`、`2026-07-12-c30-workflow-shared-book-memory`）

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
