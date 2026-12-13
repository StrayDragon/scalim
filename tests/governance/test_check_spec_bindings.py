"""治理: `check-spec-bindings` 门禁脚本的最小行为契约."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _REPO_ROOT / "scripts" / "check-spec-bindings.py"

_SPEC_TEXT = (
    "# language: zh-CN\n# purpose: 演示.\n功能: demo\n\n"
    "  @req:r1\n  规则: 演示规则\n\n    场景: 验收示例\n      假如 前置\n      当 动作\n      那么 断言\n"
)


def _write_repo(root: Path, body: str) -> None:
    """写入最小的规格与测试文件."""
    specs = root / "llmanspec" / "specs"
    specs.mkdir(parents=True)
    (specs / "demo.feature").write_text(_SPEC_TEXT, encoding="utf-8")
    tests = root / "tests"
    tests.mkdir(parents=True)
    (tests / "test_demo.py").write_text(body, encoding="utf-8")


def _run(root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    """以子进程方式执行脚本."""
    return subprocess.run(
        [sys.executable, str(_SCRIPT), "--root", str(root), *extra],
        capture_output=True,
        text=True,
        check=False,
    )


def _git(root: Path, *args: str) -> None:
    """在临时仓库执行 git 命令."""
    subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        check=True,
    )


def _init_repo(root: Path) -> None:
    """初始化并提交临时仓库."""
    _git(root, "init")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "test")
    _git(root, "add", "-A")
    _git(root, "commit", "-m", "init")


def test_clean_reference_passes(tmp_path: Path) -> None:
    _write_repo(tmp_path, '"""对应 specs: `demo` r1"""\n')
    result = _run(tmp_path)
    assert result.returncode == 0
    assert "0 悬空" in result.stdout


def test_missing_req_fails(tmp_path: Path) -> None:
    missing = "r" + "999"
    body = '"""' + missing + ": 悬空引用" + '"""\n'
    _write_repo(tmp_path, body)
    result = _run(tmp_path)
    assert result.returncode == 1
    assert f"需求 {missing} 不存在" in result.stdout


def test_missing_capability_fails(tmp_path: Path) -> None:
    body = '"""对应 specs: `demo-' + 'missing` r1"""\n'
    _write_repo(tmp_path, body)
    result = _run(tmp_path)
    assert result.returncode == 1
    assert "demo-missing" in result.stdout


def test_anchor_scene_resolves(tmp_path: Path) -> None:
    _write_repo(tmp_path, '"""@llmanspec:req:r1#验收示例"""\n')
    result = _run(tmp_path)
    assert result.returncode == 0


def test_anchor_unknown_scene_fails(tmp_path: Path) -> None:
    body = '"""@llmanspec:req:r1#' + "不存在" + '"""\n'
    _write_repo(tmp_path, body)
    result = _run(tmp_path)
    assert result.returncode == 1
    assert "不存在" in result.stdout


def test_bracket_reference_detected(tmp_path: Path) -> None:
    _write_repo(tmp_path, 'assert "[r1]" in message\n')
    result = _run(tmp_path)
    assert result.returncode == 0


def test_data_values_ignored(tmp_path: Path) -> None:
    body = 'run_id = "r999"\nrelations = {"r999": {"id": "r999"}}\n'
    _write_repo(tmp_path, body)
    result = _run(tmp_path)
    assert result.returncode == 0
    assert "0 悬空" in result.stdout


def test_prose_reference_detected(tmp_path: Path) -> None:
    _write_repo(tmp_path, '"""见 r1 契约."""\n')
    result = _run(tmp_path)
    assert result.returncode == 0


def test_incremental_requires_anchor(tmp_path: Path) -> None:
    _write_repo(tmp_path, '"""对应 specs: `demo` r1"""\n')
    _init_repo(tmp_path)
    specs = tmp_path / "llmanspec" / "specs" / "demo.feature"
    specs.write_text(_SPEC_TEXT + "\n  @req:r2\n  规则: 新规则\n", encoding="utf-8")
    result = _run(tmp_path, "--require-new-anchors", "--base", "HEAD")
    assert result.returncode == 1
    assert "r2" in result.stdout


def test_incremental_passes_with_anchor(tmp_path: Path) -> None:
    _write_repo(tmp_path, '"""对应 specs: `demo` r1"""\n')
    _init_repo(tmp_path)
    specs = tmp_path / "llmanspec" / "specs" / "demo.feature"
    specs.write_text(_SPEC_TEXT + "\n  @req:r2\n  规则: 新规则\n", encoding="utf-8")
    test_file = tmp_path / "tests" / "test_demo.py"
    anchor = "@" + "llmanspec:req:r2"
    test_file.write_text('"""' + anchor + '"""\n', encoding="utf-8")
    result = _run(tmp_path, "--require-new-anchors", "--base", "HEAD")
    assert result.returncode == 0


_GRAPH_TABLE_TEXT = (
    "\n    @flow\n    场景大纲: 流程\n      例子:\n"
    "        | 当前步骤 | 分支 | 下一步 | 条件 |\n"
    "        | [开始] | 入口 | 结束 | @req:r1 |\n"
)


def test_graph_table_refs_do_not_count_as_new_reqs(tmp_path: Path) -> None:
    _write_repo(tmp_path, '"""对应 specs: `demo` r1"""\n')
    _init_repo(tmp_path)
    specs = tmp_path / "llmanspec" / "specs" / "demo.feature"
    specs.write_text(_SPEC_TEXT + _GRAPH_TABLE_TEXT, encoding="utf-8")
    result = _run(tmp_path, "--require-new-anchors", "--base", "HEAD")
    assert result.returncode == 0
    assert "新增 0 需求" in result.stdout
