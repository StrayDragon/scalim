---
name: llman-sdd-specs
description: 编写或体检 llmanspec/specs/*.feature 行为规格（Gherkin、@req、@state/@flow/@decision_table/@nodes）、熟悉老项目梳理核心业务、排查孤立 BDD 或压降裸规则时使用；Studio 草稿协商与漂移对账用 llman-sdd-studio。
metadata:
  version: "0.14.0"
  ethics.risk_level: medium
  ethics.prohibited_actions: 默认分支改写 specs；为过测试倒改规格；平行注册重复 BDD 绑定。
  ethics.required_evidence: 须通过 `validate --specs --strict`；含图时加 `studio validate --specs`。
  ethics.refusal_contract: 与项目定理冲突或意图不明时暂停改写并上报人类。
  ethics.escalation_policy: 顶层图主干、子图下钻粒度与高风险合约变更交人类确认。
---

# llman-sdd-specs：高层行为锚点与分层图谱对齐

`llmanspec/specs/*.feature` 只表达核心状态机、业务主流程、决策矩阵与系统边界；实现细节留给源码与常规测试。

## 1. 动笔前预检（默认分支禁改）

- 先运行 `llman-sdd theorem list` 确认不触碰项目定理；再运行 `llman-sdd glossary list --include-builtin` 对齐领域词表；遇到 `[[词]]` 用 `llman-sdd glossary show "[[词]]"` 查询（内置术语无需项目 `llmanspec/glossary/`）。
- 仅在非默认特性分支编辑 `.feature` 并提交（老项目首次反向梳理业务图谱时，同步参阅 `llman-sdd-studio` 的 `playbooks/onboard.md`）。

## 2. 主动分层图对齐（先图后码）

- **主动触发**：生命周期/重试用 `@state`；多阶段业务主干用 `@flow`；多条件组合规则矩阵（2–3 维输入→单一结论）用 `@decision_table`；节点类型、引用、执行方与说明用 `@nodes`。
- **详细语法与建图克制**：完整判定表见 `references/graph-dsl.md`；建图以决策价值与防真源漂移为先，不为覆盖率建图，准入与减法细则见 `references/graph-hygiene.md`。

- **顶层与下钻**：顶层主图保持 5–9 个核心节点；复杂节点通过 `@nodes` 的 `引用` 列（`@req:<id>` 或 `@req:<id>#<场景名>`）下钻子图，简单节点保持黑盒并填一句 `人类说明`。

## 3. 编写与可执行场景边界

- **定位与结构化助手优先**：用 `llman-sdd list --specs` 定位后直读 `.feature`；优先使用 `llman-sdd spec next-req-id`、`llman-sdd spec new <capability>`、`llman-sdd spec add-req`、`llman-sdd spec add-scenario`、`llman-sdd spec resolve-req <rN>`（手改仅作逃生门）。
- **稳定锚点引用**：规则正文与 `@nodes` 人类说明指向包/目录边界、`@req` 锚点或稳定 CLI 入口，不硬编码易碎的内部实现叶子文件名。
- **可执行场景优先判据与就地改绑定**：配置了可执行 BDD 时，可自动化判定的行为优先写成嵌套 `场景:`（GWT），抽象边界保留裸 `规则:`；改动标题或步骤时**就地改绑定**并经 `llman-sdd validate --check` 确认 `check_dangling_bdd_command` 无残留。

## 4. 按需查阅

| 场景 | 文档 |
| --- | --- |
| `@state` / `@flow` / `@decision_table` / `@nodes` / 伪节点语法细则 | `references/graph-dsl.md` |
| 图谱建图准入、反模式排除、存量减法与盘点模板 | `references/graph-hygiene.md` |
| 规格体检、未绑定规则或反向 BDD 胶水排查 | `playbooks/doctor.md` |
| 压降裸 `规则:` 与合并冗余条目 | `playbooks/compact.md` |

## 5. 收尾检查与 Studio 直链（必守）

1. **校验顺序**：`llman-sdd validate --specs --strict` → `llman-sdd studio validate --specs` → 全量验收 `llman-sdd validate --specs --check --strict`。`studio validate --specs` 与 `validate --specs --strict` 对图大纲结论一致；图大纲 ERROR 会使 `studio validate` FAIL，WARNING 只计数。
2. **图谱变更结束语直达**：凡新增或修改 `@state`/`@flow`/`@decision_table`/`@nodes`，暂停等待确认或回复结束语前，若人类已运行 `llman-sdd studio serve --open` 并给出 `<base>`，在结束语同时附上：
   - 变动 `.feature` 文件的可点击路径链接；
   - 按 `llman-sdd-studio/SKILL.md` 深链公式拼接的可点击 Studio 目标图链接（`#` 须编为 `%23`；`<base>` 含 `?auth=` 时用 `&kind=` 拼接）；
   - 精简结构预览，请人类确认主干边界与子图下钻粒度后再大规模编码。
   Agent MUST NOT 自行运行 `llman-sdd studio serve` 获取 `<base>`；人类未启动时只附 `.feature` 链接并提示运行 `llman-sdd studio serve --open`。
