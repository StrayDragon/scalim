# Playbook：直改代码漂移对账与四类分流（Drift）

当代码已被直接修改，需要核对实现与 `llmanspec/specs/` 之间的漂移切片时，按本手册处理。

## 第一步：获取最小漂移切片

运行 `llman-sdd studio drift`（可结合项目变更范围）获取本次代码改动的最小漂移切片包，不要靠猜测通读全仓。

漂移锚点统一写成 `@llmanspec:req:rN`（规则级）或 `@llmanspec:req:rN#<场景名>`（场景级）；场景名含空白时写成 `@llmanspec:req:rN#"带空格 场景"`。`rN` 必须匹配 `^r\d+$`，锚点 token 必须整体合法（`r12-sub`、`r12abc`、`r1#`、`r1# foo` 一律按普通注释忽略，不会回退成 `r12`/`r1`）。

各语言注释写法示例：

```ts
// @llmanspec:req:r1
// @llmanspec:req:r1#待办生命周期
/* @llmanspec:req:r1#"带空格 场景" */
```

```python
# @llmanspec:req:r1
# @llmanspec:req:r1#待办生命周期
```

```rust
// @llmanspec:req:r1
/// @llmanspec:req:r1#待办生命周期
```

```sql
-- @llmanspec:req:r1
```

```html
<!-- @llmanspec:req:r1 -->
```

标注范围：**仅在核心状态机、流程与规则实现入口轻标注**（状态迁移、守卫、决策分支、对外命令入口）。胶水代码、DTO、测试夹具与自动生成文件不加锚点，避免注释噪音与维护回归。

## 第二步：四类直改代码分流法则

逐条对照切片与既有规格、人类定理，严格按以下四类分流：

| 漂移类别 | 判定特征 | 处置动作 |
| --- | --- | --- |
| 1. 纯内部重构 | 不改变任何外部行为、状态迁移或接口合约 | 放行，无需修改 specs |
| 2. 合规细化 | 在原有合约允许范围内补充实现细节或边界处理 | 向人类提出是否补充规格细化的建议，不强制改写 |
| 3. 破坏既有真理 | 违反已有规格合约或 `llmanspec/theorems/` 硬不变量 | **修代码**，恢复对既有真理的遵守，禁止倒改规格迁就错误代码 |
| 4. 业务意图变化 | 需求语义本身发生了有意的演进或变更 | 不直接覆盖 specs；使用 `llman-sdd studio drift --write-state` 推送反向建议到 Studio，由人类审阅确认后再落盘 |

## 第三步：核验收尾

处理完毕后，运行 `llman-sdd studio validate --specs` 与 `llman-sdd validate --check --strict` 确认零回归。
