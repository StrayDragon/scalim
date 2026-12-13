# ruff: noqa: T201
"""检查 `llmanspec` 术语旧词是否已清扫.

`@llmanspec:req:r1118`

旧词短语以本脚本为清扫 SSOT; 仓库正文中的旧词 `MUST` 为 0, 否则门禁失败.
`llmanspec/glossary/`(术语别名允许保留旧词)与历史归档目录不参与清扫.

用法:
    `uv run python scripts/check-glossary-sweep.py`
    `uv run python scripts/check-glossary-sweep.py --json`
    `uv run python scripts/check-glossary-sweep.py --quiet`

输出合约:
- 通过时打印一行摘要; `--quiet` 抑制该摘要.
- 失败时打印 `[旧词]` 明细与摘要, 退出码 1.
- `--json` 输出结构化结果.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SCAN_DIRS = ("llmanspec", "docs", "agentdev", "scripts", "src", "tests", "frontend", "notebooks", "packages")
_SCAN_FILES = ("AGENTS.md", "README.md", "CLAUDE.md", "justfile")
_SUFFIXES = frozenset({".md", ".feature", ".py", ".ts", ".tsx", ".json", ".yaml", ".yml"})
_SKIP_DIRS = frozenset({".git", ".venv", ".tmp", "node_modules", "__pycache__", "changes_deferred", "notplan", "futures"})
_SKIP_FILES = frozenset({"scripts/check-glossary-sweep.py"})
_SKIP_PREFIXES = ("llmanspec/glossary/",)

# 旧词短语清单为清扫 SSOT; 仅匹配完整短语, 不误伤 `规范化` / `命名规范` 等合法用法.
_OLD_PHRASES = (
    "规范目录",
    "规范本体",
    "能力规范",
    "规范命名",
    "规范 (llmanspec)",
    "站内文档与规范",
    "写在规范",
    "更接近规范",
    "spec.md",
    "以 spec 为准",
)


def _iter_files(root: Path) -> list[Path]:
    """列出参与清扫的文本文件, 跳过归档、生成缓存与检查器自身."""
    paths: list[Path] = []
    for name in _SCAN_FILES:
        path = root / name
        if path.is_file():
            paths.append(path)
    for dirname in _SCAN_DIRS:
        base = root / dirname
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in _SUFFIXES:
                continue
            if any(part in _SKIP_DIRS for part in path.parts):
                continue
            rel = path.relative_to(root).as_posix()
            if rel in _SKIP_FILES or rel.startswith(_SKIP_PREFIXES):
                continue
            paths.append(path)
    return sorted(set(paths))


def _check(root: Path) -> dict[str, object]:
    """扫描旧词短语并返回结构化命中结果."""
    hits: list[dict[str, object]] = []
    for path in _iter_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for lineno, line in enumerate(lines, start=1):
            for phrase in _OLD_PHRASES:
                if phrase in line:
                    hits.append({"file": rel, "line": lineno, "phrase": phrase})
    return {"hits": hits, "count": len(hits)}


def _summary(result: dict[str, object]) -> str:
    """生成一行人类可读摘要."""
    return f"术语清扫: {result['count']} 命中 (llmanspec/glossary/ 与历史归档除外)"


def main(argv: list[str] | None = None) -> int:
    """`CLI` 入口."""
    parser = argparse.ArgumentParser(description="检查 llmanspec 术语旧词是否已清扫.")
    parser.add_argument("--check", action="store_true", help="执行门禁检查(默认行为)")
    parser.add_argument("--quiet", action="store_true", help="通过时抑制摘要")
    parser.add_argument("--json", action="store_true", help="输出结构化 JSON")
    parser.add_argument("--root", default=str(_REPO_ROOT), help="仓库根目录")
    args = parser.parse_args(argv)

    result = _check(Path(args.root).resolve())
    failed = bool(result["hits"])
    if args.json:
        print(json.dumps({"ok": not failed, **result}, ensure_ascii=False, indent=2))
        return 1 if failed else 0

    for item in result["hits"]:
        print(f"[旧词] {item['file']}:{item['line']} {item['phrase']}")
    if failed or not args.quiet:
        print(_summary(result))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
