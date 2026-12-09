# `cast` 使用治理

## 目的

`typing.cast(...)` 是**无运行时校验的类型断言**: 它不会验证任何东西, 只让类型检查器闭嘴.
在严格类型策略下, 它是最容易滥用的逃逸口——写一个 `cast` 就能让 `unsound-*` 诊断消失,
但真实契约缺失、`None` 检查遗漏、形状不符等问题会被一并静音.

本仓库对 `cast` 采取**三段式治理**, 目标是让「写 `cast`」不再是阻力最小的路径:

1. **位置白名单** —— `src/scalim` 的 `cast` 只允许出现在显式列出的边界模块.
2. **总量棘轮** —— `src/scalim` 的 `cast` 总数不得超过基线, 只允许下降.
3. **禁 `cast("Any", ...)`** —— 主动致盲类型检查器的写法一律阻断, 不设豁免.

门禁脚本: [`scripts/check-cast-usage.py`](../../../scripts/check-cast-usage.py); 已接入 `just quick-check` / `just qa`.

## 三段式门禁

### 1. 位置白名单

白名单 SSOT: `scripts/cast-usage-boundary-modules.allow.txt`(每行一个相对仓库根的路径, `#` 开头为注释).

- `src/scalim` 内的 `cast` **必须**落在白名单模块里; 其它模块出现即 `block`.
- 白名单模块承担的是**类型系统无法静态表达**的边界职责(动态模块成员、`getattr` 反射、`type(self)` 工厂、JSON/磁盘形状归一化).
- **pragma 不再具备放行效力**: 在非白名单模块写 `# pragma: allow-cast` 仍会被阻断.

### 2. 总量棘轮

基线 SSOT: `scripts/cast-usage-baseline.txt`(形如 `src/scalim=<N>`).

- 当前 `src/scalim` 命中数 > 基线 → `block`(提示「总量必须只降不升」).
- 删除 `cast` 后**必须同步下调基线**, 让棘轮持续收紧.

### 3. 禁 `cast("Any", ...)`

`cast("Any", x)` 把表达式退化为 `Any`, 等于对类型检查器说「这里什么都别管」.
它比普通 `cast` 更危险: 后续所有成员访问/返回值都失去约束.

- 该写法在 `src/scalim` 内**无条件阻断**, 不接受 pragma.
- 正解: 窄化到具体类型(`cast("dict[str, Any]", x)`)、`isinstance` 收窄、`TypeIs` 守卫, 或补 `Protocol`.

## 替代技术选型

按优先级从高到低:

| 场景 | 首选写法 | 说明 |
| --- | --- | --- |
| 字段/属性类型被推断为 `Any` | **收紧声明** | 补注解、`Protocol`、`TypedDict`、`Literal` 判别式 |
| 运行时确实要校验形状 | **`TypeIs` 守卫** | `def is_str_map(v: object) -> TypeIs[dict[str, Any]]` |
| 基类缺方法、子类才有 | **`isinstance` 收窄** | `if isinstance(obj, SubClass): obj.method()` |
| 泛型容器透传 | **泛型 `Protocol` / `TypeVar`** | 例: `ChunkIterableFn` 泛型化后 `list[Any]` 从源头消失 |
| 线程本地存储 | **`threading.local` 子类** | 类体声明属性, 免去 `try/except AttributeError` |
| 可选第三方依赖 | **`Protocol` facade 模块** | 全仓每个依赖只保留一处 `cast`(见 `_internal/utils/*_view.py`) |
| `Enum.value` | **`value: str` + `_value_: str`** | 只写 `value` 不够: `__new__` 赋 `_value_` 会覆盖注解 |

**判断标准**: 如果 `cast` 的目标类型能用 `isinstance`/`TypeIs` 在运行时验证, 就不该用 `cast`——
前者失败即报错, 后者失败即静默.

## 边界模块白名单(维护规则)

新增白名单条目的门槛:

1. 该模块确实承担**动态边界**职责(反射/动态导入/形状归一化), 而非业务逻辑.
2. 模块内的 `cast` 数量应**尽量少**(理想是每个动态依赖一处).
3. 在模块 docstring 里写清「为什么这里必须 `cast`」.
4. 不得把白名单当「免死金牌」: 业务模块不得为了过门禁而搬进白名单.

## 例外 pragma

`tests/**` / `scripts/**` 属动态夹具/工具面, 沿用 pragma:

- 行级: `# pragma: allow-cast <reason>`
- 文件级: `# pragma: allow-cast-file <reason>`

`src/scalim` 内**不使用** pragma 放行(位置白名单替代了它的作用).

## 常用命令

```bash
just report-cast-usage            # 打印报告(非阻断)
just check-cast-usage             # 阻断门禁: 位置白名单 + 棘轮 + 禁 cast("Any")
uv run python scripts/check-cast-usage.py --json
uv run python scripts/check-cast-usage.py --show-allow-details
```

## 维护方向

- 棘轮基线只降不升; 每次消除 `cast` 同步下调.
- 新增边界模块时同步更新白名单与本文档.
- 若 `ty` 后续版本补上了对应能力(如动态模块成员的类型化), 优先移除白名单条目而非新增.
- 分诊口径(A/B/C/D/E)与历史清理记录见 `.tmp/cast-triage/report.md`(不入库).
