# Playbook：Studio 新项目接入与反向提炼图谱（Onboard）

当项目首次接入 Studio，或需要从已有代码库反向提炼业务状态机与流程图时，按本手册执行。

## 步骤

1. **检查初始化与前置约束**：确认存在 `llmanspec/config.yaml` 与 `llmanspec/specs/`（未初始化先运行 `llman-sdd init`）；若存在 `llmanspec/theorems/` 或 `llmanspec/glossary/`，先运行 `llman-sdd theorem list` / `llman-sdd glossary list`。
2. **只读扫描业务主干**：阅读核心入口、状态流转与关键分支代码，识别高价值状态机或主流程（聚焦核心领域逻辑，不逐文件照搬实现细节）。
3. **在特性分支反向提炼图大纲**：
   - 切至非默认特性分支（`git switch -c` 或 `llman-sdd change new` + `change start`）。
   - 参照 `llman-sdd-specs` 的 `references/graph-dsl.md`（或运行 `llman-sdd spec transitions` 查看图方言列名与校验规则），用 `llman-sdd spec new <capability>` 创建骨架，移除骨架占位 `TODO-acceptance` 后写出 0 步 `@state` / `@flow` / `@decision_table` / `@nodes` 场景大纲。
4. **校验并拉起审阅**：
   - 运行 `llman-sdd studio validate --specs` 与 `llman-sdd validate --specs --strict` 确保 0 error / 0 warning。
   - 提示人类运行 `llman-sdd studio serve --open` 打开工作台；Agent MUST NOT 自行启动 Hub，只在人类给出 `<base>` 后于结束语附直达链接。

## 反向提炼最小图大纲示例

```gherkin
# language: zh-CN
# purpose: 演示反向提炼的最小可解析业务流程图。

功能: onboard-example

  @req:r1
  规则: 订单提交主流程
    新订单经校验后进入支付或拦截结束。

    @flow
    场景大纲: 订单提交分流
      例子:
        | 当前步骤 | 分支 | 下一步 |
        | 接收订单 | 参数合法 | 发起支付 |
        | 接收订单 | 参数非法 | [结束:拒绝订单] |
        | 发起支付 | 支付成功 | [结束:订单完成] |
```
