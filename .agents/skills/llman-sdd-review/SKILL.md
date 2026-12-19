---
name: llman-sdd-review
description: 代码改动后执行独立只读代码审查、合入前门禁复验、项目定理语义违背排查与注释卫生（~keep/uncomment）核验时使用；严禁选手自审。
metadata:
  version: "0.14.0"
  ethics.risk_level: high
  ethics.prohibited_actions: 选手自审放行；传递选手推理历史；不复跑 --check --strict 与 theorem check。
  ethics.required_evidence: 独立裁判亲自复跑 `theorem list --full`、`theorem check --deny-changes --run-verify` 与 `validate --check --strict`。
  ethics.refusal_contract: 无独立可执行命令子代理时拒绝自审，按 review.handoff_mode 停机交接人类。
  ethics.escalation_policy: 任意 CRITICAL 或达最大返工轮次仍未收敛时立即上报人类。
---

# llman-sdd-review：独立只读裁判与定理深度核验

核心铁律：**严禁选手自审**。仅作调度者派发全新独立只读子代理，只投喂客观工件指针（diff 范围、相关 `specs/`、`theorems/` 与 change id），严禁传入选手推理历史。

- **Diff 定界**：栈式分支优先按 `proposal.md` 的 `base_branch`（或 `llman-sdd change diff <id>`）定界；其余分支按 `git diff <merge-base>..HEAD` 定界，避免把上游未合并改动混入审查。

## 1. 环境预检（`review-agent-env-preflight`）

- **不满足完整裁判条件**（无子代理能力，或只读探索子代理被禁用只读 Shell 命令无法复跑 CLI 门禁）：立即停止自审，读取 `llmanspec/config.yaml` 的 `review.handoff_mode`（缺省 `ask`）：
  - `ask`：简短询问人类是否输出独立审查 Prompt；
  - `inline`：直接输出独立审查 Prompt；
  - `file`：写入 `review.handoff_file`（缺省 `.llman-sdd/review-handoff.md`）并回报路径，停机等待人类。
- **满足条件**：按复杂度派发 1–4 个独立只读裁判并行交叉核验（只准执行只读命令，禁止写文件）。

## 2. 多侧面独立审查（首要核查项目定理）

| 侧面 | 时机 | 核心核对项 |
| --- | --- | --- |
| **1. 项目定理、规格与术语（必检）** | 始终执行 | 亲自运行 `llman-sdd theorem list --full` 与 `llman-sdd theorem check --deny-changes --run-verify`；穿透审查脚本查不出的**语义与隐性违背**（挪出 `scope`、间接封装或削弱测试绕过约束、触碰 `llmanspec/theorems/`）；核对 `specs/` 合约与 `llmanspec/glossary/` 的 `not` 排除边界；涉及新增或修改图谱时，核验其是否为 load-bearing（具备决策价值、读者、维护归属与稳定行为绑定），纯索引、模块内部实现细节或无信息增量图判 `WARNING` 建议降级或删图，不以覆盖率为由要求补图、强转 GWT 或全量补锚点 |
| **2. 真实门禁与证据** | 中/高复杂度 | 亲自复跑 `llman-sdd validate <id> --check --strict`（或 `llman-sdd validate --specs --check --strict`）；核对前后对比是否在分支相对 `merge-base` 测量；与选手报告不符即判 `CRITICAL` |
| **3. 边界与回归** | 重构/并发/IO | 异常分支、空值与竞态、向后兼容性、重构后测试用例数是否缩水 |
| **4. 注释卫生与根因审查** | 含注释/`~keep`/lint 抑制或有 `.uncomment.toml` | 按下方 5 条清单逐项审计 |

**注释卫生 5 条审计清单**：
1. `~keep` 须有外部平台或协议怪癖证明，否则判 `WARNING`。
2. 压制正确性或安全缺陷的 lint/类型抑制判 `CRITICAL`。
3. 约束型注释应转为类型、测试或项目定理。
4. 失效的 `@llmanspec:` 锚点判 `CRITICAL`。
5. 仓库启用 `.uncomment.toml` 时复跑 `uncomment --check --changed-lines --base <merge-base> .`，失败判 `CRITICAL`。

## 3. 分级、收敛控制与结论

- **归属标注**：明确标出 `NEW`（本次引入）或 `PRE_EXISTING`（既有问题，不阻断当前变更）。
- **严重级别**：
  - `CRITICAL`：直接或语义违背 `hard` 定理、违背规格、门禁复跑失败、伪造证据或严重缺陷——**必须打回修复**。
  - `WARNING`：边界薄弱、无外部根因的 `~keep` 或维护隐患，交人类决定。
  - `SUGGESTION`：可选改进，不阻塞放行。
  - 无问题时明示 `NO_ISSUES`。
- **收敛上限（默认 2–3 轮）**：复审裁判**只核验返工改动与门禁复跑结果**，避免反复新增次要挑剔；达上限仍未收敛时立即停机交人类裁决。
