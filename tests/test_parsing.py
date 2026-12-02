"""AC-5: quoted field parsing and the -d/--delimiter option."""

import pytest

import csvmd


def test_quoted_field_with_embedded_comma():
    assert csvmd.convert('h\n"a, b"\n') == "| h |\n| --- |\n| a, b |\n"


def test_doubled_quotes_become_one_quote():
    assert csvmd.convert('h\n"a ""q"" b"\n') == '| h |\n| --- |\n| a "q" b |\n'


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_embedded_line_break_stays_one_cell(newline):
    text = f'h1,h2\n"x{newline}y",z\n'
    assert csvmd.convert(text) == "| h1 | h2 |\n| --- | --- |\n| x<br>y | z |\n"


def test_semicolon_delimiter_keeps_commas_literal(run_cli):
    result = run_cli("-d", ";", stdin=b"a;b\n1,5;2\n")
    assert result.returncode == 0
    assert result.stderr == b""
    assert result.stdout == b"| a | b |\n| --- | --- |\n| 1,5 | 2 |\n"


def test_long_delimiter_option(run_cli):
    result = run_cli("--delimiter", ";", stdin=b"a;b\n1;2\n")
    assert result.returncode == 0
    assert result.stdout == b"| a | b |\n| --- | --- |\n| 1 | 2 |\n"


TSV = b"a\tb,c\n1\t2\n"
TSV_TABLE = b"| a | b,c |\n| --- | --- |\n| 1 | 2 |\n"


@pytest.mark.parametrize("delim", ["\\t", "tab", "\t"])
def test_tab_aliases_and_literal_tab(run_cli, delim):
    result = run_cli("-d", delim, stdin=TSV)
    assert result.returncode == 0
    assert result.stderr == b""
    assert result.stdout == TSV_TABLE


def test_tab_alias_with_file_input(run_cli, write_bytes, tmp_path):
    path = write_bytes(tmp_path, "in.tsv", TSV)
    result = run_cli(path, "--delimiter", "tab")
    assert result.returncode == 0
    assert result.stdout == TSV_TABLE


def test_pipe_delimiter_escapes_pipes_in_cells(run_cli):
    result = run_cli("--delimiter", "|", stdin=b'a|b\n"x|y"|z\n')
    assert result.returncode == 0
    assert result.stdout == b"| a | b |\n| --- | --- |\n| x\\|y | z |\n"


@pytest.mark.parametrize("delim", [" ", "x", "é", ":"])
def test_any_single_character_delimiter(run_cli, delim):
    data = f"a{delim}b\n1{delim}2\n".encode("utf-8")
    result = run_cli("-d", delim, stdin=data)
    assert result.returncode == 0
    assert result.stdout == b"| a | b |\n| --- | --- |\n| 1 | 2 |\n"


def test_default_delimiter_is_comma(run_cli):
    result = run_cli(stdin=b"a;b,c\n")
    assert result.stdout == b"| a;b | c |\n| --- | --- |\n"


@pytest.mark.parametrize("delim", ["", "ab", '"', "\r", "\n", "\\n", "tabs"])
def test_invalid_delimiter_is_usage_error(run_cli, delim):
    result = run_cli("-d", delim, stdin=b"a,b\n")
    assert result.returncode == 2
    assert result.stdout == b""
    assert b"csvmd: error:" in result.stderr


def test_convert_accepts_tab_delimiter():
    assert csvmd.convert("a\tb\n1\t2\n", delimiter="\t") == (
        "| a | b |\n| --- | --- |\n| 1 | 2 |\n"
    )


@pytest.mark.parametrize("delim", ["", "ab", '"', "\r", "\n", "\\t", "tab"])
def test_convert_rejects_invalid_delimiter(delim):
    with pytest.raises(csvmd.CsvmdError):
        csvmd.convert("a,b\n", delimiter=delim)
