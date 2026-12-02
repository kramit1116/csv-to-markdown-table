"""AC-9: a 1,000,000-character cell converts intact; 50,000 x 5 rows convert in under 10 s."""

import time

import csvmd

BIG = "x" * 1_000_000


def test_unquoted_million_char_cell_via_cli(run_cli, write_bytes, tmp_path):
    path = write_bytes(tmp_path, "big.csv", f"h1,h2\n{BIG},end\n".encode("ascii"))
    result = run_cli(path)
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    expected = f"| h1 | h2 |\n| --- | --- |\n| {BIG} | end |\n".encode("ascii")
    assert result.stdout == expected


def test_quoted_million_char_cell_via_cli(run_cli, write_bytes, tmp_path):
    path = write_bytes(tmp_path, "big.csv", f'h1,h2\nstart,"{BIG}"\n'.encode("ascii"))
    result = run_cli(path)
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    expected = f"| h1 | h2 |\n| --- | --- |\n| start | {BIG} |\n".encode("ascii")
    assert result.stdout == expected


def test_million_char_cell_via_stdin(run_cli):
    result = run_cli(stdin=f'"{BIG}"\n'.encode("ascii"))
    assert result.returncode == 0, result.stderr
    assert result.stdout == f"| {BIG} |\n| --- |\n".encode("ascii")


def test_million_char_header_cell_via_api():
    assert csvmd.convert(f"{BIG}\nv\n") == f"| {BIG} |\n| --- |\n| v |\n"


def test_million_char_cell_with_pipes_is_escaped_intact():
    cell = "a|" * 500_000
    out = csvmd.convert(f'h\n"{cell}"\n')
    assert out == "| h |\n| --- |\n| " + "a\\|" * 500_000 + " |\n"


def test_fifty_thousand_rows_by_five_columns_under_ten_seconds(run_cli, write_bytes, tmp_path):
    rows = 50_000
    header = "c1,c2,c3,c4,c5\n"
    body = "".join(
        f'{i},"name {i}, quoted",{i * 7 % 1000},a|b,"line\nbreak"\n' for i in range(rows)
    )
    path = write_bytes(tmp_path, "rows.csv", (header + body).encode("ascii"))

    start = time.monotonic()
    result = run_cli(path)
    elapsed = time.monotonic() - start

    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    assert elapsed < 10.0, f"conversion took {elapsed:.2f} s"

    lines = result.stdout.split(b"\n")
    assert lines[-1] == b""
    lines = lines[:-1]
    assert len(lines) == rows + 2
    assert lines[0] == b"| c1 | c2 | c3 | c4 | c5 |"
    assert lines[1] == b"| --- | --- | --- | --- | --- |"
    assert lines[2] == b"| 0 | name 0, quoted | 0 | a\\|b | line<br>break |"
    last = rows - 1
    assert lines[-1] == (
        f"| {last} | name {last}, quoted | {last * 7 % 1000} | a\\|b | line<br>break |"
    ).encode("ascii")
