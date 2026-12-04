---
name: llman-sdd-studio
description: 使用 llman-sdd Studio 进行可视化规格协商、新项目反向提炼图谱、处理 Studio 导出 Prompt/评论或核对直改代码漂移时使用。
metadata:
  version: "0.12.2"
  ethics.risk_level: medium
  ethics.prohibited_actions: 禁止在默认分支直接改写 llmanspec/specs/；禁止编造不存在的 studio 子命令；禁止跳过漂移分流直接覆盖人类真源。
  ethics.required_evidence: 任何草稿或图规格落盘前须经 `llman-sdd studio validate` 校验通过。
  ethics.refusal_contract: Studio 修订意图与人类定理冲突或存在未决业务分歧时停止写入并交由人类裁决。
  ethics.escalation_policy: 遇到默认分支写保护拦截或业务意图变更漂移时升级通知人类通过 Studio 审阅。
---

# llman-sdd-studio：可视化规格协商与漂移对账

用于操作 `llman-sdd Studio`（Web 可视化图谱与协商层）。

## 常用基础命令

- 启动可视化界面：`llman-sdd studio open`
- 校验图规格：`llman-sdd studio validate --specs`
- 查看草稿差异：`llman-sdd studio diff <draft-id>`

## 按需场景路由

命中以下专项场景时，先读取同目录对应子手册再执行：

| 场景 | 子手册 |
| --- | --- |
| 新项目首次接入 Studio，或从陌生仓库代码反向提炼可解析业务图谱 | 读取 `playbooks/onboard.md` |
| 消费 Studio 导出 Prompt / 透明深链、处理评论修订层与写保护三出口 | 读取 `playbooks/collab.md` |
| 直改代码后核对 Runtime Trace 或 `@llmanspec:` 漂移切片（四类分流法则） | 读取 `playbooks/drift.md` |

---
> 版本与输出提示：本技能随 `llman-sdd 0.12.2` 生成。若 CLI 报版本漂移，请运行 `llman-sdd init --update` 同步最新技能与托管块；执行任何 `llman-sdd` 子命令后请完整阅读输出中的 `next:` / `hint` / stderr `[NOTE]`。
