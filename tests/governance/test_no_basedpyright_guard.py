import importlib.util
import sys
from pathlib import Path

from tests.support.pathing import repo_root as _repo_root


def _load_script_module():
    repo_root = _repo_root()
    script_path = repo_root / "scripts" / "check-no-basedpyright.py"
    module_name = "check_no_basedpyright_for_tests"
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_scan_flags_dependency_in_build_surface(tmp_path) -> None:
    module = _load_script_module()

    _write_file(tmp_path / "pyproject.toml", '[dependency-groups]\ndev = ["basedpyright"]\n')
    _write_file(tmp_path / "src/scalim/mod.py", "x = 1  # basedpyright: ignore\n")

    hits = module._scan(tmp_path)

    assert [path.relative_to(tmp_path).as_posix() for path, _, _ in hits] == [
        "pyproject.toml",
        "src/scalim/mod.py",
    ]
    assert hits[0][1] == 2
    assert hits[1][1] == 1


def test_scan_ignores_docs_and_editor_recommendations(tmp_path) -> None:
    module = _load_script_module()

    _write_file(tmp_path / "docs/doc/dev/type-checking.md", "历史: 从 basedpyright 迁移到 ty\n")
    _write_file(tmp_path / "extras/vscode-scalim/scalim-dev.code-workspace", '"unwantedRecommendations": ["detachhead.basedpyright"]\n')
    _write_file(tmp_path / "justfile", "check-no-basedpyright:\n    uv run python scripts/check-no-basedpyright.py\n")

    assert module._scan(tmp_path) == []


def test_main_passes_when_build_surface_is_clean(tmp_path, capsys) -> None:
    module = _load_script_module()

    _write_file(tmp_path / "pyproject.toml", '[dependency-groups]\ndev = ["ty>=1.2.0"]\n')

    assert module.main(["--root", str(tmp_path)]) == 0
    assert "检查通过" in capsys.readouterr().out


def test_main_reports_violation_location_and_fails(tmp_path, capsys) -> None:
    module = _load_script_module()

    _write_file(tmp_path / "justfile", "type-check:\n    uv run basedpyright src/scalim\n")

    assert module.main(["--root", str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert "justfile:2" in captured.err
    assert "type-checking.md" in captured.err
