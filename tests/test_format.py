"""AC-1: exact output format, via the CLI and via csvmd.convert."""

import csvmd

from conftest import REPO_ROOT

SAMPLE_CSV = REPO_ROOT / "examples" / "sample.csv"
SAMPLE_MD = REPO_ROOT / "examples" / "sample.md"

EXPECTED_SAMPLE_MD = (
    b"| name | note | qty |  |\n"
    b"| --- | --- | --- | --- |\n"
    b"| Smith, J. | uses a\\|b | 3 |  |\n"
    b"| plain | line1<br>line2 |  |  |\n"
    b"|  | back\\\\\\|slash | 7 | extra |\n"
)


def test_example_files_hold_the_normative_example():
    assert SAMPLE_CSV.read_bytes() == (
        b'name,note,qty\n"Smith, J.","uses a|b",3\nplain,"line1\nline2"\n'
        b',"back\\|slash",7,extra\n'
    )
    assert SAMPLE_MD.read_bytes() == EXPECTED_SAMPLE_MD


def test_cli_converts_sample_exactly(run_cli):
    result = run_cli("examples/sample.csv")
    assert result.returncode == 0
    assert result.stderr == b""
    assert result.stdout == SAMPLE_MD.read_bytes()


def test_convert_api_matches_sample():
    text = SAMPLE_CSV.read_bytes().decode("utf-8")
    assert csvmd.convert(text) == SAMPLE_MD.read_bytes().decode("utf-8")


def test_simple_two_by_two():
    assert csvmd.convert("a,b\n1,2\n") == "| a | b |\n| --- | --- |\n| 1 | 2 |\n"


def test_single_column():
    assert csvmd.convert("x\n1\n") == "| x |\n| --- |\n| 1 |\n"


def test_cli_simple_input_via_stdin(run_cli):
    result = run_cli(stdin=b"a,b\n1,2\n")
    assert result.returncode == 0
    assert result.stdout == b"| a | b |\n| --- | --- |\n| 1 | 2 |\n"


def test_output_has_lf_only_single_trailing_newline_and_no_blank_lines(run_cli):
    out = run_cli("examples/sample.csv").stdout
    assert b"\r" not in out
    assert out.endswith(b"\n")
    assert not out.endswith(b"\n\n")
    lines = out.split(b"\n")
    assert lines[-1] == b""
    assert all(line != b"" for line in lines[:-1])
    for line in lines[:-1]:
        assert line.startswith(b"| ") and line.endswith(b" |")


def test_missing_trailing_newline_gives_same_output():
    with_nl = csvmd.convert("a,b\n1,2\n")
    without_nl = csvmd.convert("a,b\n1,2")
    assert with_nl == without_nl


def test_cli_missing_trailing_newline_gives_same_output(run_cli):
    with_nl = run_cli(stdin=b"a,b\n1,2\n")
    without_nl = run_cli(stdin=b"a,b\n1,2")
    assert with_nl.returncode == 0 and without_nl.returncode == 0
    assert with_nl.stdout == without_nl.stdout
