<!-- LLMANSPEC:START -->

<!-- 由 `llman-sdd init [--update]` 自动维护 -->

# 高层行为规格（`llmanspec/specs/`）

本目录存放项目活行为合约与图谱锚点（`*.feature`），聚焦核心状态机、业务主流程与系统边界；实现细节留给源码与常规测试。

## 编写纪律

1. **特性分支编辑**：仅在非默认特性分支新增或修订 `.feature` 并提交。
2. **受控规格标签**：每条 `规则:` 挂唯一 `@req:rN`（`llman-sdd spec next-req-id` 分配）；状态机、主流程与多条件决策矩阵用 0 步 `[[图谱标签]]` 表达，经人类在 Studio 确认主干与下钻粒度后再编码。
   仅 `@state`/`@flow`/`@decision_table`/`@nodes` 为受控图谱标签；[[图谱标签]] 与 [[锚点标签]] 同属 [[规格标签]]，细则见 `llman-sdd-specs` 技能的图方言参考。
3. **稳定锚点引用**：正文与 `@nodes` 人类说明指向包/目录边界、`@req` 或稳定 CLI 入口，不绑易碎内部源码文件名。
4. **可执行场景与就地改绑定**：可自动化判定的行为优先写嵌套 `场景:`（GWT），改标题或步骤时就地更新测试绑定，禁止倒改规格迁就测试。
5. **图谱变更可观测**：新增或修改图谱后，结束语前附变动 `.feature` 链接；人类已运行 `llman-sdd studio serve --open` 并给出 `<base>` 时，再附目标图 Studio 直达链接。Agent MUST NOT 自行启动 Hub。

## 常用命令

- 定位与结构化编写：`llman-sdd list --specs`、`llman-sdd spec next-req-id`、`llman-sdd spec new <capability>`、`llman-sdd spec add-req`、`llman-sdd spec resolve-req <rN>`
- 校验与验收：`llman-sdd validate --specs --strict`、`llman-sdd studio validate --specs`、`llman-sdd validate --specs --check --strict`
<!-- LLMANSPEC:END -->
