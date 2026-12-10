# Playbook：轻量草案记录（Draft）

仅把想法沉淀为排期草案以便讨论或组织依赖时使用；不切分支、不建 `tasks.md`、不改 `llmanspec/specs/`。

## 步骤

1. 运行 `llman-sdd theorem list` 核对新想法与活跃项目定理是否存在冲突；若冲突先向人类暴露并确认。
2. 运行 `llman-sdd change new <id>`（或 `llman-sdd change new --from "<描述>"`）生成骨架。
3. 补齐 `proposal.md` 的 frontmatter（`title`、`depends_on`、`needs_specs_change`）与自由正文摘要；必要时可在同一目录补充草图、交互式 HTML 或笔记。
4. 运行 `llman-sdd validate <id>` 确认结构合法后即止，把下一步选择权交还人类（后续若在默认分支启动 `change start <id>`，先 `git commit` 草案保持工作树干净）。
