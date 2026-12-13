# language: zh-CN
# purpose: 定义 workflow 生命周期显式阶段管线（phase pipeline）：structural preload 保持 parser-only、overrides 合并、effective outputs/resources 驱动的 preflight diagnostics、确定性的 fail-fast 顺序。 [rev:c25]
功能: yaml-dsl-workflow-lifecycle-pipeline

  @req:r131
  规则: workflow runtime MUST implement a lifecycle pipeline with explicit phase
    系统 MUST 将 workflow 的生命周期实现为一组显式阶段（phase pipeline），并为每个阶段提供可被测试消费的阶段结果对象（phase result），以便： - 将阶段顺序变成 SSOT（避免多入口各自拼装导致 drift） - 使边界约束“靠数据结构表达”（早期阶段结果不暴露后期阶段所需信息） - 让单测可以在不启动 engine 的情况下覆盖 boundary 行为

    场景: 验收示例
      假如 一份合法的 workflow YAML
      当 测试仅执行 pipeline 到 preflight 阶段
      那么 系统 MUST 能得到包含 per-run effective options 的阶段结果
  @req:r373
  规则: structural preload MUST remain parser-only and MUST NOT consume runtime-only diagnostics。
    workflow 对 runs 的结构预加载（preload/compile）MUST 只消费结构信息（outputs/resources/dependency wiring），并且 MUST NOT 运行任何依赖 effective runtime policy 的 diagnostics。

    场景: 验收示例
      假如 某个 run 引用的 demand fields 存在 duplicate effective field display names
      当 系统执行 structural preload（workflow compile/preload 阶段）
      那么 preload MUST 成功返回结构信息
  @req:r492
  规则: structural preload MUST reuse the same demand-YAML parse settings as runtime entrypoints
    workflow structural preload 会解析 demand YAML，因此系统 MUST 复用与 runtime entrypoints 一致的解析设置（至少包含 template 预编译的 `rendered_yaml_max_len` 与 `allowed_yaml_roots`），避免“preload 与 runtime compile 对同一 demand YAML 得出不同结论”的漂移。

    场景: 验收示例
      假如 用户调用 workflow 入口并提供 `template_vars`
      当 structural preload 解析某个包含模板渲染的 demand YAML
      那么 若渲染后 YAML 文本超过该上限，系统 MUST 在 structural preload 阶段 fail-fast
  @req:r571
  规则: effective options/resources merge MUST be the earliest policy-aware boundary inference
    系统 MUST 将 overrides、workflow resources overlay 与 per-run patch 合并为 per-run effective options/resources，并将该合并结果作为 inferable runtime-only diagnostics 的最早输入边界： - pipeline MUST 在 preflight 前完成 effective merge - preflight MUST 仅基于 effective merge 口径决定是否触发某个 inferable check

    场景: 验收示例
      假如 workflow run A 的 demand fields 存在 duplicate effective field display names
      当 系统执行到 preflight 阶段
      那么 系统 MUST 将该 run 的 effective policy 视为关闭
  @req:r633
  规则: inferable diagnostics trigger conditions MUST be evaluated using effective outputs/resources
    系统 MUST 以 effective outputs/resources 的口径来判断 inferable runtime-only diagnostics 是否触发（不得按原始 YAML 口径抢跑），否则会出现 override 后不再冲突/反之的误报或漏报。

    场景: 验收示例
      假如 某个 demand fields 存在 duplicate effective field display names
      当 用户通过 runtime overrides 将 effective outputs 调整为“不写 `header_fields_output_by=name` 的 header”
      那么 preflight MUST 认为该检查不触发
      假如 某个 demand fields 存在 duplicate effective field display names
      当 用户通过 runtime overrides 将 effective outputs 调整为“会写 `header_fields_output_by=name` 的 header”
      那么 preflight MUST 认为该检查触发
  @req:r679
  规则: preflight MUST be deterministic and fail-fast on the first error
    为保证可维护与可调试，系统 MUST 以确定性顺序执行 preflight，并在发现第一个错误时立即中止： - runs MUST 按 workflow 声明顺序（decl_order）执行 - 每个 run 的 checks MUST 按 registry 顺序执行 - 遇到第一个错误 MUST 立即 raise（不得聚合多个 run 的错误）

    场景: 验收示例
      假如 workflow 存在两个 runs，且按 decl_order 都会触发同一个 preflight 错误
      当 系统执行 preflight
      那么 系统 MUST 抛出与第一个 run 对应的错误
  @req:r719
  规则: preflight and runtime compile MUST share a SSOT helper for effective outputs/resources
    为避免 drift，系统 MUST 将 effective outputs/resources 的关键触发判定（例如是否会写 `header_fields_output_by=name` 的 header）收敛为单一 SSOT helper，并由： - workflow preflight 使用 - demand runtime compile（或其 diagnostics runner）使用

    场景: 验收示例
      假如 同一份 demand 结构与同一份 effective outputs/resources
      当 系统在 preflight 与 runtime compile 两个边界分别判断是否触发某个 inferable check
      那么 两处的触发判定 MUST 一致（不得出现一处触发而另一处不触发的 drift）

  @req:r1124
  规则: workflow 生命周期阶段管线状态机
    系统 SHALL 以 0 步 `@state` 图谱表达 workflow 生命周期阶段管线：parse、structural preload、effective merge、preflight 与首个错误出口。
    每条迁移边 MUST 在 `条件` 列挂载可解析的 `@req` 锚点；状态机只表达阶段顺序，不重复 r131/r373/r571/r679/r719 的细节。

    @state
    场景大纲: workflow 生命周期阶段管线
      例子:
        | 当前 | 触发 | 目标 | 条件 |
        | [开始] | 开始 workflow 生命周期 | parse | @req:r131 |
        | [开始] | 非法 workflow 输入 | [终止:输入错误] | @req:r131 |
        | parse | 解析成功 | structural preload | @req:r131 |
        | parse | 解析失败 | [终止:首个错误] | @req:r131 |
        | structural preload | 结构预加载成功 | effective merge | @req:r373 |
        | structural preload | 结构预加载失败 | [终止:首个错误] | @req:r373 |
        | effective merge | 合并成功 | preflight | @req:r571 |
        | effective merge | 合并失败 | [终止:首个错误] | @req:r571 |
        | preflight | 所有 run 通过 | [结束:通过] | @req:r679 |
        | preflight | 首个 run 失败 | [终止:首个错误] | @req:r679 |
