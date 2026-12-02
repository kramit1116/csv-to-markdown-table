"""AC-3: -o/--output writes the table to a file with the same bytes as stdout."""

import os

import pytest

from conftest import REPO_ROOT

SAMPLE_CSV = REPO_ROOT / "examples" / "sample.csv"
SAMPLE_MD = REPO_ROOT / "examples" / "sample.md"


@pytest.mark.parametrize("flag", ["-o", "--output"])
def test_output_file_matches_stdout_bytes(run_cli, tmp_path, flag):
    to_stdout = run_cli(SAMPLE_CSV)
    assert to_stdout.returncode == 0
    assert to_stdout.stdout == SAMPLE_MD.read_bytes()

    out = tmp_path / "out.md"
    result = run_cli(SAMPLE_CSV, flag, out)
    assert result.returncode == 0, result.stderr
    assert result.stdout == b""
    assert result.stderr == b""
    assert out.read_bytes() == to_stdout.stdout


def test_option_may_precede_input(run_cli, tmp_path):
    out = tmp_path / "out.md"
    result = run_cli("-o", out, SAMPLE_CSV)
    assert result.returncode == 0, result.stderr
    assert result.stdout == b""
    assert out.read_bytes() == SAMPLE_MD.read_bytes()


def test_existing_output_is_replaced_completely(run_cli, tmp_path):
    out = tmp_path / "out.md"
    out.write_bytes(b"old content that is much longer than the new table\n" * 50)
    result = run_cli("-", "-o", out, stdin=b"a,b\n1,2\n")
    assert result.returncode == 0, result.stderr
    assert result.stdout == b""
    assert out.read_bytes() == b"| a | b |\n| --- | --- |\n| 1 | 2 |\n"


def test_stdin_dash_with_output(run_cli, tmp_path):
    out = tmp_path / "from-stdin.md"
    result = run_cli("-", "-o", out, stdin=SAMPLE_CSV.read_bytes())
    assert result.returncode == 0, result.stderr
    assert result.stdout == b""
    assert out.read_bytes() == SAMPLE_MD.read_bytes()


def test_omitted_input_with_output_reads_stdin(run_cli, tmp_path):
    out = tmp_path / "from-stdin.md"
    result = run_cli("--output", out, stdin=SAMPLE_CSV.read_bytes())
    assert result.returncode == 0, result.stderr
    assert out.read_bytes() == SAMPLE_MD.read_bytes()


def test_no_temporary_files_left_after_success(run_cli, tmp_path):
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    out = out_dir / "table.md"
    result = run_cli(SAMPLE_CSV, "-o", out)
    assert result.returncode == 0, result.stderr
    assert [p.name for p in out_dir.iterdir()] == ["table.md"]


def test_relative_output_path_is_resolved_against_cwd(run_cli, tmp_path):
    # The CLI runs with cwd=REPO_ROOT, so a bare relative name lands there.
    # Use a path relative to the repo root that points into tmp_path instead.
    rel = os.path.relpath(tmp_path / "rel.md", REPO_ROOT)
    result = run_cli(SAMPLE_CSV, "-o", rel)
    assert result.returncode == 0, result.stderr
    assert (tmp_path / "rel.md").read_bytes() == SAMPLE_MD.read_bytes()


def test_output_file_is_readable_by_owner_and_not_private_tempfile_mode(run_cli, tmp_path):
    out = tmp_path / "perm.md"
    result = run_cli(SAMPLE_CSV, "-o", out)
    assert result.returncode == 0, result.stderr
    # A fresh file gets the normal umask-derived mode, not mkstemp's 0o600.
    umask = os.umask(0)
    os.umask(umask)
    assert out.stat().st_mode & 0o777 == 0o666 & ~umask


def test_existing_output_keeps_its_permissions(run_cli, tmp_path):
    out = tmp_path / "keep.md"
    out.write_bytes(b"old\n")
    out.chmod(0o640)
    result = run_cli(SAMPLE_CSV, "-o", out)
    assert result.returncode == 0, result.stderr
    assert out.read_bytes() == SAMPLE_MD.read_bytes()
    assert out.stat().st_mode & 0o777 == 0o640
