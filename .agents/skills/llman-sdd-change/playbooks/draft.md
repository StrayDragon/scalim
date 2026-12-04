# Playbook：轻量草案记录（Draft）

仅把想法沉淀为 `proposal.md` 以便后续排期或讨论时使用；不切分支、不建 `tasks.md`、不改 `llmanspec/specs/`。

## 步骤

1. 运行 `llman-sdd change new <id>`（或 `llman-sdd change new --from "<描述>"`）生成骨架。
2. 补齐 frontmatter（`title` 一句话概念标题、`depends_on`、`needs_specs_change`）以及正文 `## Why`、`## What Changes`、`## Capabilities`、`## Impact`。
3. 运行 `llman-sdd validate <id>` 确认结构合法后即止，把下一步选择权交还人类。
