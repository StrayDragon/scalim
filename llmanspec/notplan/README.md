# notplan

本目录用于沉淀尚未进入正式变更工作流的备忘与讨论记录；变更草案统一放在 `llmanspec/changes_deferred/`。

## 边界与约束

- 本目录不是 `llmanspec/changes/` 下的 active change；`llman-sdd list` 不会列出。
- 本目录内容属于 `llmanspec/` 范围，会被 `just llmanspec-sanitize` 扫描（避免私有字面量进入可共享工件）。
- 备忘不要求完备或可实现；需要推进时再转为 active change。

## 如何转正为 active change

1. 用 `llman-sdd-change` 立项：`llman-sdd change new <id>`（建议 `c<priority>-<kebab-case>` 命名）。
2. 把对应备忘或 `llmanspec/changes_deferred/<id>/` 中的 proposal/design/specs/tasks 迁入新建 change 目录。
3. 运行 `just llmanspec-check` 与 `just qa`，确保 sanitize/validate 与 repo 门禁通过。
4. 完成后用 `llman-sdd change archive <id>` 收口。

## 备忘索引

- [Perf ROI 判断链路（2026-08-11）](./2026-08-11-perf-roi-judgment-chain.md)：内存优先立场、候选决策树。
- [跨语言数据层（Fory vs Arrow，2026-09-26）](./2026-09-26-apache-fory-cross-language-data.md)：选型备忘。
