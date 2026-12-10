---
name: llman-sdd-change
description: 跨会话立项、多任务 depends_on 依赖规划、绑定 sdd/ 特性分支或 worktree、栈式重栈(restack)、延后(changes_deferred)与 change archive 收口时使用；常规小改直接编码测试。
metadata:
  version: "0.13.2"
  ethics.risk_level: medium
  ethics.prohibited_actions: 默认分支改写 specs；将 change archive 写入 tasks.md；跳过 --check 宣称通过。
  ethics.required_evidence: 规划前定理核对；干净工作区与 `validate <id> --check --strict` 真实结果。
  ethics.refusal_contract: 目标与项目定理冲突或缺少分支绑定前提时立即停机上报。
  ethics.escalation_policy: 批量规划命中定理、依赖或合并冲突时升级人类裁决。
---

# llman-sdd-change：轻量规划、栈式依赖与收口

## 1. 规划前先查定理

创建单个或一批 change 前，先运行 `llman-sdd theorem list` 对照全部计划目标与活跃项目定理；存在潜在冲突须在立项阶段暴露给人类裁决。

## 2. 自由工作区与延后纪律

- `llmanspec/changes/<id>/` 仅 `proposal.md` 为必需文件（自由正文 + frontmatter）；`design.md`、`tasks.md`、草图、原型脚本或交互式 HTML 均可选。
- 若使用 `tasks.md`：只列实现与验证项（收口 `change archive` 为流水线步骤，不得列为待办）；前后对比类判据须在特性分支相对 `merge-base` 测量，重构任务须核对测试用例数。
- **延后（移动即语义）**：直接 `mv llmanspec/changes/<id> llmanspec/changes_deferred/`（零改原 `proposal.md`），并同步清理活跃提案指向它的 `depends_on`；移回重启时再统一修订。

## 3. 标准推进流

1. **立项与栈式绑定**：
   - `llman-sdd change new <id>`（或 `--from "<描述>"`）起草 `proposal.md`。
   - 默认分支草拟后先 `git commit` 草案保持工作树干净，再运行 `llman-sdd change start <id>`（并行加 `--worktree`，预演加 `--dry-run`），约定 `sdd/` 分支前缀。
   - `depends_on` 恰有唯一已绑定活跃前驱时自动从前驱分支栈式分叉（可用 `--no-stack` 或 `--base <branch>` 覆写；菱形多前驱零写入拒绝）。`--worktree` 模式下建议先提交绑定元数据以免阻塞下游重栈。
2. **先对齐规格再实现**：
   - 仅高层边界、状态、流程或决策矩阵变化时在绑定分支更新 `llmanspec/specs/`，否则在 `proposal.md` 置 `needs_specs_change: false`。
   - 可先仅提交规格改动，跑 `llman-sdd validate --specs --strict` + `llman-sdd studio validate --specs`；需要图谱预览时提示人类运行 `llman-sdd studio serve --open`。实现阶段编辑与验证串行。
3. **重栈与并发检查**：
   - 上游推进或冲突恢复时运行 `llman-sdd change restack <id>`（支持 `--onto <branch>` / `--dry-run`）。
   - 同级无依赖活跃分支不得并发修改同一 `.feature`（`llman-sdd validate --changes` 会报 `concurrent spec overlap`）。
4. **常用查询**：`llman-sdd list`、`llman-sdd graph --output human`、`llman-sdd show <id>`、`llman-sdd change diff <id>`。

## 4. 按需子手册与收尾门禁

| 场景 | 子手册 |
| --- | --- |
| 仅沉淀排期草案（不切分支、不改 specs） | `playbooks/draft.md` |
| 独立裁判通过后合并删盘与级联重栈收口 | `playbooks/archive.md` |

- **收尾必检**：逐级验证至 `llman-sdd validate <id> --check --strict` + `llman-sdd theorem check --deny-changes --run-verify`，再调用 `llman-sdd-review` 完成独立只读裁判核验。
