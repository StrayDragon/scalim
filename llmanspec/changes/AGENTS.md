<!-- LLMANSPEC:START -->

<!-- 由 `llman-sdd init [--update]` 自动维护 -->

# 变更规划工作区（`llmanspec/changes/`）

本目录存放**跨会话立项、多任务 `depends_on` 与栈式特性分支规划**（每项一个 `<id>/proposal.md`）；日常小改直接编码测试即可。

## 规划与生命周期纪律

1. **自由工作区**：`llmanspec/changes/<id>/` 仅 `proposal.md` 为必需文件（正文自由格式，frontmatter 含 `title`/`depends_on`）；`design.md`、`tasks.md`、草图、原型脚本或交互式 HTML 均可选。
2. **洁净树绑定与栈式分叉**：默认分支草拟后先 `git commit` 草案，再运行 `llman-sdd change start <id>` 绑定 `sdd/<id>` 分支（单一未合并绑定前驱自动栈式分叉；worktree 模式建议先提交绑定元数据）。
3. **收口边界**：可选 `tasks.md` 只列实现与验证项，收口归档属于流水线步骤；合并前须工作区干净并通过 `llman-sdd validate <id> --check --strict`。
4. **归档删盘与延后移出**：
   - 收口：`llman-sdd change archive <id>` 合并目标分支、删除本目录、自动剪枝下游 `depends_on` 并级联重栈。
   - 延后：直接将整个 `<id>/` 目录原样移至 `llmanspec/changes_deferred/`（零编辑原文件），并同步清理活跃队列指向它的 `depends_on`。

## 常用命令

- 查看队列与依赖：`llman-sdd list`、`llman-sdd graph --output human`、`llman-sdd show <id>`
- 生命周期：`llman-sdd change new <id>`、`llman-sdd change start <id>`、`llman-sdd validate <id> --check --strict`、`llman-sdd change restack <id>`、`llman-sdd change archive <id>`
<!-- LLMANSPEC:END -->
