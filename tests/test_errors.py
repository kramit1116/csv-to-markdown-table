"""AC-8: runtime errors exit 1 without output; usage errors exit 2."""

import pytest

import csvmd

SENTINEL = b"sentinel: must survive a failed run\n"
VALID = b"a,b\n1,2\n"


def assert_runtime_error(result, *needles: str) -> str:
    assert result.returncode == 1, result.stderr
    assert result.stdout == b""
    stderr = result.stderr.decode("utf-8")
    assert "csvmd: error:" in stderr
    for needle in needles:
        assert needle in stderr, (needle, stderr)
    return stderr


def assert_usage_error(result) -> str:
    assert result.returncode == 2, result.stderr
    assert result.stdout == b""
    stderr = result.stderr.decode("utf-8")
    assert "csvmd: error:" in stderr
    return stderr


# Bad inputs as (input bytes, required message fragments).
BAD_INPUTS = {
    "zero-bytes": (b"", ["empty"]),
    "bom-only": (b"\xef\xbb\xbf", ["empty"]),
    "lf-only": (b"\n\n", ["empty"]),
    "crlf-only": (b"\r\n", ["empty"]),
    "invalid-utf8": (b"a,b\n\xff\xfe,c\n", ["UTF-8"]),
    "char-after-quote": (b'a,b\n"c"d,e\n', ["CSV", "line 2"]),
    "unterminated-quote": (b'a,b\n"c,d\n', ["CSV", "line"]),
}


@pytest.mark.parametrize("data,needles", BAD_INPUTS.values(), ids=BAD_INPUTS.keys())
def test_bad_input_from_file(run_cli, write_bytes, tmp_path, data, needles):
    path = write_bytes(tmp_path, "in.csv", data)
    assert_runtime_error(run_cli(path), *needles)


@pytest.mark.parametrize("data,needles", BAD_INPUTS.values(), ids=BAD_INPUTS.keys())
def test_bad_input_from_stdin(run_cli, data, needles):
    assert_runtime_error(run_cli(stdin=data), *needles)
    assert_runtime_error(run_cli("-", stdin=data), *needles)


def test_invalid_utf8_after_bom_reports_utf8(run_cli):
    assert_runtime_error(run_cli(stdin=b"\xef\xbb\xbfa,b\n\xc3(\n"), "UTF-8")


def test_missing_input_file_reports_path(run_cli, tmp_path):
    missing = tmp_path / "does-not-exist.csv"
    assert_runtime_error(run_cli(missing), str(missing))


def test_directory_as_input_reports_path(run_cli, tmp_path):
    directory = tmp_path / "a-directory"
    directory.mkdir()
    assert_runtime_error(run_cli(directory), str(directory))


def test_output_into_missing_directory_reports_path(run_cli, write_bytes, tmp_path):
    src = write_bytes(tmp_path, "in.csv", VALID)
    out = tmp_path / "no-such-dir" / "out.md"
    assert_runtime_error(run_cli(src, "-o", out), str(out))
    assert not out.parent.exists()


def test_output_onto_existing_directory_fails_cleanly(run_cli, write_bytes, tmp_path):
    src = write_bytes(tmp_path, "in.csv", VALID)
    out_dir = tmp_path / "outdir"
    out_dir.mkdir()
    before = sorted(p.name for p in tmp_path.iterdir())
    assert_runtime_error(run_cli(src, "-o", out_dir), str(out_dir))
    assert out_dir.is_dir()
    assert list(out_dir.iterdir()) == []
    # No temporary file is left behind next to the target.
    assert sorted(p.name for p in tmp_path.iterdir()) == before


def _failing_input_args(case: str, tmp_path):
    """Return (args, stdin) that make the CLI fail with an input error."""
    if case == "missing-file":
        return [tmp_path / "missing.csv"], b""
    if case == "directory":
        d = tmp_path / "input-dir"
        d.mkdir()
        return [d], b""
    data, _ = BAD_INPUTS[case]
    return ["-"], data


OUTPUT_SAFETY_CASES = ["missing-file", "directory", *BAD_INPUTS]


@pytest.mark.parametrize("case", OUTPUT_SAFETY_CASES)
def test_failed_run_leaves_existing_output_unchanged(run_cli, tmp_path, case):
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    out = out_dir / "existing.md"
    out.write_bytes(SENTINEL)
    args, stdin = _failing_input_args(case, tmp_path)
    assert_runtime_error(run_cli(*args, "-o", out, stdin=stdin))
    assert out.read_bytes() == SENTINEL
    assert [p.name for p in out_dir.iterdir()] == ["existing.md"]


@pytest.mark.parametrize("case", OUTPUT_SAFETY_CASES)
def test_failed_run_does_not_create_output(run_cli, tmp_path, case):
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    out = out_dir / "new.md"
    args, stdin = _failing_input_args(case, tmp_path)
    assert_runtime_error(run_cli(*args, "--output", out, stdin=stdin))
    assert not out.exists()
    assert list(out_dir.iterdir()) == []


@pytest.mark.parametrize("bad", ["", "ab", '"', "\r", "\n", ",,", "tabs"])
def test_invalid_delimiter_is_usage_error(run_cli, bad):
    stderr = assert_usage_error(run_cli("-d", bad, stdin=VALID))
    # Distinguish from "unrecognized arguments": the delimiter itself was rejected.
    assert "delimiter" in stderr


def test_invalid_delimiter_does_not_touch_output(run_cli, tmp_path):
    out = tmp_path / "existing.md"
    out.write_bytes(SENTINEL)
    assert_usage_error(run_cli("-d", "ab", "-o", out, stdin=VALID))
    assert out.read_bytes() == SENTINEL


def test_unknown_option_is_usage_error(run_cli):
    assert_usage_error(run_cli("--bogus", stdin=VALID))


def test_two_positional_inputs_is_usage_error(run_cli, write_bytes, tmp_path):
    a = write_bytes(tmp_path, "a.csv", VALID)
    b = write_bytes(tmp_path, "b.csv", VALID)
    assert_usage_error(run_cli(a, b))


def test_output_option_requires_a_value(run_cli):
    assert_usage_error(run_cli("-o", stdin=VALID))


@pytest.mark.parametrize("text", ["", "\n\n", "\r\n", "﻿"])
def test_api_empty_input_raises(text):
    with pytest.raises(csvmd.CsvmdError, match="empty"):
        csvmd.convert(text)


@pytest.mark.parametrize(
    "text,line",
    [('a\n"b', "line 2"), ('a,b\n"c"d,e\n', "line 2"), ('"x"y\n', "line 1")],
)
def test_api_malformed_csv_raises(text, line):
    with pytest.raises(csvmd.CsvmdError) as info:
        csvmd.convert(text)
    message = str(info.value)
    assert "CSV" in message
    assert line in message


def test_csvmd_error_is_an_exception_subclass():
    assert issubclass(csvmd.CsvmdError, Exception)
