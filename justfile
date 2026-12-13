set dotenv-load

# QA 输出详细程度(三档, SSOT 语义见 scripts/qa-step.sh 头部注释):
#   L0 静默(默认, 空/"0"/"off"/"false"/"no"): 每步捕获输出, 通过仅一行 [pass] 摘要; 任一步失败 → 全量输出 + 原退出码
#   L1 摘要(QA_VERBOSE=1): 各工具 --quiet 一行摘要, 实时流式输出(不捕获)
#   L2 全量(QA_VERBOSE=2 或其他真值): 实时流式输出全量, 无 quiet 旗标
# 用法: just qa                            # L0 静默(默认, 适合 agent)
#       just QA_VERBOSE=1 qa               # L1 摘要(适合人类日常)
#       just QA_VERBOSE=2 qa               # L2 全量(排障)
QA_VERBOSE := ""

# pytest 摘要档(L1)共用参数。三个 test 配方共享,改一处即生效。
# 注: L0 由 qa_step 捕获(通过时不外显), 失败时全量 dump。
_qa_pytest_quiet := "--no-header -W once::DeprecationWarning -rN --tb=short -o console_output_style=classic"

UV_OPTIONS := ""

# 统一在 just 子进程里固定到默认 PyPI,避免继承本地镜像环境后把 `uv.lock` 再次写脏。
export UV_DEFAULT_INDEX := "https://pypi.org/simple"
export UV_INDEX_URL := ""
export UV_EXTRA_INDEX_URL := ""
export PIP_INDEX_URL := ""
export PIP_EXTRA_INDEX_URL := ""

_default:
    just --list

# 构建文档站点: 预览
docs-serve *ARGS:
    just gen-docs
    uv {{ UV_OPTIONS }} run zensical serve -f docs/zensical.toml -a 0.0.0.0:8000 {{ ARGS }}

# 构建文档站点
docs-build: gen-docs
    uv {{ UV_OPTIONS }} run zensical build -f docs/zensical.toml

# 检查: frontend 公共流程 (install + lint + build)
_frontend-check DIR LABEL:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    dir="{{ DIR }}"
    label="{{ LABEL }}"
    if ! command -v pnpm >/dev/null 2>&1; then
        if [ -n "${CI:-}" ]; then
            echo "pnpm not found (required in CI for ${label})" >&2
            exit 1
        fi
        echo "pnpm not found; skipping ${label}" >&2
        exit 0
    fi
    # 安装输出: L0/L1 静默(--silent), L2 实时流式全量输出(与旧 QA_VERBOSE 真值行为一致)
    if [ "$(qa_level)" -eq 2 ]; then
        pnpm -C "$dir" install --frozen-lockfile
    else
        pnpm -C "$dir" install --frozen-lockfile --silent
    fi
    # audit: --audit-level high 使 exit code 仅对 HIGH/CRITICAL 敏感;
    # --ignore-registry-errors 避免 registry 网络抖动导致假阳性。
    qa_step "frontend-audit:${label}" pnpm -C "$dir" audit --audit-level high --ignore-registry-errors
    qa_step "frontend-lint:${label}" pnpm -C "$dir" lint
    qa_step "frontend-build:${label}" pnpm -C "$dir" build

# 检查: Scalim Viz 前端 (install + lint + build)
frontend-scalim-viz-check:
    #!/usr/bin/env bash
    set -euo pipefail
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    just QA_VERBOSE="{{ QA_VERBOSE }}" _frontend-check frontend/scalim-viz frontend-scalim-viz-check

# 检查: 所有 frontend (install + lint + build)
frontend-check:
    #!/usr/bin/env bash
    set -euo pipefail
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    just QA_VERBOSE="{{ QA_VERBOSE }}" frontend-scalim-viz-check

# 生成: YAML DSL 校验 schema
gen-yaml-dsl-schema:
    uv {{ UV_OPTIONS }} run python scripts/gen-yaml-dsl-schema.py

# 生成: 项目常量(从 `pyproject.toml` 派生;供 Python/前端统一引用)
gen-project-constants:
    uv {{ UV_OPTIONS }} run python scripts/gen-project-constants.py

# 检查: 项目常量生成物是否有 drift
project-constants-drift-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "project-constants-drift-check" uv {{ UV_OPTIONS }} run python scripts/gen-project-constants.py --check

# 检查: YAML DSL schema 生成物是否有 drift (含 canonical 文本形式)
schema-drift-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "schema-drift-check" uv {{ UV_OPTIONS }} run python scripts/gen-yaml-dsl-schema.py --check

# 检查: 受控生成物漂移 (约定: `*.gen.*` + injected blocks)
generated-artifacts-drift-check: project-constants-drift-check schema-drift-check validate-agent-skill validate-public-api-skill docs-drift-check

# 检查: 文档治理一致性(SSOT 入口/漂移源头)
doc-governance-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "doc-governance-check" uv {{ UV_OPTIONS }} run python scripts/check-doc-governance.py

# 检查: Markdown SSOT (legacy authoring surface)
md-ssot-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "md-ssot-check" uv {{ UV_OPTIONS }} run python scripts/check-md-ssot.py

# 检查: stdlib 同名模块冲突
stdlib-collisions-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "stdlib-collisions-check" uv {{ UV_OPTIONS }} run python scripts/check-stdlib-module-collisions.py

# 依赖: 同步开发依赖
uv-sync-dev:
    #!/usr/bin/env bash
    set -euo pipefail
    env \
        -u UV_INDEX \
        -u UV_INDEX_URL \
        -u UV_EXTRA_INDEX_URL \
        -u PIP_INDEX_URL \
        -u PIP_EXTRA_INDEX_URL \
        UV_DEFAULT_INDEX="https://pypi.org/simple" \
        uv {{ UV_OPTIONS }} sync --locked

# 检查: `uv.lock` 是否与当前项目元数据一致(强制按默认 PyPI 校验,避免本地镜像环境掩盖 CI 漂移)
uv-lock-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "uv-lock-check" env \
        -u UV_INDEX \
        -u UV_INDEX_URL \
        -u UV_EXTRA_INDEX_URL \
        -u PIP_INDEX_URL \
        -u PIP_EXTRA_INDEX_URL \
        UV_DEFAULT_INDEX="https://pypi.org/simple" \
        uv {{ UV_OPTIONS }} lock --check

# 构建: wheel/sdist (发行物)
build-dist:
    uv {{ UV_OPTIONS }} build --wheel --sdist --no-create-gitignore --no-sources

# 检查: wheel/sdist 内容边界 (不应包含 tests/docs/notebooks/frontend/agentdev/artifacts)
dist-check: build-dist
    uv {{ UV_OPTIONS }} run python scripts/check-build-artifacts.py

# 生成: Viz 数据 (默认使用 demo_big_data_report 的 canonical YAML fixtures)
gen-viz-data PARAM="":
    uv {{ UV_OPTIONS }} run python scripts/gen-viz-data.py --mode events-only {{ PARAM }}
    # uv {{ UV_OPTIONS }} run python scripts/gen-viz-data.py --mode events+trace {{ PARAM }}

# 生成: workflow replay bundle (scalim-viz/workflow + child runs)
gen-viz-workflow-bundle PARAM="":
    uv {{ UV_OPTIONS }} run python scripts/gen-viz-workflow-bundle.py {{ PARAM }}

# 生成: demo_big_data_report 的 workflow demo baseline(含 bundle_manifest.json + report.xlsx/detail.csv/metrics.csv)
gen-viz-workflow-demo-big-data-report PARAM="":
    uv {{ UV_OPTIONS }} run python scripts/gen-viz-workflow-demo-big-data-report.py {{ PARAM }}

# 生成: Viz schedule plan (基于已生成的 viz_events.jsonl; 用于补齐/修复缺失的 viz_schedule_plan.json)
gen-viz-schedule-plan RUN_DIR="":
    #!/usr/bin/env bash
    set -euo pipefail

    if [ -n "{{ RUN_DIR }}" ]; then
        run_dirs=( "{{ RUN_DIR }}" )
    else
        run_dirs=()
        while IFS= read -r line; do
            run_dirs+=( "$line" )
        done < <(
            find .tmp/artifacts/scalim-viz/examples/demo_big_data_report -type f -name "viz_events.jsonl" -print \
                | sed 's#/viz_events.jsonl$##' \
                | sort -u
        )
    fi

    for dir in "${run_dirs[@]}"; do
        events_jsonl="${dir}/viz_events.jsonl"
        output_json="${dir}/viz_schedule_plan.json"

        if [ ! -f "$events_jsonl" ]; then
            echo "[warn] missing viz_events.jsonl:" "$events_jsonl" >&2
            continue
        fi
        if [ -f "$output_json" ]; then
            continue
        fi

        uv {{ UV_OPTIONS }} run python scripts/gen-viz-schedule-plan.py \
            --events-jsonl "$events_jsonl" \
            --output-json "$output_json"
    done

# 检查 Agent Skill 数据是否合法
validate-agent-skill:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "validate-agent-skill" uv {{ UV_OPTIONS }} run python scripts/gen-agent-skill.py --validate

# 检查: scalim-public-api skill 受控产物漂移
validate-public-api-skill:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "validate-public-api-skill" uv {{ UV_OPTIONS }} run python scripts/gen-public-api-skill.py --validate

# 工具: 生成公共接口跳转辅助导入文件(用于编辑器/LSP 快速跳转; 生成物在 `.tmp/`)
gen-public-api-jump-imports:
    uv {{ UV_OPTIONS }} run python scripts/gen-public-api-jump-imports.py

# 工具: 生成 public API exports 审计视图(用于 review/对齐; 生成物在 `.tmp/`)
gen-public-api-exports-catalog:
    uv {{ UV_OPTIONS }} run python scripts/gen-public-api-exports-catalog.py

# 工具: `llmanspec/` 脱敏 (自动叠加本地 `sanitize_rules.local.yaml`; 默认强制 apply)
llmanspec-sanitize:
    uv {{ UV_OPTIONS }} run python scripts/sanitize.py --apply --root llmanspec

# 检查: `llmanspec/` + staged 脱敏 (dry-run; 若存在命中则失败)
llmanspec-sanitize-check:
    #!/usr/bin/env bash
    set -euo pipefail

    # Step 1: 检查 llmanspec/ 目录内容
    set +e
    uv {{ UV_OPTIONS }} run python scripts/sanitize.py --check --root llmanspec
    rc_dir=$?
    set -e

    # Step 2: 检查暂存变更（在 commit 前/CI 外兜住私有字面量）
    set +e
    uv {{ UV_OPTIONS }} run python scripts/check-staged-sanitize.py
    rc_staged=$?
    set -e

    if [ "$rc_dir" -ne 0 ] || [ "$rc_staged" -ne 0 ]; then
        echo ""
        echo "[error] sanitize check failed" >&2
        if [ "$rc_dir" -ne 0 ]; then
            echo "  - llmanspec/ 目录中有脱敏命中; 运行: just llmanspec-sanitize" >&2
        fi
        if [ "$rc_staged" -ne 0 ]; then
            echo "  - 暂存变更中有脱敏命中; 运行: just llmanspec-sanitize 或手动替换后重新 stage" >&2
        fi
        exit 1
    fi

# 安装 pre-commit hook：每次 git commit 前自动检查暂存变更脱敏
install-sanitize-hook:
    bash scripts/install-sanitize-hook.sh

# 检查: llmanspec 提案/规范的脱敏与结构校验 (自动叠加本地 `sanitize_rules.local.yaml`; 缺失时脚本仅在非 CI 告警)
#
# 注意:
# - 本 gate 默认严格检查：若发现命中，将自动 apply 脱敏并失败退出（避免敏感字面量继续停留在工作区/产物中）。
llmanspec-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"

    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-spec-graph-anchors" uv {{ UV_OPTIONS }} run python scripts/check-spec-graph-anchors.py --check $quiet_flag
    qa_step "check-glossary-sweep" uv {{ UV_OPTIONS }} run python scripts/check-glossary-sweep.py --check $quiet_flag

    if command -v llman-sdd >/dev/null 2>&1; then
        if [ "$(qa_level)" -eq 0 ]; then
            # L0 静默: qa_step 捕获, 通过仅 [pass] 行, 失败全量 dump
            qa_step "llmanspec-check" llman-sdd validate --all --strict
        elif [ "$(qa_level)" -eq 1 ]; then
            # L1 摘要: 捕获后过滤状态/汇总行, 只留 warning/error 信息; 失败全量 dump
            # (0.4.0 起报告命令缺省 TOON; 过滤器按 human 行口径, 显式固定 --output human)
            out="$(llman-sdd validate --all --strict --output human 2>&1)" || {
                printf '%s\n' "$out" >&2
                exit 1
            }
            printf '%s\n' "$out" | { grep -v '^OK ' | grep -v '^Staleness: ' | grep -v '^Note: ' \
                  | grep -v 'Working tree is dirty' | grep -v '^Totals:' | grep -v '^INFO:' \
                  || true; }
        else
            llman-sdd validate --all --strict
        fi
        exit 0
    fi

    ci_value="$(printf '%s' "${CI:-}" | tr '[:upper:]' '[:lower:]')"
    case "$ci_value" in
        ""|0|false|no|off)
            echo "[error] llman-sdd CLI not found; install it before running llmanspec-check." >&2
            exit 2
            ;;
        *)
            echo "[warn] llman-sdd CLI not found in CI; skipping llman-sdd validate --all --strict." >&2
            exit 0
            ;;
    esac

# 检查: 规格绑定引用是否悬空 (tests/src/scripts 中的 `@llmanspec:req:` 与 `对应 specs:` 说明)
check-spec-bindings:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-spec-bindings" uv {{ UV_OPTIONS }} run python scripts/check-spec-bindings.py --check $quiet_flag

# 报告: 未绑定到测试引用的需求 (告警, 不失败)
report-spec-bindings:
    #!/usr/bin/env bash
    set -euo pipefail
    uv {{ UV_OPTIONS }} run python scripts/check-spec-bindings.py --report-unbound

# 检查: 本次变更新增的需求是否带锚点 (默认基线 HEAD; CI 可用 BASE=origin/main)
check-spec-bindings-incremental BASE="HEAD":
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "check-spec-bindings-incremental" uv {{ UV_OPTIONS }} run python scripts/check-spec-bindings.py --require-new-anchors --base "{{ BASE }}"

# 检查: 图谱大纲 @state/@flow 边锚点与 @req 悬空
check-spec-graph-anchors:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-spec-graph-anchors" uv {{ UV_OPTIONS }} run python scripts/check-spec-graph-anchors.py --check $quiet_flag

# 检查: llmanspec 术语旧词清扫 (术语表别名/历史归档除外)
check-glossary-sweep:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-glossary-sweep" uv {{ UV_OPTIONS }} run python scripts/check-glossary-sweep.py --check $quiet_flag

# 工具: 统一主包/子包/前端版本 (默认 dry-run; 需要 YES 才执行)
bump-versions VERSION="" CONFIRM="":
    #!/usr/bin/env bash
    set -euo pipefail
    version="{{ VERSION }}"
    confirm="{{ CONFIRM }}"
    apply=""

    if [ "$confirm" = "YES" ] || [ "$confirm" = "CONFIRM=YES" ]; then
        apply="YES"
    elif [ -n "$confirm" ]; then
        echo "[warn] confirm token ignored (expected 'YES'):" "$confirm" >&2
    fi

    # 主包版本优先用 `uv version` 管理,避免忘记 re-lock.
    if [ -n "$version" ]; then
        if [ -n "$apply" ]; then
            uv {{ UV_OPTIONS }} version "$version"
            uv {{ UV_OPTIONS }} run python scripts/gen-project-constants.py
        else
            uv {{ UV_OPTIONS }} version --dry-run "$version"
        fi
    fi

    args=()
    if [ -n "$version" ]; then
        args+=( --version "$version" )
    fi
    if [ -n "$apply" ]; then
        args+=( --apply )
    fi
    uv {{ UV_OPTIONS }} run python scripts/bump-versions.py "${args[@]}"

    # bump 子包后需要更新 workspace lock,否则 `uv lock --check` 会失败.
    if [ -n "$apply" ]; then
        uv {{ UV_OPTIONS }} lock
    fi

# 生成: Agent Skill 数据
gen-agent-skill:
    uv {{ UV_OPTIONS }} run python scripts/gen-agent-skill.py

# 生成: scalim-public-api skill 受控参考产物
gen-public-api-skill:
    uv {{ UV_OPTIONS }} run python scripts/gen-public-api-skill.py

# 生成: README 受控示例注入 + memory-compare SVG
gen-readme-examples:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{ justfile_directory() }}"
    PYTHONPATH="{{ justfile_directory() }}${PYTHONPATH:+:$PYTHONPATH}" uv {{ UV_OPTIONS }} run python scripts/gen-readme-examples.py

# 检查: README 注入/图资产 drift（跑通由 just examples 覆盖主线 demo_big_data_report 最小示例章节）
readme-examples:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{ justfile_directory() }}"
    PYTHONPATH="{{ justfile_directory() }}${PYTHONPATH:+:$PYTHONPATH}" uv {{ UV_OPTIONS }} run python scripts/gen-readme-examples.py --check

# 生成: 文档站点受控生成物(含 injected blocks)
gen-docs: gen-readme-examples
    uv {{ UV_OPTIONS }} run python scripts/gen-docs.py

# 检查: docs 生成物是否有 drift
docs-drift-check:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{ justfile_directory() }}"
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    export PYTHONPATH="{{ justfile_directory() }}${PYTHONPATH:+:$PYTHONPATH}"
    qa_step "readme-examples-drift" uv {{ UV_OPTIONS }} run python scripts/gen-readme-examples.py --check
    qa_step "docs-drift-check" uv {{ UV_OPTIONS }} run python scripts/gen-docs.py --check

# 生成: 所有需要生成的数据
gen: gen-project-constants gen-yaml-dsl-schema gen-agent-skill gen-public-api-skill gen-viz-data gen-viz-schedule-plan gen-readme-examples gen-docs

# 报告: 各 notebook 对 Tier1 公开 API 入口的覆盖(CSV 格式)
report-notebooks-coverage:
    uv {{ UV_OPTIONS }} run python scripts/report-notebooks-coverage.py

# 门禁: 每个 **/__init__.py re-export 入口覆盖率 ≥ 10%
check-notebooks-coverage:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-notebooks-coverage" uv {{ UV_OPTIONS }} run python scripts/report-notebooks-coverage.py --min-pct 1 $quiet_flag

# 门禁: 自定义每个入口的最低覆盖率阈值
check-notebooks-coverage-threshold threshold:
    uv {{ UV_OPTIONS }} run python scripts/report-notebooks-coverage.py --min-pct {{ threshold }} --quiet

# 检查: 类型检查(ty 唯一门禁; 秒级全量, 仅 error 级阻断; strict 近似规则集见 `[tool.ty.overrides]`)
type-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "type-check" uv {{ UV_OPTIONS }} run ty check src/scalim --output-format concise --no-progress --exit-zero-on-warning

# 检查: packages/ 全部 workspace 子包类型检查(与 src/scalim 门禁同语义)
type-check-packages:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "type-check-packages" uv {{ UV_OPTIONS }} run ty check packages --python .venv --output-format concise --no-progress --exit-zero-on-warning

# 检查: 格式化&Lint (只检查;不改文件)
lint: type-check
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "ruff format --check" uv {{ UV_OPTIONS }} run ruff format --check .
    qa_step "ruff check" uv {{ UV_OPTIONS }} run ruff check .

# 检查: 类型错误检查 / lint错误并修复
lintfix: type-check
    uv {{ UV_OPTIONS }} run ruff format .
    uv {{ UV_OPTIONS }} run ruff check --fix .

# 检查: 文档字符串/注释语言(中文为主;允许反引号包裹技术词)
py-doc-language-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    qa_step "py-doc-language-check" uv {{ UV_OPTIONS }} run python scripts/check-py-doc-language.py

# 检查: `src/scalim/` 运行时契约规则(`ty` 顶层指令 + 严格顶层规则 + 类内 `if TYPE_CHECKING:` 条件方法)
top-level-type-pragmas-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "top-level-type-pragmas-check" uv {{ UV_OPTIONS }} run python scripts/check-top-level-type-pragmas.py --strict-top-level $quiet_flag

# 检查: `src/scalim/` 注释/文档字符串英文需用反引号包裹(更严格)
comments-cn-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "comments-cn-check" uv {{ UV_OPTIONS }} run python scripts/check-comments-cn.py $quiet_flag

# 检查: 运行时输出文案语言(中文为主). 同时写入 `.tmp/artifacts/` 以便 CI 上传
py-output-language-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "py-output-language-check" uv {{ UV_OPTIONS }} run python scripts/check-py-output-language.py --report .tmp/artifacts/output-language.report.txt $quiet_flag

# 检查: 运行单元测试
test:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="{{ _qa_pytest_quiet }}"
    fi
    qa_step "test" uv {{ UV_OPTIONS }} run pytest tests/ -q $quiet_flag

# 检查: 运行单元测试 (gate: xdist + coverage)
test-gate:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="{{ _qa_pytest_quiet }}"
    fi
    if [ "$(qa_level)" -eq 0 ]; then
        qa_step "test-gate" uv {{ UV_OPTIONS }} run pytest tests/ -q -n auto --cov=scalim --cov-report=term-missing --cov-fail-under=100 $quiet_flag
    else
        uv {{ UV_OPTIONS }} run pytest tests/ -q -n auto --cov=scalim --cov-report=term-missing --cov-fail-under=100 $quiet_flag 2>&1 | sed '/^\.\{30,\}$/d'
    fi

# 检查: 生成 branch coverage 报告(不做阈值门禁;用于定位 missing branches)
test-gate-branch-report:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="{{ _qa_pytest_quiet }}"
    fi
    if [ "$(qa_level)" -eq 0 ]; then
        qa_step "test-gate-branch-report" uv {{ UV_OPTIONS }} run pytest tests/ -q -n auto --cov=scalim --cov-branch --cov-report=term-missing --cov-report=json:.tmp/coverage.json $quiet_flag
    else
        uv {{ UV_OPTIONS }} run pytest tests/ -q -n auto --cov=scalim --cov-branch --cov-report=term-missing --cov-report=json:.tmp/coverage.json $quiet_flag 2>&1 | sed '/^\.\{30,\}$/d'
    fi

# 检查: core 覆盖率 gate (statements + branches; core 由 allow-non-core-file 治理标记决定)
core-coverage-report:
    #!/usr/bin/env bash
    set -euo pipefail
    quiet_flag=""
    if [ -z "{{ QA_VERBOSE }}" ]; then
        quiet_flag="--quiet"
    fi
    uv {{ UV_OPTIONS }} run python scripts/check-core-coverage.py --coverage-json .tmp/coverage.json --require-statements 100 --require-branches 100 $quiet_flag

# 检查: core 覆盖率 (statements + branches; core 由 allow-non-core-file 治理标记决定)
core-coverage-check:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "core-coverage-check" uv {{ UV_OPTIONS }} run python scripts/check-core-coverage.py --coverage-json .tmp/coverage.json --require-statements 100 --require-branches 100 --check $quiet_flag

# 检查: 测试门禁覆盖率 (statements + branches; core 由 allow-non-core-file 治理标记决定)
#
# 先执行 statements/line coverage gate(SSOT: --cov-fail-under=100),再执行 core branch gate.
# 静默模式: just test-gate-core-coverage
# 完整输出: just QA_VERBOSE=1 test-gate-core-coverage
test-gate-core-coverage: test-gate test-gate-branch-report core-coverage-check

# 压力测试: 运行
bench *ARGS:
    # Performance baseline run only. Typical workflows:
    # - Save baseline: `just bench-baseline-save`
    # - Compare vs latest baseline: `just bench-compare`
    # - Gate regressions (default mean:10%): `just bench-compare-fail` or `just bench-compare-fail "mean:5%"`
    uv {{ UV_OPTIONS }} run pytest tests/bench -v -m bench --benchmark-only -n 0 --no-cov -o addopts="" {{ ARGS }}

# 压力测试: 保存基准
bench-baseline-save:
    uv {{ UV_OPTIONS }} run pytest tests/bench -v -m bench --benchmark-only -n 0 --no-cov --benchmark-save baseline -o addopts=""

# 压力测试: 对比基准
bench-compare:
    uv {{ UV_OPTIONS }} run pytest tests/bench -v -m bench --benchmark-only -n 0 --no-cov --benchmark-compare -o addopts=""

# 压力测试: 对比基准(失败阈值)
bench-compare-fail THRESH="mean:10%":
    # Default: mean:10%. Override: `just bench-compare-fail "mean:5%"`
    uv {{ UV_OPTIONS }} run pytest tests/bench -v -m bench --benchmark-only -n 0 --no-cov --benchmark-compare --benchmark-compare-fail {{ THRESH }} -o addopts=""

# 内存压力测试: 运行
bench-memray *ARGS:
    # Memray memory profiling (dev-only). Outputs to .benchmarks/memray/
    mkdir -p .benchmarks/memray
    uv {{ UV_OPTIONS }} run pytest tests/bench -v -m bench --benchmark-only -n 0 --no-cov -o addopts="" --memray --memray-bin-path .benchmarks/memray {{ ARGS }}

# 内存压力测试: 显示最耗内存的分配
bench-memray-most MOST:
    # Show top allocation sites while collecting memray output.
    mkdir -p .benchmarks/memray
    uv {{ UV_OPTIONS }} run pytest tests/bench -v -m bench --benchmark-only -n 0 --no-cov -o addopts="" --memray --memray-bin-path .benchmarks/memray --most-allocations {{ MOST }}

# 外部基线矩阵官方重测（SSOT: docs/doc/releases/repro/external-baseline/run_ab.py）
# 数字资产: docs/doc/assets/data/external-baseline-0.10.json；产物落 .tmp/ 不入库。
# 约定: minor 版本发布前重测一次并同步更新数据 JSON / benchmark 页 / README 性能小节。
# 典型: just bench-external --runs 3            # 完整官方测量(约 25-40 分钟)
#       just bench-external --runs 1 --rows-scale 0.05   # 冒烟
bench-external *ARGS:
    uv {{ UV_OPTIONS }} run --with polars --with xlsxwriter python docs/doc/releases/repro/external-baseline/run_ab.py {{ ARGS }}

# 外部基线扩展探针官方重测（扫参/函数复杂度/慢源分片并行/历史 0.10 py36 基线；SSOT: run_probes.py）
# 数据资产: docs/doc/assets/data/external-baseline-0.10.probes.json；产物落 .tmp/ 不入库。
bench-external-probes *ARGS:
    uv {{ UV_OPTIONS }} run --with polars python docs/doc/releases/repro/external-baseline/run_probes.py {{ ARGS }}

# Profiling: execution hotspots (dev-only)
profile-cpu SCALE="stress" TARGETS="relations" BATCH_SIZE="100":
    mkdir -p .tmp/artifacts/perf
    uv {{ UV_OPTIONS }} run py-spy record -o .tmp/artifacts/perf/ecommerce_{{ TARGETS }}_{{ SCALE }}_pyspy.svg -- \
        python scripts/profile-execution-hotspots.py --scale {{ SCALE }} --targets {{ TARGETS }} --batch-size {{ BATCH_SIZE }}

profile-cpu-top SCALE="stress" TARGETS="relations" BATCH_SIZE="100":
    uv {{ UV_OPTIONS }} run py-spy top -- \
        python scripts/profile-execution-hotspots.py --scale {{ SCALE }} --targets {{ TARGETS }} --batch-size {{ BATCH_SIZE }}

# 交互笔记: 打开笔记首页
notebook:
    uv {{ UV_OPTIONS }} run marimo edit notebooks/marimo/

# 运行示例: 大数据的示例
examples-big-data:
    SCALIM_EXAMPLES_SUITES=demo_big_data_report PYTHONPATH="{{ justfile_directory() }}${PYTHONPATH:+:$PYTHONPATH}" uv {{ UV_OPTIONS }} run python scripts/run-marimo-notebooks.py

# 运行示例: 运行所有示例
examples:
    #!/usr/bin/env bash
    set -euo pipefail
    cd "{{ justfile_directory() }}"
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    export PYTHONPATH="{{ justfile_directory() }}${PYTHONPATH:+:$PYTHONPATH}"
    qa_step "examples" uv {{ UV_OPTIONS }} run python scripts/run-marimo-notebooks.py

alias example := examples

# Prompt 评测: 确定性 core(不依赖密钥/网络/Node). 输出到 `.tmp/artifacts/prompt-eval/`
prompt-eval:
    uv {{ UV_OPTIONS }} run python scripts/prompt-eval.py

# Prompt 评测: CI/check 模式(确定性 core + 受控输出)
prompt-eval-check:
    uv {{ UV_OPTIONS }} run python scripts/prompt-eval.py --check

# Prompt 评测: 可选模型层(独立入口; 当前仅占位)
prompt-eval-llm:
    uv {{ UV_OPTIONS }} run python scripts/prompt-eval.py --llm

# Prompt 评测: 可选模型层(在仓库外的临时目录; 避免 uv/.venv 冲突)
prompt-eval-llm-tmp OUTPUT_DIR="/tmp/scalim-prompt-eval":
    python scripts/prompt-eval.py --llm --output-dir "{{ OUTPUT_DIR }}"

# Prompt 评测: 可选 coding-agent 套件(promptfoo + agent; 昂贵)
prompt-eval-agent:
    uv {{ UV_OPTIONS }} run python scripts/prompt-eval.py --llm-agent

# Prompt 评测: coding-agent 套件(仓库外临时目录; 避免 uv/.venv 冲突)
prompt-eval-agent-tmp OUTPUT_DIR="/tmp/scalim-prompt-eval-agent":
    python scripts/prompt-eval.py --llm-agent --output-dir "{{ OUTPUT_DIR }}"

# 报告: cast 使用基线
report-cast-usage:
    uv {{ UV_OPTIONS }} run python scripts/check-cast-usage.py

# 检查: cast 使用必须显式 allow
check-cast-usage:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-cast-usage" uv {{ UV_OPTIONS }} run python scripts/check-cast-usage.py --check $quiet_flag

# 报告: pragma no cover 基线
report-no-cover:
    uv {{ UV_OPTIONS }} run python scripts/check-no-cover.py

# 检查: pragma no cover 必须显式 allow
check-no-cover:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-no-cover" uv {{ UV_OPTIONS }} run python scripts/check-no-cover.py --check $quiet_flag

# 检查: `# pragma: no branch` 使用必须显式 allow
check-no-branch:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-no-branch" uv {{ UV_OPTIONS }} run python scripts/check-no-branch.py --check $quiet_flag

# 报告: dynattr 使用基线
report-dynattr:
    uv {{ UV_OPTIONS }} run python scripts/check-dynattr.py

# 检查: dynattr 使用必须显式 allow
check-dynattr:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-dynattr" uv {{ UV_OPTIONS }} run python scripts/check-dynattr.py --check $quiet_flag

# 报告: hotspot module 体量基线 (行数 SHOULD; 不阻断)
report-module-size:
    uv {{ UV_OPTIONS }} run python scripts/check-module-size.py

# 检查: hotspot module 硬味天花板 (LOC_HARD_TASTE); 舒适区超阈不再硬失败
check-module-size:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-module-size" uv {{ UV_OPTIONS }} run python scripts/check-module-size.py --check $quiet_flag

# 报告: ENTRY 函数复杂度基线
report-complexity:
    uv {{ UV_OPTIONS }} run --with radon --with cognitive-complexity python scripts/check-complexity.py

# 检查: ENTRY 函数复杂度硬闸 (cognitive + cyclomatic)
check-complexity:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-complexity" uv {{ UV_OPTIONS }} run --with radon --with cognitive-complexity python scripts/check-complexity.py --check $quiet_flag

# 软雷达: 更广 src/scalim top-N (不失败)
complexity:
    uv {{ UV_OPTIONS }} run --with radon --with cognitive-complexity python scripts/check-complexity.py --radar

# 报告: core event dispatch map 完整性基线
report-dispatch-map-completeness:
    uv {{ UV_OPTIONS }} run python scripts/check-dispatch-map-completeness.py

# 检查: core event dispatch map 完整性(新增事件需显式加入/忽略)
check-dispatch-map-completeness:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-dispatch-map-completeness" uv {{ UV_OPTIONS }} run python scripts/check-dispatch-map-completeness.py --check $quiet_flag

# 报告: print(...) 使用基线
report-print-usage:
    uv {{ UV_OPTIONS }} run python scripts/check-no-print.py

# 检查: runtime 禁止 print(...)
check-no-print:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-no-print" uv {{ UV_OPTIONS }} run python scripts/check-no-print.py --check $quiet_flag

# 检查: tests/ 禁止 time.sleep 轮询 (allowlist 除外)
check-no-test-sleep:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-no-test-sleep" uv {{ UV_OPTIONS }} run python scripts/check-no-test-sleep.py --check $quiet_flag

# 报告: noqa C901 使用基线
report-noqa-c901:
    uv {{ UV_OPTIONS }} run python scripts/check-noqa-c901.py

# 检查: `# noqa: C901` 必须显式 allow 且携带 plan
check-noqa-c901:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-noqa-c901" uv {{ UV_OPTIONS }} run python scripts/check-noqa-c901.py --check $quiet_flag

# 检查: public API surface governance (`__all__` 约束 + 内部模块封堵)
check-api-surface-governance:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-api-surface-governance" uv {{ UV_OPTIONS }} run python scripts/check-api-surface-governance.py --check $quiet_flag

# 检查: Tier 1 curated entrypoints 一致性(marker 语法 + 去重 + 模块存在 + 字面量 `__all__`)
check-public-api-curated-entrypoints:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-public-api-curated-entrypoints" uv {{ UV_OPTIONS }} run python scripts/check-public-api-curated-entrypoints.py --check $quiet_flag

# 检查: Tier1 curated entrypoints 与 examples/pytest public_api suite 覆盖漂移
check-public-api-suite-coverage:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-public-api-suite-coverage" uv {{ UV_OPTIONS }} run python scripts/check-public-api-suite-coverage.py --check $quiet_flag

# 检查: export API(`__all__`) 必须使用 tuple 字面量
check-export-api-must-tuple:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-export-api-must-tuple" uv {{ UV_OPTIONS }} run scripts/check-export-api-must-tuple.py --check $quiet_flag

# 检查: user-facing materials 不得引用内部/不安全导入路径
check-user-material-import-boundaries:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-user-material-import-boundaries" uv {{ UV_OPTIONS }} run python scripts/check-user-material-import-boundaries.py --check $quiet_flag

# 检查: 主包导入图无环 + 禁止函数内导入(失败=严重架构违规; quiet 不吞 stderr)
check-import-graph:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-import-graph" uv {{ UV_OPTIONS }} run python scripts/check-import-graph.py --check $quiet_flag

# 检查: workflow layering gate (workflow 不得依赖 dsl; yaml_dsl/runtime 不得包含 workflow_*.py)
# 失败=严重架构违规; quiet 不吞 stderr
check-workflow-layering:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-workflow-layering" uv {{ UV_OPTIONS }} run python scripts/check-workflow-layering.py --check $quiet_flag

# 检查: tests domain suites gate (目录结构 + tests.* 字符串引用边界)
check-tests-domain-suites:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-tests-domain-suites" uv {{ UV_OPTIONS }} run python scripts/check-tests-domain-suites.py --check $quiet_flag

# 检查: monkeypatch policy gate (禁止 patch private name / patch global import)
check-monkeypatch-policy:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-monkeypatch-policy" uv {{ UV_OPTIONS }} run python scripts/check-monkeypatch-policy.py --check $quiet_flag

# 检查: 章节 notebook cells-native gate (r1113 run_* 主路径委托 / r1114 details expected* 键)
check-notebook-cells-native:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-notebook-cells-native" uv {{ UV_OPTIONS }} run python scripts/check-notebook-cells-native.py --check $quiet_flag

# 报告: `object` 类型标注基线
report-object-type:
    uv {{ UV_OPTIONS }} run python scripts/check-object-type.py

# 检查: `object` 类型标注必须显式 allow (scripts 白名单除外)
check-object-type:
    #!/usr/bin/env bash
    set -euo pipefail
    source "{{ justfile_directory() }}/scripts/qa-step.sh"
    export QA_VERBOSE="{{ QA_VERBOSE }}"
    quiet_flag=""
    if [ "$(qa_level)" != "2" ]; then
        quiet_flag="--quiet"
    fi
    qa_step "check-object-type" uv {{ UV_OPTIONS }} run python scripts/check-object-type.py --check $quiet_flag

# QA: 仅py轻量的检查(不含 tests gate; 便于组合复用)
quick-check-only-py-no-test-gate: uv-lock-check lint type-check-packages check-cast-usage check-no-cover check-no-branch check-dynattr check-object-type check-complexity check-module-size check-dispatch-map-completeness check-no-print check-no-test-sleep check-noqa-c901 check-api-surface-governance check-public-api-curated-entrypoints check-public-api-suite-coverage check-export-api-must-tuple check-user-material-import-boundaries check-import-graph check-workflow-layering check-tests-domain-suites check-monkeypatch-policy check-notebook-cells-native check-spec-bindings check-spec-bindings-incremental py-doc-language-check top-level-type-pragmas-check comments-cn-check py-output-language-check generated-artifacts-drift-check doc-governance-check md-ssot-check stdlib-collisions-check llmanspec-check

# QA: 仅py轻量的检查
quick-check-only-py: quick-check-only-py-no-test-gate test-gate

alias quick-qa-only-py := quick-check-only-py

# QA: 所有轻量的检查
quick-check: quick-check-only-py

alias quick-qa := quick-check

# QA: 仅py完整的检查(不包含 frontend; 作为 qa 的可组合基础)
check-only-py: quick-check-only-py-no-test-gate test-gate-core-coverage

# QA: 所有完整的检查(最全面入口; MUST 覆盖全部质量门禁)
# README 最小示例跑通：`examples`（主线 `demo_big_data_report` 章节 ch005/ch010/ch020）；注入/图 drift：`docs-drift-check`（经 generated-artifacts-drift-check）
check: check-only-py frontend-check examples check-notebooks-coverage

alias qa := check

# 清理缓存/产物 (默认 dry-run; 需要 YES 才执行)
clean-cache CONFIRM="":
    #!/usr/bin/env bash
    set -euo pipefail
    shopt -s nullglob

    confirm="{{ CONFIRM }}"
    root="{{ justfile_directory() }}"

    cd "$root"

    mode="dry-run"
    if [ "$confirm" = "YES" ]; then
        mode="execute"
    elif [ -n "$confirm" ]; then
        echo "[warn] confirm token ignored (expected 'YES'):" "$confirm" >&2
    fi

    targets=()

    add_if_exists() {
        local p="$1"
        if [ -e "$p" ]; then
            targets+=( "$p" )
        fi
    }

    add_find_dirs() {
        local find_root="$1"
        local name="$2"

        if [ ! -d "$find_root" ]; then
            return 0
        fi

        while IFS= read -r d; do
            targets+=( "$d" )
        done < <(
            find "$find_root" \
                -type d \( -name .git -o -name .venv -o -name node_modules \) -prune -false \
                -o -type d -name "$name" -prune -print
        )
    }

    # light
    add_if_exists .ruff_cache
    add_if_exists .pytest_cache
    add_if_exists .mypy_cache
    add_if_exists .pytype
    add_if_exists .pyre
    add_if_exists .hypothesis
    add_if_exists .cache
    add_if_exists .benchmarks/memray
    add_if_exists .uv-cache

    add_if_exists .coverage
    for f in .coverage.*; do
        add_if_exists "$f"
    done
    add_if_exists coverage.xml
    add_if_exists htmlcov

    add_if_exists build
    add_if_exists dist
    add_if_exists site

    add_find_dirs . __pycache__
    # add_if_exists .tmp
    # add_find_dirs . .tmp

    while IFS= read -r d; do
        targets+=( "$d" )
    done < <(find . -maxdepth 3 -type d -name "*.egg-info" -prune -print)

    # Normalize + dedupe + sort
    if [ "${#targets[@]}" -eq 0 ]; then
        echo "MODE=$mode ROOT=$root"
        echo "[ok] nothing to clean"
        exit 0
    fi

    mapfile -t targets < <(
        printf "%s\n" "${targets[@]}" \
            | sed 's#^\./##' \
            | awk 'NF' \
            | sort -u
    )

    echo "MODE=$mode ROOT=$root"
    printf "%s\n" "${targets[@]}"

    if [ "$mode" = "dry-run" ]; then
        echo ""
        echo "Dry-run only."
        echo "To execute:"
        echo "  just clean-cache YES"
        exit 0
    fi

    git_tracked() {
        local p="$1"
        if ! command -v git >/dev/null 2>&1; then
            return 1
        fi
        if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
            return 1
        fi
        git ls-files --error-unmatch -- "$p" >/dev/null 2>&1
    }

    safe_rm_rf() {
        local p="$1"

        case "$p" in
            ""|"."|"./")
                echo "[skip unsafe] empty or root path" >&2
                return 0
                ;;
            /*)
                echo "[skip unsafe] absolute path:" "$p" >&2
                return 0
                ;;
            ../*|./../*|*/../*|*/..|*/../)
                echo "[skip unsafe] path traversal:" "$p" >&2
                return 0
                ;;
        esac

        if git_tracked "$p"; then
            echo "[skip tracked]" "$p" >&2
            return 0
        fi

        rm -rf -- "$p"
        echo "[rm]" "$p" >&2
    }

    for p in "${targets[@]}"; do
        if [ -e "$p" ]; then
            safe_rm_rf "$p"
        fi
    done
