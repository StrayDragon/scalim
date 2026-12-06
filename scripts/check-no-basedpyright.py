#!/usr/bin/env python3
"""门禁: 禁止 `basedpyright` 重新进入构建 / 门禁 / 源码面.

背景: 仓库类型检查已单轨收敛到 `ty`(策略见 `docs/doc/dev/type-checking.md`).
本门禁防止以下回归:

- 把 `basedpyright` 加回 `dev` 依赖或 `uv.lock`;
- 恢复 `[tool.basedpyright]` 配置块, 或 `just` 里的深检门禁;
- 在源码/脚本中重新引入 `# pyright:` 抑制或工具引用.

扫描面刻意限定为"可执行 / 可构建"表面(配置、锁文件、`justfile`、`CI`、脚本、源码).
文档、`_INTERVIEW`、编辑器 `unwantedRecommendations` 允许保留历史/提示性提及,
故不纳入本门禁.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

# 扫描面: 只覆盖构建与门禁真正生效的文件.
SCAN_GLOBS: Tuple[str, ...] = (
    "pyproject.toml",
    "uv.lock",
    "justfile",
    "packages/*/pyproject.toml",
    "packages/**/pyproject.toml",
    ".github/**/*.yml",
    ".github/**/*.yaml",
    "scripts/*.py",
    "src/**/*.py",
    "packages/**/src/**/*.py",
)

FORBIDDEN = "based" + "pyright"
GUARD_IDENTIFIER = "check-no-" + FORBIDDEN


def _line_has_forbidden(line: str) -> bool:
    """判断一行是否真的引入了旧类型检查器.

    本门禁自身的标识(`check-no-basedpyright` 配方名 / 脚本名)会被排除,
    否则 `justfile` 里的门禁接线会自我命中.
    """
    return FORBIDDEN in line.lower().replace(GUARD_IDENTIFIER, "")


def _parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="门禁: 禁止 `basedpyright` 重新进入构建/门禁/源码面")
    parser.add_argument("--root", default=None, help="仓库根目录(默认按脚本位置推断)")
    parser.add_argument("--quiet", action="store_true", help="通过时静默 stdout; 失败仍走 stderr")
    return parser.parse_args(list(argv) if argv is not None else None)


def _iter_scan_files(repo_root: Path) -> List[Path]:
    files: set[Path] = set()
    for pattern in SCAN_GLOBS:
        for path in repo_root.glob(pattern):
            if path.is_file():
                files.add(path.resolve())
    self_path = Path(__file__).resolve()
    return sorted(path for path in files if path != self_path)


def _scan(repo_root: Path) -> List[Tuple[Path, int, str]]:
    hits: List[Tuple[Path, int, str]] = []
    for path in _iter_scan_files(repo_root):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if FORBIDDEN not in text.lower():
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            if _line_has_forbidden(line):
                hits.append((path, lineno, line.strip()))
    return hits


def _format_hits(repo_root: Path, hits: Sequence[Tuple[Path, int, str]]) -> List[str]:
    lines: List[str] = []
    for path, lineno, line in hits:
        lines.append("{}:{}: {}".format(path.relative_to(repo_root).as_posix(), lineno, line))
    return lines


def main(argv: Iterable[str] | None = None) -> int:
    args = _parse_args(argv)
    repo_root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]

    hits = _scan(repo_root)
    if not hits:
        if not args.quiet:
            print("检查通过: 构建/门禁/源码面未发现 `basedpyright` 残留")
        return 0

    print("[错误] 构建/门禁/源码面发现 `basedpyright` 残留(类型检查已单轨收敛到 `ty`):", file=sys.stderr)
    for item in _format_hits(repo_root, hits):
        print("  - {}".format(item), file=sys.stderr)
    print(
        "[提示] 见 `docs/doc/dev/type-checking.md`; 编辑器提示请放在 `unwantedRecommendations`, 不要引入依赖或门禁.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
