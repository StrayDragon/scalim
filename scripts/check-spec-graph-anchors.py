# ruff: noqa: T201
"""检查 `llmanspec` 图谱大纲的 `@req` 锚点覆盖与悬空引用.

`@llmanspec:req:r1117`
`@llmanspec:req:r1119`
`@llmanspec:req:r1121`
`@llmanspec:req:r1122`
`@llmanspec:req:r1125`
`@llmanspec:req:r1126`
`@llmanspec:req:r1127`
`@llmanspec:req:r1129`
`@llmanspec:req:r1130`
`@llmanspec:req:r1140`
`@llmanspec:req:r1141`
`@llmanspec:req:r1142`
`@llmanspec:req:r1146`
`@llmanspec:req:r1147`
`@llmanspec:req:r1149`
`@llmanspec:req:r1151`
`@llmanspec:req:r1152`

规则:
- `@state` / `@flow` 的每个数据行 `MUST` 在 `条件` 列挂载至少一个 `@req:rN`.
- `@decision_table` `MUST` 位于挂 `@req` 的规则块内.
- 图内所有 `@req` 引用 `MUST` 能解析到现存需求.
- `@nodes` 叶子节点缺 `人类说明` 只告警, 不失败.

用法:
    `uv run python scripts/check-spec-graph-anchors.py`
    `uv run python scripts/check-spec-graph-anchors.py --json`
    `uv run python scripts/check-spec-graph-anchors.py --quiet`

输出合约:
- 通过时打印一行摘要; `--quiet` 抑制该摘要.
- 失败时打印 `[未锚定]` / `[悬空]` 明细与摘要, 退出码 1.
- `--json` 输出结构化结果.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_REQ_LINE_RE = re.compile(r"^@req:(r\d+)(?:\s+@[A-Za-z_][\w-]*)*$")
_REQ_REF_RE = re.compile(r"@req:(r\d+)")
_SCENARIO_RE = re.compile(r"^(?:场景大纲|场景模板|Scenario Outline)\s*:")
_TAG_RE = re.compile(r"(?:^|\s)@(state|flow|decision_table|nodes)(?:\s|$)")


@dataclass
class ScenarioBlock:
    """一个图谱大纲块: 标签、所属规则 `@req`、表头与数据行."""

    path: Path
    line: int
    tag: str
    req_id: str | None
    header: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)


def _split_row(line: str) -> list[str] | None:
    """把 `| a | b |` 表格行拆为单元格; 非表格行返回 None."""
    text = line.strip()
    if not text.startswith("|") or not text.endswith("|"):
        return None
    return [cell.strip() for cell in text[1:-1].split("|")]


def _parse_blocks(path: Path) -> list[ScenarioBlock]:
    """按标签 + `场景大纲:` + `例子:` 解析单个 `feature` 文件的图谱块."""
    lines = path.read_text(encoding="utf-8").splitlines()
    blocks: list[ScenarioBlock] = []
    current_req: str | None = None
    pending_req: str | None = None
    pending_tag: str | None = None
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith("规则:"):
            current_req = pending_req
            pending_req = None
            pending_tag = None
        elif stripped.startswith("场景:") and not _SCENARIO_RE.match(stripped):
            pending_tag = None
        req_match = _REQ_LINE_RE.match(stripped)
        if req_match is not None:
            pending_req = req_match.group(1)
        tag_match = _TAG_RE.search(stripped)
        if tag_match is not None:
            pending_tag = tag_match.group(1)
        if pending_tag is not None and _SCENARIO_RE.match(stripped):
            tag = pending_tag
            pending_tag = None
            scenario_line = i + 1
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("例子:"):
                j += 1
            header: list[str] = []
            rows: list[list[str]] = []
            if j + 1 < len(lines):
                header = _split_row(lines[j + 1]) or []
                k = j + 2
                while k < len(lines):
                    row = _split_row(lines[k])
                    if row is None:
                        break
                    rows.append(row)
                    k += 1
                i = k - 1
            blocks.append(ScenarioBlock(path=path, line=scenario_line, tag=tag, req_id=current_req, header=header, rows=rows))
        i += 1
    return blocks


def _collect_req_ids(specs_dir: Path) -> set[str]:
    """收集全部 `@req:rN` 规则锚点, 作为引用解析索引."""
    ids: set[str] = set()
    for path in specs_dir.glob("*.feature"):
        for line in path.read_text(encoding="utf-8").splitlines():
            match = _REQ_LINE_RE.match(line.strip())
            if match is not None:
                ids.add(match.group(1))
    return ids


def _index(header: list[str], name: str) -> int | None:
    """返回列名下标; 不存在时返回 None."""
    try:
        return header.index(name)
    except ValueError:
        return None


def _rel(root: Path, path: Path) -> str:
    """返回仓库相对路径, 便于定位."""
    return path.relative_to(root).as_posix()


def _check(root: Path) -> dict[str, object]:
    """执行锚点覆盖检查并返回结构化结果."""
    specs_dir = root / "llmanspec" / "specs"
    req_ids = _collect_req_ids(specs_dir)
    blocks: list[ScenarioBlock] = []
    for path in sorted(specs_dir.glob("*.feature")):
        blocks.extend(_parse_blocks(path))

    state_edges = state_anchored = 0
    flow_edges = flow_anchored = 0
    decision_tables = decision_targeted = 0
    nodes_tables = 0
    nodes_missing_summary = 0
    nodes_missing: list[dict[str, object]] = []
    unanchored: list[dict[str, object]] = []
    dangling: list[dict[str, object]] = []

    for block in blocks:
        if block.tag in {"state", "flow"}:
            condition_idx = _index(block.header, "条件")
            verify_idx = _index(block.header, "验证")
            for row_idx, row in enumerate(block.rows, start=1):
                condition_refs: list[str] = []
                verify_refs: list[str] = []
                if condition_idx is not None and condition_idx < len(row):
                    condition_refs.extend(_REQ_REF_RE.findall(row[condition_idx]))
                if verify_idx is not None and verify_idx < len(row):
                    verify_refs.extend(_REQ_REF_RE.findall(row[verify_idx]))
                anchored = bool(condition_refs)
                if block.tag == "state":
                    state_edges += 1
                    state_anchored += int(anchored)
                else:
                    flow_edges += 1
                    flow_anchored += int(anchored)
                if not anchored:
                    unanchored.append({"file": _rel(root, block.path), "line": block.line, "tag": block.tag, "row": row_idx})
                for ref in [*condition_refs, *verify_refs]:
                    if ref not in req_ids:
                        dangling.append({"file": _rel(root, block.path), "line": block.line, "req": ref})
        elif block.tag == "decision_table":
            decision_tables += 1
            if block.req_id is not None:
                decision_targeted += 1
        elif block.tag == "nodes":
            nodes_tables += 1
            node_idx = _index(block.header, "节点")
            nest_idx = _index(block.header, "引用")
            summary_idx = _index(block.header, "人类说明")
            for row in block.rows:
                has_nest = nest_idx is not None and nest_idx < len(row) and row[nest_idx].strip() != ""
                summary = row[summary_idx].strip() if summary_idx is not None and summary_idx < len(row) else ""
                if not has_nest and summary == "":
                    nodes_missing_summary += 1
                    node_name = row[node_idx].strip() if node_idx is not None and node_idx < len(row) else ""
                    nodes_missing.append({"file": _rel(root, block.path), "line": block.line, "node": node_name})
                if nest_idx is not None and nest_idx < len(row):
                    for ref in _REQ_REF_RE.findall(row[nest_idx]):
                        if ref not in req_ids:
                            dangling.append({"file": _rel(root, block.path), "line": block.line, "req": ref})

    return {
        "state_edges": state_edges,
        "state_anchored": state_anchored,
        "flow_edges": flow_edges,
        "flow_anchored": flow_anchored,
        "decision_tables": decision_tables,
        "decision_targeted": decision_targeted,
        "nodes_tables": nodes_tables,
        "nodes_missing_summary": nodes_missing_summary,
        "nodes_missing": nodes_missing,
        "unanchored": unanchored,
        "dangling": dangling,
    }


def _summary(result: dict[str, object]) -> str:
    """生成一行人类可读摘要."""
    return (
        f"图谱锚点: state={result['state_anchored']}/{result['state_edges']}, "
        f"flow={result['flow_anchored']}/{result['flow_edges']}, "
        f"decision_table={result['decision_targeted']}/{result['decision_tables']}, "
        f"nodes={result['nodes_tables']}, dangling={len(result['dangling'])}"
    )


def _failed(result: dict[str, object]) -> bool:
    """判定门禁是否失败: 未锚定边、未定向决策表或悬空引用."""
    return (
        result["state_anchored"] != result["state_edges"]
        or result["flow_anchored"] != result["flow_edges"]
        or result["decision_targeted"] != result["decision_tables"]
        or bool(result["dangling"])
    )


def main(argv: list[str] | None = None) -> int:
    """`CLI` 入口."""
    parser = argparse.ArgumentParser(description="检查 llmanspec 图谱锚点覆盖与悬空引用.")
    parser.add_argument("--check", action="store_true", help="执行门禁检查(默认行为)")
    parser.add_argument("--quiet", action="store_true", help="通过时抑制摘要")
    parser.add_argument("--json", action="store_true", help="输出结构化 JSON")
    parser.add_argument("--root", default=str(_REPO_ROOT), help="仓库根目录")
    args = parser.parse_args(argv)

    result = _check(Path(args.root).resolve())
    failed = _failed(result)
    if args.json:
        print(json.dumps({"ok": not failed, **result}, ensure_ascii=False, indent=2))
        return 1 if failed else 0

    for item in result["unanchored"]:
        print(f"[未锚定] {item['file']}:{item['line']} 标签 @{item['tag']} 行 {item['row']}")
    for item in result["nodes_missing"]:
        print(f"[节点告警] {item['file']}:{item['line']} 节点 {item['node']} 缺少人类说明")
    for item in result["dangling"]:
        print(f"[悬空] {item['file']}:{item['line']} 引用 {item['req']}")
    if failed or not args.quiet:
        print(_summary(result))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
