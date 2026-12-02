"""Shared fixtures and helpers for the csvmd test suite."""

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _run_cli(*args, stdin: bytes = b"", env: dict | None = None) -> subprocess.CompletedProcess:
    """Run ``python -m csvmd`` from the repository root with byte I/O."""
    return subprocess.run(
        [sys.executable, "-m", "csvmd", *[str(a) for a in args]],
        cwd=REPO_ROOT,
        input=stdin,
        capture_output=True,
        env=env,
        timeout=120,
    )


def _write_bytes(tmp_path: Path, name: str, data: bytes) -> Path:
    path = tmp_path / name
    path.write_bytes(data)
    return path


@pytest.fixture
def run_cli():
    return _run_cli


@pytest.fixture
def write_bytes():
    return _write_bytes


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT
