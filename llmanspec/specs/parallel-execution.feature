# language: zh-CN
# purpose: 定义执行层对外并发语义 `seq|adaptive`,以及 `adaptive` 下的调度边界、后端选择、结果提交与事件回放契约;并交叉引用同 LoadRef 内 chunk 并行层次（见 `execution-refloader-chunk-parallelism`）。 [rev:c25]
功能: parallel-execution

  @req:r67
  规则: 对外并发模式与参数
    系统 MUST 支持 `parallel_mode=seq|adaptive`;其它值 MUST 失败并提示合法值. 历史 `parallel_mode="thread"|"process"` MUST 视为已移除并给出迁移提示(使用 `adaptive` 或 `seq`). `max_workers` 作为 `adaptive` 并发上限提示,`0=自动`,在 `seq` 下忽略.

    场景: 验收示例
      当 `parallel_mode="invalid"`
      那么 系统 MUST 失败并提示期望值为 `seq|adaptive`
  @req:r311
  规则: adaptive 并发边界仅限批次内 LoadRef(keys)
    系统 MUST 将 `adaptive` 的并发边界限定为:单个批次内、同一依赖层、互不依赖的 `LoadRef(keys)` fan-out/fan-in. 系统 MUST NOT 并行多个批次;`load/compute/write/release` 等非 LoadRef 算子 MUST 仍按计划顺序串行. `bind.mode=rows` MUST 作为层级并行屏障:该层任务串行执行.

    场景: 验收示例
      当 `parallel_mode=adaptive`
      那么 系统 MUST 仅对符合条件的 LoadRef(keys) 启用并发,其它算子仍按计划顺序串行执行
      当 同层存在任一 `bind.mode=rows` 的 LoadRef
      那么 该层 LoadRef MUST 串行执行
  @req:r434
  规则: adaptive runtime shared caches MUST document CPython+GIL-only safety
    系统 MUST 明确声明:`parallel_mode=adaptive` 并发路径中的共享 `dict/set` 缓存与计数器仅在 **GIL-backed CPython** 下承诺正确性(依赖实现细节而非语言语义保证)。 当 `parallel_mode=adaptive` 启用批次内并发时,执行层会在多个 worker 线程间共享部分 `dict/set` 缓存与计数器(例如 key normalize cache 与 load-ref cache)。系统 MUST 明确声明以下契约:
    这些结构当前不提供显式锁保护
    其并发正确性仅在 **GIL-backed CPython** 下成立
    free-threaded/no-GIL Python 不在支持范围内(若要支持,必须引入锁或等价同步策略) 系统 MUST 在对应实现的模块/类级别或关键字段附近以 `NOTE:` / `WARN:` 注释形式写出上述信息,使维护者在阅读热点代码时能直接看到契约边界。

    场景: 验收示例
      当 维护者阅读 `ExecutionRuntime` 及 `LoadRef` key-normalize cache 相关实现
      那么 必须能在关键共享缓存/计数器附近看到 `NOTE:` / `WARN:` 注释
  @req:r527
  规则: 阈值 gate 与并发上限决定退化行为
    系统 MUST 使用阈值策略决定是否启用并发(如同层任务数、keys 规模). 当任务规模不足或 `resolve_adaptive_max_workers(...)<=1` 时 MUST 退化为串行语义. `max_workers=0` 时自动解析并发上限,自动值 MUST >= 1.

    场景: 验收示例
      当 同层仅 1 个可并行任务或阈值判定不满足
      那么 该层 MUST 串行执行
  @req:r601
  规则: tuning/policy 为 adaptive 内部调度扩展点
    系统 MUST 支持 `AdaptiveTuning`(或等价对象)配置 pools、source-pool 映射、阈值与并发上限. 系统 MUST 支持 `AdaptivePolicy`(或等价接口)作为高级扩展;当 policy 与 tuning 同时存在时,以 policy 决策为准.

    场景: 验收示例
      当 tuning 配置 `source_pools={"customers":"db"}` 且 `pools={"db":2}`
      那么 `customers` 相关并发任务同时运行数 MUST 不超过 2
  @req:r655
  规则: backend 选择为高级 opt-in 且同次运行保持一致
    系统 MUST 默认 thread backend. 系统 MUST 保留对 process/async backend 的"选择接口形状"(例如 policy 常量/返回值),但在当前版本中,process/async backend MUST NOT 被实际启用. 系统 MUST 在创建 adaptive pool/executor 时确定 backend,并在同一次运行内复用该 backend(例如缓存于 runtime),调度器不得按层反复改选 backend.

    场景: 验收示例
      假如 policy 的 `choose_backend` 多次调用可能返回不同值
      当 一次运行创建并执行 adaptive pool
      那么 实际执行 backend MUST 在本次运行内保持一致
      当 policy 选择 process 或 async backend
      那么 系统 MUST 立即失败并明确指出"该 backend 暂不支持,当前仅支持 thread"
  @req:r698
  规则: 并发结果采用完成优先回收与计划顺序提交
    系统 MUST 对并发任务采用完成优先回收(避免慢队头阻塞回收),并按计划顺序提交结果到上下文. 系统 MUST 采用首错优先异常传播,并对未完成任务执行 best-effort 取消.

    场景: 验收示例
      当 task#2 先完成、task#1 后完成
      那么 系统可先回收 task#2 结果,但最终提交顺序 MUST 为 task#1 再 task#2
  @req:r735
  规则: hooks/observers 采用 capture + commit-time replay
    在 `adaptive` 下,LoadRef fan-out worker 线程 MUST 仅记录事件,不直接执行用户 hook/observer 回调. 系统 MUST 在提交点按确定性顺序回放事件,且回放顺序与结果提交顺序一致. capture 记录 MUST 有界并具备明确超限策略(raise 或确定性丢弃). 系统 MUST 保持 wants-gated:未订阅事件不得构建 payload 或记录事件. 例外: `execution-refloader-chunk-parallelism` 的 opt-in 分片工作线程不在本条 capture/replay 契约内——当分片 LoadRef 未运行于 adaptive capture 任务中(例如该层按阈值退化为串行)时,`loader_call` 回调 MAY 直接在分片工作线程上执行;该例外 MUST 由 `execution-refloader-chunk-parallelism` r975 的线程安全契约与用户文档显式声明,MUST NOT 静默扩散到其它事件类型.

    场景: 验收示例
      当 同层任务完成顺序与计划顺序不一致
      那么 hook/observer 感知到的回放顺序 MUST 与计划提交顺序一致
  @req:r767
  规则: 与流式 sink 兼容
    系统 MUST 允许 `parallel_mode=seq|adaptive` 下使用 `IRowSink`/`IColumnSink`,不得因并发模式拒绝流式 sink.

    场景: 验收示例
      当 `parallel_mode=adaptive` 且传入 IRowSink 或 IColumnSink
      那么 pipeline MUST 正常执行且不抛出"并行模式禁用流式"错误
  @req:r148
  规则: adaptive worker runtimes MUST inherit run-level key_normalization
    当 `parallel_mode=adaptive` 创建 worker 子运行时(用于在提交点前执行 `LoadRef(keys)` 的 fan-out/fan-in)时,系统 MUST 继承本次 run-level 的 `key_normalization` 配置到该子运行时,以避免并发路径与串行路径语义漂移. 说明: - 子运行时内部可以使用 `parallel_mode="seq"` 执行单个任务以保持确定性,但其 key space 语义 MUST 与父运行时一致。 - 该要求不改变 `key_normalization` 的算法,仅要求"配置传播"一致。

    场景: 验收示例
      假如 run-level `key_normalization="canonical"`
      当 `parallel_mode=adaptive` 创建 worker 子运行时执行 LoadRef(keys)
      那么 worker 子运行时的 `key_normalization` MUST 为 `"canonical"`
  @req:r978
  规则: Chunk parallelism is a second dimension under adaptive
    同一 `LoadRef(keys)` 步骤内由 `LookupChunking.sized(..., parallel=True)` 产生的多片并行 MUST 由 `execution-refloader-chunk-parallelism` 合约约束，且 MUST NOT 被建模为第三种 `parallel_mode` 枚举值。`parallel_mode=seq` MUST 永不启用 chunk 并行；chunk 并行 MUST 另需 sized nested parallel（见 `yaml-dsl-runtime-policy-boundary` r1003）。本 spec 的 r311 边界（跨独立 LoadRef fan-out）与同 ref 分片并行是正交两层。

    场景: 验收示例
      当 作者/维护者查阅并发模式文档
      那么 系统 MUST 将同 ref chunk 并行描述为 adaptive 下的 runtime opt-in 第二维而非新的 `parallel_mode` 值

  @req:r1151
  规则: adaptive 调度状态机
    系统 SHALL 以 0 步 `@state` 表达并发模式选择、adaptive 边界、阈值 gate、调度、提交与回放的生命周期。
    每条迁移边 MUST 在 `条件` 列挂载可解析的 `@req` 锚点；该图只表达调度主干，不重复 worker 实现细节。

    @state
    场景大纲: adaptive 调度生命周期
      例子:
        | 当前 | 触发 | 目标 | 条件 |
        | [开始] | 并发模式选择 | 模式判定 | @req:r67 |
        | 模式判定 | seq | [结束:串行执行] | @req:r67 |
        | 模式判定 | adaptive | 边界校验 | @req:r311 |
        | 边界校验 | 批次内 LoadRef(keys) | 阈值 gate | @req:r311 |
        | 边界校验 | 越界操作 | [终止:边界拒绝] | @req:r311 |
        | 阈值 gate | 低于阈值 | [结束:退化串行] | @req:r527 |
        | 阈值 gate | 达到阈值 | 调度 | @req:r527 |
        | 调度 | tuning/policy 解析 | 执行 | @req:r601 |
        | 执行 | backend 选择 | 完成优先回收 | @req:r655 |
        | 完成优先回收 | 回收完成 | 计划顺序提交 | @req:r698 |
        | 计划顺序提交 | capture+commit replay | [结束:adaptive 完成] | @req:r735 |
        | 调度 | chunk 并行第二维 | [结束:分片并行] | @req:r978 |

