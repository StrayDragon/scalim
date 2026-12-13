"""治理: `check-glossary-sweep` 门禁脚本的最小行为契约."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SCRIPT = _REPO_ROOT / "scripts" / "check-glossary-sweep.py"
_OLD_PHRASE = "规范" + "目录"


def _write(root: Path, rel: str, text: str) -> None:
    """写入相对路径文本文件."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _run(root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    """以子进程方式执行脚本."""
    return subprocess.run(
        [sys.executable, str(_SCRIPT), "--root", str(root), *extra],
        capture_output=True,
        text=True,
        check=False,
    )


def test_old_phrase_fails(tmp_path: Path) -> None:
    _write(tmp_path, "docs/bad.md", f"{_OLD_PHRASE}: llmanspec/specs/\n")
    result = _run(tmp_path)
    assert result.returncode == 1
    assert "[旧词]" in result.stdout


def test_glossary_aliases_are_excluded(tmp_path: Path) -> None:
    alias = "[[" + _OLD_PHRASE + "]]"
    _write(tmp_path, "llmanspec/glossary/sdd.yaml", f'aliases:\n  - "{alias}"\n')
    _write(tmp_path, "docs/good.md", "规格目录: llmanspec/specs/\n")
    result = _run(tmp_path)
    assert result.returncode == 0
    assert "0 命中" in result.stdout


def test_archive_dirs_are_excluded(tmp_path: Path) -> None:
    _write(tmp_path, "llmanspec/changes_deferred/old.md", f"{_OLD_PHRASE}: llmanspec/specs/\n")
    result = _run(tmp_path)
    assert result.returncode == 0
    assert "0 命中" in result.stdout
