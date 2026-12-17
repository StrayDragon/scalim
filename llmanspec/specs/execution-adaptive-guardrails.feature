# language: zh-CN
# purpose: 定义 adaptive execution 的硬护栏：显式 `max_workers` 的 hard cap 与可选的任务等待超时（fail-fast 诊断）；chunk 并行复用本护栏的 W/`task_timeout_s`（见 `execution-refloader-chunk-parallelism`）。 [rev:c25]
功能: execution-adaptive-guardrails

  @req:r32
  规则: explicit max_workers MUST be guarded by a hard cap
    当调用方显式传入 `max_workers > 0` 时，系统 MUST 对其施加 hard cap，避免因外部输入不受控而导致线程池膨胀、CPU/内存资源耗尽。 系统 MUST 同时满足： - cap 策略是稳定且可解释的（例如与 `os.cpu_count()` 相关，并有上限） - 当发生裁剪（`resolved_workers < requested_workers`）时，系统 MUST 发出可诊断的 warning/事件/日志（不得静默）

    场景: 验收示例
      假如 用户/配置传入极端的 `max_workers`（例如 `10000`）
      当 系统解析并创建 adaptive thread pool
      那么 系统 MUST 将其裁剪到 hard cap
  @req:r276
  规则: adaptive execution MUST support an optional task timeout for fail-fast diagnostics
    系统 MUST 支持为 adaptive 任务等待路径配置可选 timeout（默认关闭）。 当 timeout 启用且等待超过阈值时，系统 MUST： - fail-fast（抛出明确异常，而非无限等待） - 提供可定位的诊断信息（至少包含未完成任务 keys/数量，以及建议排查点）

    场景: 验收示例
      假如 启用了 adaptive 任务 timeout
      当 某个 loader/用户任务长时间无返回
      那么 系统 MUST 抛出明确的 timeout 异常

  @req:r1140
  规则: adaptive 护栏决策表
    系统 SHALL 以 0 步 `@decision_table` 表达 max_workers hard cap 与任务等待超时的处置结论。
    决策表 MUST 与显式上限裁剪并告警、默认并发与超时 fail-fast 契约一致。

    @decision_table
    场景大纲: adaptive 护栏处置
      例子:
        | max_workers | 等待超时 | 结论 |
        | 未显式设置 | any | 使用默认并发，不触发 hard cap |
        | 显式设置且不超过上限 | any | 使用显式值 |
        | 显式设置且超过上限 | any | 裁剪到 hard cap 并告警 |
        | 显式设置 | 已配置超时 | 任务等待超时后 fail-fast |
        | 显式设置 | 未配置超时 | 不启用等待超时 |
