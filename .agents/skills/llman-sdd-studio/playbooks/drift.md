# Playbook：直改代码漂移对账与四类分流（Drift）

当代码已被直接修改，需要核对实现与 `llmanspec/specs/` 之间的漂移切片时，按本手册处理。

## 第一步：获取最小漂移切片（必选 `--since` 或 `--trace`）

- 按 Git 变更切片对账：`llman-sdd studio drift --since <base_branch|HEAD~1>`
- 按运行时轨迹对账：`llman-sdd studio drift --trace <jsonl-path>`

漂移锚点统一写成 `@llmanspec:req:rN`（规则级）或 `@llmanspec:req:rN#<场景名>`（场景级）；场景名含空白写成 `@llmanspec:req:rN#"带空格 场景"`。`rN` 须匹配 `^r\d+$`，整体非法形态（如 `r12-sub`、`r1#`）按普通注释忽略。

各语言轻量标注示例（仅标注状态迁移、守卫、决策分支与对外入口，胶水/DTO/夹具不标注）：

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

## 第二步：四类直改代码分流法则

逐条对照切片与既有规格、项目定理，严格按四类分流：

| 漂移类别 | 判定特征 | 处置动作 |
| --- | --- | --- |
| 1. 纯内部重构 | 不改变任何外部行为、状态迁移或接口合约 | 放行，无需修改 specs |
| 2. 合规细化 | 在原有合约允许范围内补充实现细节或边界处理 | 向人类提出是否补充规格细化的建议，不强制改写 |
| 3. 破坏既有真理 | 违反已有规格合约或 `llmanspec/theorems/` 硬不变量 | **修代码**恢复遵守，禁止倒改规格迁就错误代码 |
| 4. 业务意图变化 | 需求语义本身发生了有意的演进或变更 | 不直接覆盖 specs：有运行时轨迹时运行 `llman-sdd studio drift --trace <jsonl-path> --write-state` 推送 `drift-trace` 建议；已有活跃草稿时用 `llman-sdd studio revise <draft-id> --file <ops.json> --rationale "<修订原因>"`，或在特性分支经人类确认后按 `llman-sdd-specs` 更新 |

## 第三步：核验收尾

处理完毕后，运行 `llman-sdd studio validate --specs` 与 `llman-sdd validate --check --strict` 确认零回归。
