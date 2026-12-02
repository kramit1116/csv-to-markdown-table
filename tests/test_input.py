"""AC-2: input from a path argument, from stdin when INPUT is omitted, and from '-'."""

CSV_LF = b'h1,h2,h3\n1,"two, quoted",3\nx,y,z\n'
EXPECTED = (
    b"| h1 | h2 | h3 |\n"
    b"| --- | --- | --- |\n"
    b"| 1 | two, quoted | 3 |\n"
    b"| x | y | z |\n"
)


def test_path_stdin_and_dash_give_identical_output(run_cli, write_bytes, tmp_path):
    path = write_bytes(tmp_path, "in.csv", CSV_LF)

    from_path = run_cli(path)
    from_stdin = run_cli(stdin=CSV_LF)
    from_dash = run_cli("-", stdin=CSV_LF)

    for result in (from_path, from_stdin, from_dash):
        assert result.returncode == 0
        assert result.stderr == b""
    assert from_path.stdout == EXPECTED
    assert from_stdin.stdout == from_path.stdout
    assert from_dash.stdout == from_path.stdout


def test_path_argument_ignores_stdin(run_cli, write_bytes, tmp_path):
    path = write_bytes(tmp_path, "in.csv", CSV_LF)
    result = run_cli(path, stdin=b"other,data\n1,2\n")
    assert result.returncode == 0
    assert result.stdout == EXPECTED


def test_path_with_spaces(run_cli, write_bytes, tmp_path):
    folder = tmp_path / "dir with spaces"
    folder.mkdir()
    path = write_bytes(folder, "my input file.csv", CSV_LF)
    result = run_cli(path)
    assert result.returncode == 0
    assert result.stdout == EXPECTED


def test_relative_path_from_repo_root(run_cli, repo_root):
    result = run_cli("examples/sample.csv")
    assert result.returncode == 0
    assert result.stdout == (repo_root / "examples" / "sample.md").read_bytes()


def test_crlf_and_cr_record_endings_match_lf(run_cli, write_bytes, tmp_path):
    crlf = CSV_LF.replace(b"\n", b"\r\n")
    cr = CSV_LF.replace(b"\n", b"\r")

    lf_out = run_cli(write_bytes(tmp_path, "lf.csv", CSV_LF))
    crlf_out = run_cli(write_bytes(tmp_path, "crlf.csv", crlf))
    cr_out = run_cli(write_bytes(tmp_path, "cr.csv", cr))
    crlf_stdin = run_cli(stdin=crlf)
    cr_stdin = run_cli("-", stdin=cr)

    for result in (lf_out, crlf_out, cr_out, crlf_stdin, cr_stdin):
        assert result.returncode == 0
        assert result.stdout == EXPECTED
