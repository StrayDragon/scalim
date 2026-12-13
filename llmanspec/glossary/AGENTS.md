<!-- LLMANSPEC:START -->

<!-- 由 `llman-sdd init [--update]` 自动维护 -->

# 项目术语表（`llmanspec/glossary/`）

本目录沉淀**本项目特有的复合概念、自造缩写与受控词条**，消除跨会话与子代理语义偏差；不加 OS 强锁，走常规 Git Review（人类主导、Agent 可提议增补）。

## 编写纪律

1. **只收项目特有概念**：聚焦项目专属词条，不收录行业通用词（如 API、HTTP、CI）。
2. **`[[术语]]` 字面形态**：`name` 与 `aliases` 均写成 `[[...]]`（如 `name: "[[结算窗口]]"`），保证全文 1:1 精确命中。
3. **用 `not` 划清排除边界**：在 `not` 字段明确列出易混淆的邻近概念。
4. **软锚点不阻断重构**：`anchors` 指向包/目录边界、`@req` 锚点或稳定 CLI 入口；失效锚点仅报 `WARNING`，不阻断 CI。
5. **紧凑摘要**：`summary` 控制在一句话（建议 ≤ 35 字），保持 `glossary list` 索引极简。

## 常用命令

- 初始化目录与示例：`llman-sdd glossary init`（刷新 `$schema` 头加 `--refresh-schema`）
- 检索与校验：`llman-sdd glossary list`、`llman-sdd glossary show "[[术语]]"`、`llman-sdd glossary check`
<!-- LLMANSPEC:END -->
