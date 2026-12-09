# 类型检查(ty)

## 目的

本仓库的类型检查**单轨**收敛到 [`ty`](https://github.com/astral-sh/ty)(Astral 出品, Rust 实现).

历史上曾为双轨: `ty` 做快速门禁 + `basedpyright` 做 `strict` 边界深检. 现已**彻底移除** `basedpyright` 的 dev 依赖、配置块、`just` 门禁与全部 `# pyright:` 抑制注释; 编辑器 LSP 也已切到 `ty server`.

本文档是该决策的**唯一说明面**: 门禁语义、严格近似规则集、补位项、残留信号缺口与抑制写法. 改规则前请先读本文档.

## 门禁入口

| 命令 | 范围 | 语义 |
| --- | --- | --- |
| `just type-check` | `src/scalim` | 秒级全量, 仅 error 级阻断(`--exit-zero-on-warning`) |
| `just type-check-packages` | `packages/`(全部 workspace 子包) | 同上 |
| `just lint` | 上述两者 + `ruff format --check` + `ruff check` | 日常质量门禁 |
| `just quick-check` / `just qa` | 全部轻量/完整门禁 | 已包含上述类型检查 |

`ty` 的默认退出码对 warning 也会失败, 因此门禁显式加 `--exit-zero-on-warning`: **只有 error 级阻断**, warning 仅提示.

## 配置结构

配置集中在 `pyproject.toml` 的 `[tool.ty]`:

- `[tool.ty.environment]`: 目标 Python 版本/平台(与 `ROADMAP.md` 支持窗口下界一致; CI 为 Linux).
- `[tool.ty.src].exclude`: 全仓扫描与编辑器 LSP 的降噪边界(脚本/生成物/第三方桩).
- `[tool.ty.rules]`: 全局规则(见下).
- `[[tool.ty.overrides]]`: 按路径覆盖 —— 严格边界 / `tests` / `notebooks` / `docs` / `.agents` / `agentdev`.

## 全局规则

| 规则 | 级别 | 作用 |
| --- | --- | --- |
| `missing-type-argument` | error | 泛型缺省参数(等价 `reportMissingTypeArgument`) |
| `unused-ignore-comment` | error | 未使用的 `# ty: ignore`(防抑制腐化) |
| `unused-type-ignore-comment` | error | 未使用的 `# type: ignore` |
| `blanket-ignore-comment` | error | 禁止无规则名的 blanket 抑制 |
| `unsound-return` | error | 返回值 `Any`/`Unknown` 外溢到具体类型 |
| `unsound-assignment` | error | 赋值 `Any`/`Unknown` 外溢到具体类型 |
| `unsound-yield` | error | 产出 `Any`/`Unknown` 外溢到具体类型 |

## 严格边界(strict 近似)

`ty` 没有 `strict` 模式. 我们对核心路径(原 `strict` 名单, 18 条 `include`)启用官方推荐的近似组合:

| 规则 | 级别 | 含义 |
| --- | --- | --- |
| `dynamic-function-decorator-return` | error | 装饰器返回值含 `Unknown` |
| `missing-type-argument` | error | 泛型缺省参数 |
| `possibly-unresolved-reference` | warn | 可能未解析引用 |

`unsound-return` / `unsound-assignment` / `unsound-yield` 已提升为**全局 error**, 不再需要在严格名单里按路径重复声明.

**新增严格路径**: 在对应 `[[tool.ty.overrides]].include` 追加路径, 本地 `ty check` 验证 0 诊断后再提交. 严格名单应"按风险分配"——优先核心 IR、解析、LoadRef 执行链路.

## 补位规则(替代已移除的检查)

| 原 `basedpyright` 检查 | 现补位 |
| --- | --- |
| `reportMissingParameterType` | ruff `ANN`(`select = ["ALL"]`, 仅 `ANN401` 放宽) |
| `reportPrivateUsage` | ruff `SLF001` |
| `reportUnnecessaryTypeIgnoreComment` | ty `unused-ignore-comment` / `unused-type-ignore-comment` |
| blanket 抑制纪律 | ty `blanket-ignore-comment` |
| `reportUnknown*` / `reportAny` 部分 | ty `unsound-assignment` / `unsound-yield` / `call-to-function-with-unknown-signature` |
| `reportTypedDictNotRequiredAccess` 部分 | ty `missing-typed-dict-key` / `non-literal-typed-dict-key` |

## 残留信号缺口(已知)

以下 `basedpyright` 能力在 `ty` 1.2.0 中**无等价规则**, 属已知缺口; 需要时用 ruff 规则或人工评审补位:

- `reportUnknownMemberType` / `reportUnknownVariableType` / `reportUnknownArgumentType` / `reportUnknownParameterType` 的完整四件套 —— `ty` 只覆盖 unsound 外溢的可执行子集, 不能完整恢复 `Unknown` 收紧.
- `reportUnusedCallResult`(忽略返回值未使用).
- `reportMatchNotExhaustive`(`match` 非穷尽).
- `reportTypedDictNotRequiredAccess`(完整语义).

若未来 `ty` 增加对应规则, 优先在 `[tool.ty.rules]` 启用并同步本文档与门禁注释.

## 存量与非门禁面

`just type-check` 门禁 `src/scalim`; `just type-check-packages` 门禁 `packages/`(已清零, 全仓 `ty check .` 亦为 0).

`src/scalim` 的 **46 条** `unsound-*` 存量与 `packages/` 的 **15 条**已按"注解/`Protocol` → 边界 `cast` → 容器类型化"三批全部清零, 三类规则已在 `[tool.ty.rules]` 提升为全局 **error**.

非门禁动态范围(`tests/**` / `notebooks/**` / `docs/**` / `.agents/**` / `agentdev/**`)按既有 override 放宽 `unsound-*` 为 `ignore`: 这些是夹具、动态脚本与复现实验代码, 不属于运行时契约.

新增代码若触发 `unsound-*`, 应优先用注解 / `Protocol` / `TypedDict` / `RuntimeValue` 收窄; 运行时可验证的窄化用 `typing_extensions.TypeIs` 守卫或 `isinstance` 收窄.

`cast` 的使用受独立门禁约束(位置白名单 + 总量棘轮 + 禁 `cast("Any")`), 见 [`cast-governance.md`](cast-governance.md).

## 抑制写法

- 行级: `# ty: ignore[rule-name]`
- `# type: ignore[ty:rule-name]` 亦被 `ty` 识别.
- **禁止** blanket `# ty: ignore`(无规则名) —— `blanket-ignore-comment` 阻断.
- 未使用的抑制会被 `unused-ignore-comment` / `unused-type-ignore-comment` 阻断.
- 抑制必须写明**原因**(中文), 与 `# pragma: allow-*` 的"豁免即债务"纪律一致.

## 约束与回归防护

当前**不设**独立脚本门禁来扫描 `basedpyright` 字样, 避免为"历史工具名"长期维护扫描器. 依赖面由 `uv.lock` + `uv-lock-check` 保证, 门禁面由 `justfile` 评审保证, 源码侧由 ty 的抑制卫生规则兜底(`unknown-rule-in-ignore-comment` 会提示写错规则名的 `# ty: ignore[...]`). 编辑器配置保留 `unwantedRecommendations` 劝退提示.

## 迁移历史

- 2026-12: 从 `basedpyright` 双轨切到 `ty` 单轨; 删除 dev 依赖、`[tool.basedpyright]` 配置、`just type-check-core-tight` 门禁, 以及 `src/` `packages/` `tests/` 内全部 `# pyright:` 抑制注释.
- 2026-12: `src/scalim` 46 条与 `packages/` 15 条 `unsound-*` 存量清零; `unsound-return` / `unsound-assignment` / `unsound-yield` 提升为全局 `error`, 严格路径 override 仅保留装饰器返回值与未解析引用信号.
- 编辑器: `extras/vscode-scalim/scalim-dev.code-workspace` 已切 `ty` LSP(`python.languageServer: "None"`, `ty.importStrategy: "fromEnvironment"`), 并把 `detachhead.basedpyright` 列入 `unwantedRecommendations`.

## 常用命令

```bash
just type-check
uv run ty check src/scalim --output-format concise --no-progress
uv run ty check . --output-format concise --no-progress   # 全仓(含 packages/tests/notebooks)
uv run ty explain rule <rule-name>                        # 查看规则说明与默认级别
```
