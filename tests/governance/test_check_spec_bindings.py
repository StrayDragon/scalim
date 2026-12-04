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


def _run(root: Path) -> subprocess.CompletedProcess[str]:
    """以子进程方式执行脚本."""
    return subprocess.run(
        [sys.executable, str(_SCRIPT), "--root", str(root)],
        capture_output=True,
        text=True,
        check=False,
    )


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
