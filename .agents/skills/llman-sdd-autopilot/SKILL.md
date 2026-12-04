---
name: llman-sdd-autopilot
description: 仅手动触发：在已明确规格与人类定理的前提下，驱动选手实现、真实门禁校验与独立只读裁判交叉核验的自治闭环。
disable-model-invocation: true
metadata:
  version: "0.12.1"
  ethics.risk_level: high
  ethics.prohibited_actions: 禁止未经用户显式调用擅自启动自治循环；禁止绕过独立裁判自审放行；禁止突破重试上限无限循环；禁止修改 llmanspec/theorems/。
  ethics.required_evidence: 每轮闭环均须具备 `llman-sdd validate --check --strict`、`llman-sdd theorem check` 与独立只读裁判（llman-sdd-review）无 CRITICAL 的真实结果。
  ethics.refusal_contract: 遇人类定理冲突、需求存在高风险业务歧义、环境不支持独立子代理或连续失败达到重试上限时立即停机并汇报现场。
  ethics.escalation_policy: 停机时输出已完成项、失败原因与可选人工决策路径，等待人类介入后再继续。
---

# llman-sdd-autopilot：受控自治执行闭环（仅手动触发）

当人类已在专注时段明确了 `llmanspec/specs/` 与 `llmanspec/theorems/`，希望 Agent 持续推进「实现 → 门禁 → 独立裁判复审 → 修复」闭环时，由用户显式调用启动。

## 启动前预检

1. 检查是否命中 `llmanspec/theorems/` 硬不变量：先运行 `llman-sdd theorem check`。
2. 检查当前环境是否支持派发独立子代理：若不支持，明确提示无法在单会话中完成无偏独立裁判闭环，询问人类是改为人工分步推进还是只跑到门禁后停机交接。
3. 明确本次循环的目标范围（指定 change id 或明确的任务目标）与最大返工轮次（默认 3 轮）。

## 闭环步骤

1. **选手实施**：按规格与定理实现代码与测试，编辑与验证严格串行。
2. **硬门禁核验**：运行 `llman-sdd validate <id> --check --strict`（或项目全量 QA 门禁）与 `llman-sdd theorem check`。失败则定位根因修复，不带病进入审查。
3. **独立只读裁判审查**：加载并严格执行 `llman-sdd-review`，派发全新只读子代理按多侧面核验 diff、specs、theorems 与真实门禁。
4. **分流决策**：
   - 无 `CRITICAL`：闭环达标，汇报结果（是否执行 `llman-sdd change archive <id>` 视用户事先授权而定）。
   - 存在 `CRITICAL` 且未达重试上限：将中立问题清单交回选手修复，然后回到第 2 步并派发**全新**裁判复审。
   - 存在 `CRITICAL` 且达到重试上限、或遇人类定理冲突/需求歧义：**立即停机**，完整报告现场与阻塞点，交由人类裁决。

---
> 版本与输出提示：本技能随 `llman-sdd 0.12.1` 生成。若 CLI 报版本漂移，请运行 `llman-sdd init --update` 同步最新技能与托管块；执行任何 `llman-sdd` 子命令后请完整阅读输出中的 `next:` / `hint` / stderr `[NOTE]`。
