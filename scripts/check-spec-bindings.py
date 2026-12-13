# ruff: noqa: T201
"""检查测试与源码中的规格绑定引用是否悬空.

`@llmanspec:req:r1115`

设计目标:
- 以 `llmanspec/specs/*.feature` 为唯一事实来源,构建 `capability`、需求编号(`@req:rN`)与场景名的索引.
- 扫描 `tests/`、`src/`、`scripts/` 的注释、文档字符串与字符串字面量,识别以下引用:
  1. 需求锚点 `@llmanspec:req:rN` 或 `@llmanspec:req:rN#<场景名>`;
  2. `对应 specs:` 说明行中的 `capability` 与需求编号;
  3. 反引号包裹的需求编号 `` `rN` ``;
  4. 断言消息中的方括号编号 `[rN]`;
  5. 以需求编号开头的三引号文档字符串(例如 `rN:` / `rN/rM:`);
  6. 变更/需求配对 `cN / rN`;
  7. 中文散文中的裸需求编号(例如 `见 r694 契约`).
- 数据值(例如 `run_id="r1"`、关系键 `"r1"`、`r1: &r1`、`id: r1`)不视为规格引用.
- 任何无法解析到现存 `capability`、需求或场景的引用都视为悬空,命令以退出码 1 失败.

用法:
    `uv run python scripts/check-spec-bindings.py`
    `uv run python scripts/check-spec-bindings.py --list`
    `uv run python scripts/check-spec-bindings.py --quiet`
    `uv run python scripts/check-spec-bindings.py --json`
    `uv run python scripts/check-spec-bindings.py --report-unbound`
    `uv run python scripts/check-spec-bindings.py --require-new-anchors --base HEAD`
    `uv run python scripts/check-spec-bindings.py --root <仓库根>`

输出合约:
- 无悬空时打印一行摘要; `--quiet` 抑制该摘要.
- 有悬空时始终打印 `[悬空]` 明细与摘要.
- `--list` 打印全部已识别引用(审计用).
- `--report-unbound` 打印未绑定到测试引用的需求(告警, 退出码恒为 0).
- `--require-new-anchors` 要求基线以来新增的需求至少有一个锚点(失败退出 1).
- `--json` 输出结构化结果.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import subprocess
import sys
import tokenize
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_SCAN_DIRS = ("tests", "src", "scripts")
_SKIP_DIRS = frozenset({"llmanspec", ".tmp", "__pycache__", ".venv", "node_modules", ".git"})

_REQ_TAG_LINE_RE = re.compile(r"^@req:(r\d+)(?:\s+@[A-Za-z_][\w-]*)*$")
_SCENARIO_RE = re.compile(r"^\s*(?:场景|Scenario)(?:大纲|Outline)?\s*:\s*(.+?)\s*$")
_ANCHOR_RE = re.compile(r"@llmanspec:req:(r\d+)(?:#(?:\"([^\"]+)\"|(\S+)))?")
_SPECS_LINE_RE = re.compile(r"对应\s*specs?\s*:\s*(.*)")
_REQ_TOKEN_RE = re.compile(r"\br\d+\b")
_BACKTICK_REQ_RE = re.compile(r"`(r\d+)`")
_BRACKET_REQ_RE = re.compile(r"\[(r\d+)\]")
_DOCSTRING_LEADING_RE = re.compile(r"^(r\d+(?:\s*/\s*r\d+)*)\s*:")
_CHANGE_REQ_RE = re.compile(r"c\d+\s*/\s*(r\d+)")
_CAP_TOKEN_RE = re.compile(r"`([a-z][a-z0-9]*(?:-[a-z0-9]+)+)`")
_CAP_PREFIX_RE = re.compile(
    r"^(?:yaml-dsl|yaml|ir|planning|execution|output|hooks|observability|events|workflow|runtime|cli|tools|testing|quality|governance|vendor)-"
)
_CJK_RE = re.compile(r"[\u4e00-\u9fff]")
_DATA_CONTEXT_RE = re.compile(r"(?:\bid|\brun_id|\bruns|\brelations?|\brelation)\s*[:=]\s*[\"\']?r\d+|&\s*r\d+|\*\s*r\d+")
_QUOTES = "\"'"


@dataclass(frozen=True)
class SpecIndex:
    """规格索引: `capability` -> 需求集合, 需求 -> `capability` 集合, 需求 -> 场景集合."""

    caps: dict[str, frozenset[str]]
    req_to_caps: dict[str, frozenset[str]]
    req_scenes: dict[str, frozenset[str]]


@dataclass(frozen=True)
class Ref:
    """一条待校验的规格引用."""

    path: Path
    line: int
    kind: str
    value: str
    capability: str | None = None
    scene: str | None = None


def load_spec_index(root: Path) -> SpecIndex:
    """读取 `llmanspec/specs/*.feature`,构建 `capability`、需求与场景索引."""
    specs_dir = root / "llmanspec" / "specs"
    caps: dict[str, set[str]] = {}
    req_to_caps: dict[str, set[str]] = {}
    req_scenes: dict[str, set[str]] = {}
    for path in sorted(specs_dir.glob("*.feature")):
        cap = path.stem
        reqs: set[str] = set()
        scenes: dict[str, set[str]] = {}
        current: str | None = None
        for line in path.read_text(encoding="utf-8").splitlines():
            tag = _REQ_TAG_LINE_RE.match(line.strip())
            if tag:
                current = tag.group(1)
                reqs.add(current)
                scenes.setdefault(current, set())
                continue
            scenario = _SCENARIO_RE.match(line)
            if scenario and current is not None:
                scenes[current].add(scenario.group(1).strip())
        caps[cap] = reqs
        for req in reqs:
            req_to_caps.setdefault(req, set()).add(cap)
        for req, names in scenes.items():
            req_scenes.setdefault(req, set()).update(names)
    return SpecIndex(
        caps={key: frozenset(value) for key, value in caps.items()},
        req_to_caps={key: frozenset(value) for key, value in req_to_caps.items()},
        req_scenes={key: frozenset(value) for key, value in req_scenes.items()},
    )


def capability_exists(index: SpecIndex, token: str) -> bool:
    """判断 `capability` 是否存在; 允许能力名简写前缀(前缀命中任一现存 `capability` 即可)."""
    if token in index.caps:
        return True
    prefix = token + "-"
    return any(cap.startswith(prefix) for cap in index.caps)


def iter_py_files(root: Path) -> list[Path]:
    """列出待扫描的 `Python` 文件(跳过 `llmanspec`、缓存与依赖目录)."""
    files: list[Path] = []
    for rel in _SCAN_DIRS:
        base = root / rel
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.py")):
            parts = path.relative_to(root).parts
            if any(part in _SKIP_DIRS for part in parts):
                continue
            files.append(path)
    return files


def _is_data_value(text: str, start: int, end: int) -> bool:
    """判断裸需求编号是否处在数据值上下文(引号、`id:`、YAML 锚点/别名)."""
    before = text[start - 1] if start > 0 else ""
    after = text[end] if end < len(text) else ""
    if before in _QUOTES or after in _QUOTES:
        return True
    window = text[max(0, start - 40) : min(len(text), end + 40)]
    return _DATA_CONTEXT_RE.search(window) is not None


def _is_prose_value(text: str, start: int) -> bool:
    """判断裸需求编号是否处在中文散文上下文."""
    window = text[max(0, start - 12) : start]
    return _CJK_RE.search(window) is not None or re.search(r"c\d+\s*/\s*$", window) is not None


def extract_refs(path: Path, line: int, text: str, docstring: bool = False) -> list[Ref]:
    """从一段注释或字符串中提取规格引用."""
    refs: list[Ref] = []
    for match in _ANCHOR_RE.finditer(text):
        scene = match.group(2) or match.group(3)
        if scene:
            scene = scene.rstrip("\"'").rstrip(").,;:")
            scene = re.sub(r"\\[nrt]$", "", scene).rstrip("\"'")
        refs.append(Ref(path, line, "anchor", match.group(1), scene=scene))
    for match in _SPECS_LINE_RE.finditer(text):
        rest = match.group(1)
        cap_match = _CAP_TOKEN_RE.search(rest)
        capability = cap_match.group(1) if cap_match else None
        for req in _REQ_TOKEN_RE.findall(rest):
            refs.append(Ref(path, line, "specs-line", req, capability=capability))
    for match in _CAP_TOKEN_RE.finditer(text):
        token = match.group(1)
        if _CAP_PREFIX_RE.match(token):
            refs.append(Ref(path, line, "capability", token))
    for match in _BACKTICK_REQ_RE.finditer(text):
        refs.append(Ref(path, line, "bare", match.group(1)))
    for match in _BRACKET_REQ_RE.finditer(text):
        refs.append(Ref(path, line, "bare", match.group(1)))
    if docstring:
        leading = _DOCSTRING_LEADING_RE.match(text.lstrip().lstrip('"').lstrip("'"))
        if leading:
            for req in _REQ_TOKEN_RE.findall(leading.group(0)):
                refs.append(Ref(path, line, "bare", req))
    for match in _CHANGE_REQ_RE.finditer(text):
        refs.append(Ref(path, line, "bare", match.group(1)))
    for match in _REQ_TOKEN_RE.finditer(text):
        start, end = match.span()
        if _is_data_value(text, start, end):
            continue
        if not docstring and re.match(r"^\s*r\d+\s*:", text.strip()):
            continue
        if _is_prose_value(text, start):
            refs.append(Ref(path, line, "bare", match.group(0)))
    return refs


def scan_python(path: Path) -> list[Ref]:
    """用 `tokenize` 扫描注释与字符串字面量中的规格引用."""
    refs: list[Ref] = []
    try:
        source = path.read_text(encoding="utf-8", errors="ignore")
        tokens = tokenize.generate_tokens(io.StringIO(source).readline)
        for token in tokens:
            if token.type in (tokenize.COMMENT, tokenize.STRING):
                docstring = token.string.startswith('"""') or token.string.startswith("'''")
                refs.extend(extract_refs(path, token.start[0], token.string, docstring=docstring))
            elif token.type == tokenize.NAME:
                match = re.match(r"test_r(\d+)_", token.string)
                if match:
                    refs.append(Ref(path, token.start[0], "bare", f"r{match.group(1)}"))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return refs
    return refs


def dedup_refs(refs: list[Ref]) -> list[Ref]:
    """按 (路径, 行号, 类型, 值, `capability`, 场景) 去重."""
    seen: set[tuple[object, ...]] = set()
    unique: list[Ref] = []
    for ref in refs:
        key = (str(ref.path), ref.line, ref.kind, ref.value, ref.capability, ref.scene)
        if key in seen:
            continue
        seen.add(key)
        unique.append(ref)
    return unique


def validate_refs(root: Path, index: SpecIndex, refs: list[Ref]) -> list[str]:
    """校验引用是否可解析; 返回悬空明细."""
    problems: list[str] = []
    for ref in refs:
        location = f"{ref.path.relative_to(root)}:{ref.line}"
        if ref.kind == "capability":
            if not capability_exists(index, ref.value):
                problems.append(f"{location}: 能力 `{ref.value}` 不存在")
            continue
        if ref.value not in index.req_to_caps:
            problems.append(f"{location}: 需求 {ref.value} 不存在")
            continue
        if ref.kind == "specs-line" and ref.capability:
            if not capability_exists(index, ref.capability):
                problems.append(f"{location}: 能力 `{ref.capability}` 不存在")
                continue
            if ref.value not in index.caps[ref.capability]:
                problems.append(f"{location}: 需求 {ref.value} 不在能力 `{ref.capability}` 内")
        if ref.kind == "anchor" and ref.scene:
            if ref.scene not in index.req_scenes.get(ref.value, frozenset()):
                problems.append(f'{location}: 需求 {ref.value} 下找不到场景 "{ref.scene}"')
    return problems


def added_reqs(root: Path, base: str) -> set[str] | None:
    """用 `git diff` 提取基线以来新增的需求编号; 非 `git` 仓库返回 `None`."""
    result = subprocess.run(
        ["git", "-C", str(root), "diff", "--unified=0", base, "--", "llmanspec/specs"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    added: set[str] = set()
    for line in result.stdout.splitlines():
        if line.startswith("+") and not line.startswith("+++"):
            match = _REQ_TAG_LINE_RE.match(line[1:].strip())
            if match:
                added.add(match.group(1))
    return added


def main(argv: list[str] | None = None) -> int:
    """命令入口."""
    parser = argparse.ArgumentParser(description="检查规格绑定引用是否悬空.")
    parser.add_argument("--check", action="store_true", help="兼容门禁调用的检查模式(默认即检查).")
    parser.add_argument("--list", action="store_true", help="打印全部已识别引用(审计用).")
    parser.add_argument("--quiet", action="store_true", help="无悬空时不打印摘要.")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON.")
    parser.add_argument(
        "--report-unbound",
        action="store_true",
        help="报告未绑定到测试引用的需求(告警, 不影响退出码).",
    )
    parser.add_argument(
        "--require-new-anchors",
        action="store_true",
        help="要求基线以来新增的需求至少有一个锚点.",
    )
    parser.add_argument("--base", default="HEAD", help="增量检查基线(默认 HEAD).")
    parser.add_argument("--root", default=str(_REPO_ROOT), help="仓库根目录(默认: 脚本所在仓库).")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    index = load_spec_index(root)
    files = iter_py_files(root)
    refs: list[Ref] = []
    for path in files:
        refs.extend(scan_python(path))
    refs = dedup_refs(refs)
    problems = validate_refs(root, index, refs)
    if args.list:
        for ref in refs:
            print(f"{ref.path.relative_to(root)}:{ref.line} {ref.kind} {ref.value}")
    if args.report_unbound:
        bound = {ref.value for ref in refs if ref.kind != "capability"}
        all_reqs = set(index.req_to_caps)
        unbound = sorted(all_reqs - bound, key=lambda value: int(value[1:]))
        for req in unbound:
            caps = ", ".join(sorted(index.req_to_caps[req]))
            print(f"[未绑定] {req} ({caps})")
        print(f"规格绑定: {len(all_reqs)} 需求, {len(all_reqs & bound)} 已绑定, {len(unbound)} 未绑定")
        return 0
    if args.require_new_anchors:
        added = added_reqs(root, args.base)
        if added is None:
            print(f"[跳过] 无法读取基线 {args.base} 的差异,跳过增量检查.")
            return 0
        bound = {ref.value for ref in refs if ref.kind != "capability"}
        missing = sorted(added - bound, key=lambda value: int(value[1:]))
        for req in missing:
            print(f"[未绑定] 新增需求 {req} 没有锚点")
        print(f"规格绑定: 新增 {len(added)} 需求, {len(missing)} 未绑定")
        return 1 if missing else 0
    payload = {
        "files": len(files),
        "refs": len(refs),
        "dangling": len(problems),
        "problems": problems,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if problems else 0
    if problems:
        for problem in problems:
            print(f"[悬空] {problem}")
    if not args.quiet or problems:
        print(f"规格绑定: {len(files)} 文件, {len(refs)} 引用, {len(problems)} 悬空")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
