---
name: llman-sdd-review
description: 实施完成后需要独立核验代码、规格、人类定理与测试门禁时使用；强制执行选手与裁判分离及多侧面只读审查。
metadata:
  version: "0.12.2"
  ethics.risk_level: high
  ethics.prohibited_actions: 禁止刚写完代码的选手直接自审放行；禁止向独立裁判传入选手推理历史；禁止采信实现者口头报告而不亲自复跑 `--check --strict`。
  ethics.required_evidence: 独立只读裁判亲自复跑 `llman-sdd validate --check --strict`（或指定 change 的 `--check --strict`）与 `llman-sdd theorem check` 取得的真实输出，并按 CRITICAL/WARNING/SUGGESTION 输出中立结论。
  ethics.refusal_contract: 当前环境无子代理工具时拒绝自审，按 review.handoff_mode 停机交由人类开启独立会话审查。
  ethics.escalation_policy: 存在任何 CRITICAL 问题、人类定理冲突或门禁复跑不符时打回修复并升级告知人类。
---

# llman-sdd-review：独立裁判预检与多侧面只读审查

核心铁律：**不能让选手当裁判**。刚刚实施代码改动的 Agent 存在严重确认偏误，不得在原会话中自我核验并宣称通过。

## 第一阶段：环境预检（`review-agent-env-preflight`）

开始审查前，先检查当前运行环境是否具备**派发独立子代理（subagent）**的工具能力：

### 分支 A：不支持子代理的单会话环境

1. **立即停止自审**：明确告知人类「当前环境不支持独立子代理，按选手与裁判分离原则不执行自审」。
2. **按项目配置交接提示词**：读取 `llmanspec/config.yaml` 的 `review.handoff_mode`（未配置时缺省为 `ask`）：
   - `ask`（默认）：简短询问人类是否需要生成可直接粘贴到新独立会话的审查 Prompt，避免无故刷屏。
   - `inline`：直接输出结构化独立审查 Prompt（包含目标 change/分支、diff 范围 `merge-base..HEAD`、相关 specs/theorems 路径与门禁复跑命令）。
   - `file`：将独立审查 Prompt 写入 `review.handoff_file`（缺省 `.llman-sdd/review-handoff.md`）并回报文件路径。
3. **停机等待**：结束本轮审查，交由人类在新会话或人工审查中决定。

### 分支 B：支持子代理的环境

由当前会话仅作为**调度者**，派发**全新、只读（read-only）**的独立裁判子代理执行审查。模型选择由用户 `AGENTS.md` 或各自 harness 原生配置决定，本技能不额外强绑模型配置文件。

## 第二阶段：通用多侧面独立审查

根据本次变更的复杂度与影响面，按需派发 1 到 4 个独立的只读子代理进行交叉核验：

| 审查侧面 | 适用时机 | 重点核对项 |
| --- | --- | --- |
| 1. 合约与人类定理 | 始终执行 | diff 是否忠实满足 `llmanspec/specs/` 合约与 `llmanspec/theorems/` 硬不变量；有无隐性破坏或绕过定理 |
| 2. 工程与真实门禁 | 中/高复杂度或涉及核心代码 | 亲自复跑 `llman-sdd validate <id> --check --strict`（或 `--specs --check --strict`）与 `llman-sdd theorem check`；核对前后对比判据是否在 change 分支相对 merge-base 测量；**绝不采信选手报告**，不符即判 CRITICAL |
| 3. 边界与回归风险 | 高复杂度、重构或并发/IO 改动 | 异常分支、空值/竞态、向后兼容性、重构后测试用例数是否缩水、有无隐藏回归 |
| 4. 注释卫生与根因审查 | 变更含源码注释变动、新增 `~keep`/lint 抑制，或项目启用 `.uncomment.toml` | 优先假设 pre-commit 已做确定性去噪，聚焦审计 diff 中**被保留/纳入的注释**：(1) 新增 `~keep` 是否确为无法改变的外部平台/协议/供应商怪癖，而非掩盖自有代码坏味道的借口；(2) lint/类型抑制（`oxlint-disable`、`eslint-disable`、`@ts-ignore`/`@ts-expect-error` 等）是否压制真实正确性/安全缺陷；(3) 约束型注释（`IMPORTANT`、`do not remove`、`注意不得修改` 等）是否应编码为类型、运行时断言、测试或人类定理后删除；(4) `@llmanspec:` 锚点是否仍指向真实有效的 `@req:rN`/场景；(5) 环境已装 `uncomment` 且启用配置时，只读复跑 `uncomment --check --changed-lines --base <merge-base> .` 核验无漏网注释 |

第 4 侧面判定分级：

- **CRITICAL**：启用配置的项目上 `uncomment --check` 复跑失败；压制真实正确性/安全缺陷的 lint/类型抑制；指向已失效或错误需求的伪造 `@llmanspec:` 锚点。
- **WARNING**：无外部根因证明的 `~keep` 或自有代码 workaround 注释（须重构消除）；本可编码为类型/测试/人类定理的约束型注释；过时的文档注释。
- **SUGGESTION**：可进一步精简或以更好命名替代的边界解释。

### 派发铁律（文件指针模式，防信息污染）

- **只投喂客观工件指针**：向独立裁判子代理仅传入 `git diff <merge-base>..HEAD`（或分支范围）、变更涉及的 `llmanspec/specs/*.feature` 路径、`llmanspec/theorems/` 路径与目标 change id。
- **绝不传入选手推理历史**：不得把选手的思路辩解、自评结论或“我为什么觉得没问题”塞给裁判。
- **只读隔离**：裁判只读代码与跑只读校验/测试命令，不直接改业务代码。

## 第三阶段：汇总与判定

收集全部独立裁判的中立发现，按严重级别汇总呈现：

- **CRITICAL**：违反规格合约、违背人类定理、门禁复跑不通过、未用 `--check` 冒充 harness 通过、严重逻辑缺陷或安全漏洞。**存在任意 CRITICAL 必须打回选手修复**，修复后重跑门禁并派发全新裁判复审。
- **WARNING**：边界欠缺、测试覆盖偏弱或潜在维护隐患。说明风险并交人类决定是否当次修复。
- **SUGGESTION**：可读性或结构优化建议，不阻塞放行。



---
> 版本与输出提示：本技能随 `llman-sdd 0.12.2` 生成。若 CLI 报版本漂移，请运行 `llman-sdd init --update` 同步最新技能与托管块；执行任何 `llman-sdd` 子命令后请完整阅读输出中的 `next:` / `hint` / stderr `[NOTE]`。
