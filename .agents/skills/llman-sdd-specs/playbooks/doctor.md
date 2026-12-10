# Playbook：规格健康体检（Specs Doctor）

在用户项目中诊断规格覆盖、未绑定规则与反向测试胶水时按本手册执行。

## 第一步：先观察，再下诊断

只读核对三处事实来源：
1. 读取 `llmanspec/config.yaml`：确认 `specs.check_command` 与 `specs.check_dangling_bdd_command` 是否配置。
2. 观察仓库的测试入口目录与运行命令（不预设封闭测试框架）。
3. 运行 `llman-sdd spec unbound` 获取当前未绑定规则清单（SDD 绑定真相仅来自此命令）。

## 第二步：正向验证健康度

- 运行 `llman-sdd validate --specs --check --strict` 取得 `specs.check_command` 真实 harness 结果。
- 若未配置 `specs.check_command`，如实提示用户配置，不得臆造通过结论。

## 第三步：Features/Gherkin 反向胶水排查

反向胶水指测试代码中残留了已删除或已改名规格对应的步骤/场景绑定：

1. **已配置 `specs.check_dangling_bdd_command`**：直接以 `llman-sdd validate --specs --check --strict` 的真实输出作为反向证据。
2. **未配置 `specs.check_dangling_bdd_command`**：只做静态观察，列出疑似孤立的步骤绑定候选清单（含文件路径与行号），**停下交由人类裁决**——由人类决定补回规格、删除无用胶水，还是追改实现，不得擅自删测试。

## 输出格式

输出简明体检清单：未绑定规则数、正向 harness 状态、反向胶水候选（含路径与行号）及待人类裁决选项。
