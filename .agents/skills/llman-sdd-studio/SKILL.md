---
name: llman-sdd-studio
description: 启动 Studio 工作台预览、新项目接入或从代码反向提炼图谱、消费 Studio 草稿/评论/修订协商（diff/revise/comment/apply）或执行 studio drift 代码漂移对账时使用；纯编写/体检 .feature 规格用 llman-sdd-specs。
metadata:
  version: "0.13.2"
  ethics.risk_level: medium
  ethics.prohibited_actions: 默认分支改写 specs；编造 studio 子命令；跳过漂移分流覆盖人类真源。
  ethics.required_evidence: 落盘前通过 `llman-sdd studio validate`。
  ethics.refusal_contract: 修订与项目定理冲突或存在未决分歧时停止写入并交人类裁决。
  ethics.escalation_policy: 遇写保护拦截或业务意图漂移时通知人类通过 Studio 审阅。
---

# llman-sdd-studio：可视化图谱工作台、协商与漂移对账

## 1. 核心命令与深链公式（全仓唯一权威）

- 人类启动工作台（恒前台常驻，缺省不开浏览器）：`llman-sdd studio serve`
- 人类启动并打开浏览器：`llman-sdd studio serve --open`
- 已有活 Hub 时 `serve` 打印现有入口 URL 并退出 1；先 `llman-sdd studio stop` 再重启
- 校验图谱与查看草稿差异：`llman-sdd studio validate --specs`、`llman-sdd studio diff <draft-id>`

Agent MUST NOT 运行 `llman-sdd studio serve`（前台常驻会阻塞会话），也不得自行拉起或复用 Hub。

### 结束语 Studio 直达深链拼接规范

人类已运行 `llman-sdd studio serve --open` 并给出 `<base>` 时，凡涉及 `@state`/`@flow`/`@decision_table`/`@nodes` 图谱新增或修改，输出结束语前拼接直达链接（`<base>` 形如 `http://127.0.0.1:<port>/p/<encodedWsKey>`；若带 `?auth=<token>` 则下列参数首字符 `?` 改用 `&`），并同时附上**变动 `.feature` 路径链接**：

| 目标类型 | 拼接格式 | 关键编码注意 |
| --- | --- | --- |
| `@state` / `@flow` 图谱 | `<base>?kind=machine&target=<encodedKey>` | `rN#场景名` 经 `encodeURIComponent`（**`#` 必编为 `%23`**）；无 `@req` 草案用 `draft:<capability>#<场景名>` |
| 嵌套子图直达 | 在上方 URL 后追加 `&nest=<rootKey>,<subKey>` | 逗号分隔从 Tab 根机到目标子图的编码后机器 key |
| `@decision_table` 或能力文档 | `<base>?kind=doc&target=<capability>` | 直开能力文档/What-If 决策表 Tab |
| 顶层森林聚焦某能力 | `<base>?kind=macro&target=default&focus=forest%3A<capability>` | 在总览画布高亮并居中该能力节点 |

## 2. 按需子手册

| 场景 | 子手册 |
| --- | --- |
| 新项目接入 Studio 或从已有代码反向提炼业务图谱 | `playbooks/onboard.md` |
| 消费 Studio Prompt/深链、评论回复、草稿修订与写保护三出口 | `playbooks/collab.md` |
| 直改代码后核对 `--since` / `--trace` 漂移切片与四类分流 | `playbooks/drift.md` |
