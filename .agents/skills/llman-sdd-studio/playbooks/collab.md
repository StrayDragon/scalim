# Playbook：Studio 协商与评论修订（Collab）

当收到 Studio 导出的 Prompt、草稿 ID 或审阅评论时，按本手册协作。

## 核心纪律

- **严守默认分支写保护**：不得在默认分支（如 `main`）静默改写 `llmanspec/specs/`。
- **仅用真实 Studio CLI 命令**：不得虚构子命令。

## 协商流程

1. **核验草稿与差异**：
   - 运行 `llman-sdd studio diff <draft-id>` 查看人类在画布上提出的变更。
   - 运行 `llman-sdd studio validate <draft-id>` 校验草稿语法与拓扑。
2. **分析可行性与不可达回执**：
   - 对照代码库与 `llmanspec/theorems/` 评估草稿是否可执行、是否与硬不变量冲突。
   - 若某条修改不可达或存在前置缺口，通过 `llman-sdd studio comment reply <draft-id> --comment-id <id> --body "<结构化不可达原因与备选方案>"` 回复人类，不要强行覆盖。
3. **修订与三出口落地**：
   - 需要回写草稿修订时运行 `llman-sdd studio revise <draft-id>`。
   - 确认落盘时走三条合规出口之一：① 已在特性分支上直接同步并提交；② 经 `llman-sdd change new` + `llman-sdd change start` 绑定特性分支后落盘；③ 仅回写修订草稿待人类确认后再合并。
