"""AC-4: cell escaping (2n+1 backslash pipe rule, line breaks to <br>, nothing else changed)."""

import csv
import io
import random
import re

import pytest

import csvmd


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("a|b", "a\\|b"),
        ("a\\|b", "a\\\\\\|b"),
        ("a\\\\|b", "a\\\\\\\\\\|b"),
        ("||", "\\|\\|"),
        ("|start", "\\|start"),
        ("end|", "end\\|"),
        ("`x|y`", "`x\\|y`"),
        ("x\\y", "x\\y"),
        ("trailing\\", "trailing\\"),
        ("l1\r\nl2\rl3\nl4", "l1<br>l2<br>l3<br>l4"),
        ("\r\n", "<br>"),
        ("\n\r", "<br><br>"),
        ("<b>*hi*</b> [a](b) \\*", "<b>*hi*</b> [a](b) \\*"),
        ("  padded  ", "  padded  "),
        ("back\\\nslash", "back\\<br>slash"),
        ("", ""),
    ],
)
def test_escape_cell_table(raw, expected):
    assert csvmd.escape_cell(raw) == expected


def gfm_split(line: str) -> list[str]:
    """Split a table row the way cmark-gfm's scanner does.

    A backslash and the character after it form one unit, so an escaped pipe never splits.
    Returns the raw text between the unescaped pipes (outer pipes removed).
    """
    assert line.startswith("|") and line.endswith("|")
    cells = []
    current = []
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\\" and i + 1 < len(line):
            current.append(line[i : i + 2])
            i += 2
            continue
        if ch == "|":
            cells.append("".join(current))
            current = []
        else:
            current.append(ch)
        i += 1
    cells.append("".join(current))
    # Text before the first pipe and after the last pipe is empty for a well-formed row.
    assert cells[0] == "" and cells[-1] == ""
    return cells[1:-1]


def unescape_pipes(cell: str) -> str:
    return re.sub(r"(\\*)\\\|", lambda m: "\\" * (len(m.group(1)) // 2) + "|", cell)


def br(value: str) -> str:
    return value.replace("\r\n", "<br>").replace("\r", "<br>").replace("\n", "<br>")


def test_header_cells_are_escaped():
    out = csvmd.convert('"a|b","c\nd"\n1,2\n')
    assert out.splitlines()[0] == "| a\\|b | c<br>d |"


def test_multiline_quoted_cell_is_one_row():
    out = csvmd.convert('h1,h2\n"one\r\ntwo\rthree\nfour",x\n')
    lines = out.split("\n")
    assert lines[-1] == ""
    assert lines[:-1] == [
        "| h1 | h2 |",
        "| --- | --- |",
        "| one<br>two<br>three<br>four | x |",
    ]


def test_escaped_rows_have_w_plus_one_unescaped_pipes():
    out = csvmd.convert('h1,h2,h3\na|b,"c\\|d","e\\\\|f"\n||,\\,`x|y`\n')
    for line in out.splitlines():
        assert len(gfm_split(line)) == 3


def test_cli_escapes_end_to_end(run_cli, write_bytes, tmp_path):
    path = write_bytes(tmp_path, "in.csv", b'h,i\n"p|q\\|r","s\r\nt"\n')
    result = run_cli(path)
    assert result.returncode == 0
    assert result.stderr == b""
    assert result.stdout == b"| h | i |\n| --- | --- |\n| p\\|q\\\\\\|r | s<br>t |\n"


def test_property_rows_never_split_and_round_trip():
    rng = random.Random(20261203)
    alphabet = ["a", " ", "\\", "|", "\n", "\r", ",", '"']
    width = 4
    rows = [
        ["".join(rng.choice(alphabet) for _ in range(rng.randint(0, 8))) for _ in range(width)]
        for _ in range(600)
    ]
    header = ["h1", "h2", "h3", "h4"]

    buffer = io.StringIO(newline="")
    csv.writer(buffer).writerows([header, *rows])
    out = csvmd.convert(buffer.getvalue())

    lines = out.split("\n")
    assert lines[-1] == ""
    data_lines = lines[2:-1]
    assert len(data_lines) == len(rows)

    for line, original in zip(data_lines, rows):
        cells = gfm_split(line)
        assert len(cells) == width
        for rendered, raw in zip(cells, original):
            assert rendered.startswith(" ") and rendered.endswith(" ")
            assert unescape_pipes(rendered[1:-1]) == br(raw)
