# Playbook：变更合并与归档收口（Archive）

在独立审查通过（无 CRITICAL）且准备合并回基准分支时执行。

## 收口前核对

1. 确认当前位于该 change 的绑定特性分支且工作区干净（`git status` 无未提交改动）。
2. 若存在 `tasks.md`，确认全部实现与验证任务已勾选（未勾项会阻断收口）。
3. 确认已完成独立裁判核验（见 `llman-sdd-review`）。

## 执行收口

- `llman-sdd change archive <id>` 是唯一收口命令：合并前会自动执行校验 sweep、已配置的 `specs.check_command` 与 `specs.check_dangling_bdd_command`（因此收口前不必额外重复跑一遍 `specs.check_command`），随后将特性分支合并到目标分支、重命名目录到 `llmanspec/changes/archive/<YYYY-MM-DD>-<id>` 并自动生成单条 `archive(sdd): <id>` 提交。
- 如需预览改名计划，先运行 `llman-sdd change archive <id> --dry-run`。
- 若遇到合并冲突，按输出提示手工解决冲突后再完成收尾，不得强行丢弃目标分支改动。
