"""治理: `check-spec-graph-anchors` 门禁脚本的最小行为契约."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _REPO_ROOT / "scripts" / "check-spec-graph-anchors.py"

_HEADER = "# language: zh-CN\n功能: demo\n"


def _write_spec(root: Path, text: str) -> None:
    """写入最小的 llmanspec 规格文件."""
    specs = root / "llmanspec" / "specs"
    specs.mkdir(parents=True)
    (specs / "demo.feature").write_text(text, encoding="utf-8")


def _run(root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    """以子进程方式执行脚本."""
    return subprocess.run(
        [sys.executable, str(_SCRIPT), "--root", str(root), *extra],
        capture_output=True,
        text=True,
        check=False,
    )


def _flow_rule(req: str, condition: str) -> str:
    """生成一个带 `@flow` 大纲的规则块."""
    return (
        f"  {req}\n  规则: 演示流程\n"
        "    @flow\n    场景大纲: 流程\n      例子:\n"
        "        | 当前步骤 | 分支 | 下一步 | 条件 |\n"
        f"        | [开始] | 入口 | 结束 | {condition} |\n"
    )


def test_anchored_flow_passes(tmp_path: Path) -> None:
    _write_spec(tmp_path, _HEADER + _flow_rule("@req:r1", "@req:r1"))
    result = _run(tmp_path)
    assert result.returncode == 0
    assert "flow=1/1" in result.stdout


def test_unanchored_flow_fails(tmp_path: Path) -> None:
    _write_spec(tmp_path, _HEADER + _flow_rule("@req:r1", "-"))
    result = _run(tmp_path)
    assert result.returncode == 1
    assert "[未锚定]" in result.stdout


def test_dangling_req_fails(tmp_path: Path) -> None:
    _write_spec(tmp_path, _HEADER + _flow_rule("@req:r1", "@req:r999"))
    result = _run(tmp_path)
    assert result.returncode == 1
    assert "[悬空]" in result.stdout


def test_decision_table_without_req_fails(tmp_path: Path) -> None:
    text = (
        _HEADER
        + _flow_rule("@req:r1", "@req:r1")
        + "  规则: 无 req 规则\n"
        + "    @decision_table\n    场景大纲: 决策\n      例子:\n"
        + "        | 条件A | 条件B | 结论 |\n"
        + "        | 1 | 1 | A |\n"
        + "        | 1 | 0 | B |\n"
    )
    _write_spec(tmp_path, text)
    result = _run(tmp_path)
    assert result.returncode == 1
    assert "decision_table=0/1" in result.stdout


def test_nodes_missing_summary_warns_only(tmp_path: Path) -> None:
    text = (
        _HEADER
        + _flow_rule("@req:r1", "@req:r1")
        + "    @nodes\n    场景大纲: 节点属性\n      例子:\n"
        + "        | 节点 | 类型 |\n"
        + "        | [开始] | 能力层 |\n"
    )
    _write_spec(tmp_path, text)
    result = _run(tmp_path)
    assert result.returncode == 0
    assert "[节点告警]" in result.stdout
