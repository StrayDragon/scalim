---
name: llman-sdd-change
description: 需要跨会话立项追踪、绑定特性分支、规划多步骤变更或归档收口时使用；清晰的小改动可直接实施，不必强走本流程。
metadata:
  version: "0.12.2"
  ethics.risk_level: medium
  ethics.prohibited_actions: 禁止在默认分支直接改写 specs；禁止把 change archive 写成 tasks.md 任务项；禁止跳过真实 harness 宣称验证通过。
  ethics.required_evidence: 收口前须具备干净工作区、specs 已在绑定分支落地（或显式设 needs_specs_change 为 false）及 `llman-sdd validate <id> --check --strict` 真实通过证据。
  ethics.refusal_contract: 变更目标与人类定理冲突或缺少必要分支绑定前提时拒绝继续并说明缺口。
  ethics.escalation_policy: 遇到跨变更依赖冲突、高风险合约破坏或收口合并冲突时升级由人类裁决。
---

# llman-sdd-change：可选跨会话变更脚手架

用于中大型、跨会话或需要显式分支与规格落盘追踪的变更；**日常清晰的小改动不需要创建 change 目录**。

## 结果导向原则（零多余仪式）

- `design.md` 与 `tasks.md` 均为**可选工件**：缺席时 `show` 的 `stage-complete` 与 `tasks-done` 自动豁免通过；仅在变更复杂、需要记录方案决策或拆解跨会话清单时再按需创建。
- 若编写 `tasks.md`：**只列实现与验证任务**，`change archive` 是收口流水线步骤，**不得列为任务**；涉及前后对比的完成判据须注明在 change 特性分支上相对 merge-base 测量，重构类任务须对比测试用例数。

## 标准推进步骤

1. **立项与分支绑定**：
   - 创建提案：`llman-sdd change new <id>`（或 `--from "<描述>"` 自动派生）
   - 干净工作树下绑定特性分支：`llman-sdd change start <id>`（并行多任务可加 `--worktree`）
2. **落地 specs 与实现**：
   - 需要修改行为合约时，在绑定分支上按 `llman-sdd-specs` 编辑 `llmanspec/specs/*.feature` 并提交；不改合约则在 `proposal.md` frontmatter 设置 `needs_specs_change: false`。
   - 实施代码与测试，编辑与验证命令保持串行。
3. **验证阶梯与独立审查**：
   - 逐级验证：定向单测 → 定向 BDD → `llman-sdd validate <id> --check --strict`（`validate` 缺省只跑结构门，真实 harness 证据必须带 `--check`）。
   - 收口前加载 `llman-sdd-review` 走独立裁判审查（选手不得自审放行）。
4. **查看状态与差异**：
   - 状态总览：`llman-sdd show <id>`、`llman-sdd list`、`llman-sdd graph <id>`
   - 变更范围：`llman-sdd change diff <id>`

## 按需子手册

| 场景 | 子手册 |
| --- | --- |
| 只把想法记成 `proposal.md`（不建 `tasks.md`、不改 specs、不切分支） | 读取 `playbooks/draft.md` |
| 独立审查通过后执行合并与归档收口 | 读取 `playbooks/archive.md` |

---
> 版本与输出提示：本技能随 `llman-sdd 0.12.2` 生成。若 CLI 报版本漂移，请运行 `llman-sdd init --update` 同步最新技能与托管块；执行任何 `llman-sdd` 子命令后请完整阅读输出中的 `next:` / `hint` / stderr `[NOTE]`。
