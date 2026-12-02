"""AC-6: table shape for uneven rows, empty lines and header-only input."""

import csv
import io

import pytest

import csvmd


def cells_of(line: str) -> list[str]:
    """Split a rendered row whose cells contain no pipes or backslashes."""
    assert line.startswith("| ") and line.endswith(" |")
    return line[2:-2].split(" | ")


def test_short_row_is_padded():
    assert csvmd.convert("a,b,c\n1\n") == "| a | b | c |\n| --- | --- | --- |\n| 1 |  |  |\n"


def test_wide_row_widens_header():
    assert csvmd.convert("a\n1,2,3\n") == "| a |  |  |\n| --- | --- | --- |\n| 1 | 2 | 3 |\n"


def test_cli_pads_and_widens(run_cli):
    result = run_cli(stdin=b"a,b\n1\n1,2,3,4\n")
    assert result.returncode == 0
    assert result.stdout == (
        b"| a | b |  |  |\n"
        b"| --- | --- | --- | --- |\n"
        b"| 1 |  |  |  |\n"
        b"| 1 | 2 | 3 | 4 |\n"
    )


def test_ragged_rows_keep_every_field_and_equal_width():
    rows = [
        ["h0", "h1"],
        ["r1c0"],
        ["r2c0", "r2c1", "r2c2", "r2c3", "r2c4"],
        ["r3c0", "r3c1", "r3c2"],
        ["", "r4c1"],
    ]
    buffer = io.StringIO(newline="")
    csv.writer(buffer, lineterminator="\n").writerows(rows)
    out = csvmd.convert(buffer.getvalue())

    lines = out.split("\n")
    assert lines[-1] == ""
    lines = lines[:-1]
    assert len(lines) == len(rows) + 1

    parsed = [cells_of(line) for line in lines]
    assert all(len(cells) == 5 for cells in parsed)
    assert parsed[1] == ["---"] * 5

    for original, cells in zip(rows, [parsed[0], *parsed[2:]]):
        assert cells[: len(original)] == original
        assert cells[len(original) :] == [""] * (5 - len(original))


@pytest.mark.parametrize(
    "text",
    [
        "\n\na,b\n1,2\n",
        "a,b\n\n\n1,2\n",
        "a,b\n1,2\n\n\n",
        "\r\n\r\na,b\r\n\r\n1,2\r\n\r\n",
        "\r\ra,b\r\r1,2\r\r",
        "\na,b\n\r\n1,2\r\n\n",
    ],
)
def test_empty_lines_are_skipped(text):
    assert csvmd.convert(text) == "| a | b |\n| --- | --- |\n| 1 | 2 |\n"


def test_whitespace_only_line_is_a_record():
    assert csvmd.convert("a,b\n   \n1,2\n") == (
        "| a | b |\n| --- | --- |\n|     |  |\n| 1 | 2 |\n"
    )


def test_quoted_empty_line_is_a_record_with_one_empty_cell():
    assert csvmd.convert('a\n""\nb\n') == "| a |\n| --- |\n|  |\n| b |\n"


def test_header_only_input_gives_two_lines():
    assert csvmd.convert("a,b\n") == "| a | b |\n| --- | --- |\n"


def test_header_only_without_trailing_newline_via_cli(run_cli):
    result = run_cli(stdin=b"a,b")
    assert result.returncode == 0
    assert result.stdout == b"| a | b |\n| --- | --- |\n"
