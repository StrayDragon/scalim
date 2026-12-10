<!-- LLMANSPEC:START -->

<!-- 由 `llman-sdd init [--update]` 自动维护 -->

# 延后变更存放区（`llmanspec/changes_deferred/`）

本目录存放暂缓推进的变更草案；不参与 `llman-sdd list`、`llman-sdd graph` 与 `llman-sdd validate --changes` 扫描，保持 `llmanspec/changes/` 聚焦当前可推进工作。

## 核心纪律（移动即语义）

1. **只移目录，不改原稿**：延后变更时直接执行 `mv llmanspec/changes/<id> llmanspec/changes_deferred/`（零编辑原文件）——目录位置本身即完整表达延后语义，节省 Token。
2. **同步清理活跃依赖**：若其他活跃提案的 `depends_on` 指向刚延后的 `<id>`，同步从活跃提案移除该依赖（或一并移入本目录）。
3. **重启时再统一修订**：移回 `llmanspec/changes/<id>/` 后，再结合最新代码基线、活规格与已归档依赖统一修订 `proposal.md`、拆分或合并提案。
4. **移回后再绑定分支**：本目录仅存草案，不直接绑定开发分支。

## 标准操作

- 延后：`mv llmanspec/changes/<id> llmanspec/changes_deferred/`
- 恢复：`mv llmanspec/changes_deferred/<id> llmanspec/changes/` → 修订 `proposal.md`（清理已归档 `depends_on`）→ `llman-sdd validate <id>` → `git commit` → `llman-sdd change start <id>`
- 刷新托管说明：`llman-sdd init --update`
<!-- LLMANSPEC:END -->
