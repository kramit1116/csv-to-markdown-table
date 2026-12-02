"""AC-10: the runtime package imports only the standard library and declares no dependencies."""

import ast
import subprocess
import sys
import tomllib

from conftest import REPO_ROOT

PACKAGE_DIR = REPO_ROOT / "csvmd"


def _package_sources():
    sources = sorted(PACKAGE_DIR.glob("*.py"))
    assert sources, "no csvmd/*.py files found"
    return sources


def _imported_top_level_modules(path):
    """Yield (top-level module name, line) for every absolute import in ``path``."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".")[0], node.lineno
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0:
                yield node.module.split(".")[0], node.lineno


def test_package_has_the_expected_modules():
    names = {p.name for p in _package_sources()}
    assert {"__init__.py", "__main__.py", "cli.py", "core.py"} <= names


def test_package_imports_only_stdlib_modules():
    offenders = []
    for path in _package_sources():
        for module, line in _imported_top_level_modules(path):
            if module != "csvmd" and module not in sys.stdlib_module_names:
                offenders.append(f"{path.name}:{line}: {module}")
    assert offenders == []


def test_import_scanner_detects_non_stdlib_imports(tmp_path):
    probe = tmp_path / "probe.py"
    probe.write_text(
        "import os\nimport requests.adapters\nfrom yaml import safe_load\nfrom . import x\n",
        encoding="utf-8",
    )
    found = [m for m, _ in _imported_top_level_modules(probe)]
    assert found == ["os", "requests", "yaml"]
    assert [m for m in found if m not in sys.stdlib_module_names] == ["requests", "yaml"]


def test_package_uses_no_dynamic_imports():
    for path in _package_sources():
        source = path.read_text(encoding="utf-8")
        assert "__import__" not in source, path.name
        assert "importlib" not in source, path.name


def test_pyproject_declares_no_runtime_dependencies():
    with open(REPO_ROOT / "pyproject.toml", "rb") as handle:
        project = tomllib.load(handle)["project"]
    assert project.get("dependencies", []) == []
    assert project.get("optional-dependencies", {}) == {}


def test_runs_without_user_site_packages():
    result = subprocess.run(
        [sys.executable, "-s", "-m", "csvmd", "examples/sample.csv"],
        cwd=REPO_ROOT,
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    assert result.stdout == (REPO_ROOT / "examples" / "sample.md").read_bytes()
