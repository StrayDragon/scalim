---
name: llman-sdd-specs
description: 编写、修改、校验或维护 llmanspec/specs/*.feature 行为规格时使用，涵盖五类建模选型、Studio 图方言与规格体检。
metadata:
  version: "0.12.2"
  ethics.risk_level: medium
  ethics.prohibited_actions: 禁止在默认分支静默改写 llmanspec/specs/；禁止为过测试倒改规格；禁止伪造可执行场景或平行注册重复绑定。
  ethics.required_evidence: 结构变更需通过 `llman-sdd validate --specs --strict`；含图大纲时需通过 `llman-sdd studio validate --specs`。
  ethics.refusal_contract: 需求与人类定理冲突或意图不明时暂停改写 specs，列出冲突点并等待人类裁决。
  ethics.escalation_policy: 涉及高风险行为合约变更、裸规则退役或反向胶水处置时升级由人类确认。
---

# llman-sdd-specs：规格编写与维护

用于编写、演进和维护 `llmanspec/specs/*.feature`（原生 zh-CN Gherkin）。

## 定位与编辑原则

1. **先定位再修改**：使用 `llman-sdd list --specs` 列出能力规格，再直接读取对应 `.feature` 文件（不要依赖已移除的索引命令）。
2. **结构化助手优先，手改保留为逃生门**：
   - 分配全局唯一需求编号：`llman-sdd spec next-req-id`
   - 新建能力骨架：`llman-sdd spec new <capability>`（capability 即 `功能:` 标题与 spec id，不写 `# capability:` 头）
   - 追加需求规则：`llman-sdd spec add-req <capability> --id <rN> --title "<标题>"`
   - 追加验收场景：`llman-sdd spec add-scenario <capability> --req <rN> --title "<场景>"`
   - 按编号反查定位：`llman-sdd spec resolve-req <rN>`
3. **写保护**：不得在默认分支直接改写 `llmanspec/specs/`；须先在绑定特性分支上编辑并提交。

## 可执行场景优先判据

凡能用 GWT（假如/当/那么）表达并绑定自动化测试的行为，优先写成嵌套 `场景:`；仅当需求属于抽象约束、架构边界或人工治理规则时，才保留为无嵌套场景的裸 `规则:` 并在变更说明中注明理由。历史标签（如 `@executable`/`@rule`/`@human`/`@manual`）不再使用。

示例（合法 zh-CN Gherkin）：

```gherkin
# language: zh-CN
# purpose: 演示可执行场景优先的标准规则与嵌套场景写法。

功能: demo-capability

  @req:r1
  规则: 订单取消幂等性
    重复取消同一已取消订单时返回幂等成功结果，不重复触发退款。

    场景: 重复取消已取消订单
      假如 一个状态为已取消的订单
      当 再次请求取消该订单
      那么 返回幂等成功且退款次数仍为 1
```

## 就地改绑定与反向胶水保护

- 修改已有 `场景:` 标题或 GWT 步骤文案时，必须**就地改绑定**（同步更新测试步骤注册字面量），禁止平行注册新步骤留下孤立旧步骤，禁止为了跑过旧测试而倒改规格意图。
- 若项目在 `llmanspec/config.yaml` 中配置了 `specs.check_dangling_bdd_command`，改完规格与测试后运行 `llman-sdd validate --check` 核验无反向胶水残留。

## 五类建模快速选型与按需子手册

| 需求形态 | 选用形态 | 按需查阅 |
| --- | --- | --- |
| 可自动化验证的输入/输出与行为 | `规则:` + 嵌套 `场景:`（GWT） | 本文即可 |
| 离散状态与事件迁移 / 业务主流程 / 条件决策矩阵 / 节点说明 | 0 步图大纲（`@state` / `@flow` / `@decision_table` / `@nodes` + `引用`） | 读取同目录 `references/graph-dsl.md` |
| 排查规格健康度、未绑定规则或反向 BDD 胶水 | 规格体检流程 | 读取同目录 `playbooks/doctor.md` |
| 压降大量裸 `规则:`、合并冗余条目 | 规格压缩流程 | 读取同目录 `playbooks/compact.md` |

## 校验命令

- 结构与规则校验：`llman-sdd validate --specs --strict`
- 图方言与拓扑校验：`llman-sdd studio validate --specs`
- 完整验收（含已配置 `specs.check_command` 与 `check_dangling_bdd_command`）：`llman-sdd validate --specs --check --strict`

---
> 版本与输出提示：本技能随 `llman-sdd 0.12.2` 生成。若 CLI 报版本漂移，请运行 `llman-sdd init --update` 同步最新技能与托管块；执行任何 `llman-sdd` 子命令后请完整阅读输出中的 `next:` / `hint` / stderr `[NOTE]`。
