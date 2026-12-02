"""AC-7: UTF-8 input with one optional BOM, UTF-8 output independent of locale."""

import os

import pytest

import csvmd

BOM = b"\xef\xbb\xbf"
PLAIN = "name,city\nRené,日本\n🙂,x|y\n".encode("utf-8")
PLAIN_TABLE = "| name | city |\n| --- | --- |\n| René | 日本 |\n| 🙂 | x\\|y |\n".encode("utf-8")


def _hostile_env() -> dict:
    env = dict(os.environ)
    env.update({"LC_ALL": "C", "LANG": "C", "PYTHONIOENCODING": "ascii"})
    env.pop("PYTHONUTF8", None)
    return env


def test_plain_utf8_round_trips(run_cli):
    result = run_cli(stdin=PLAIN)
    assert result.returncode == 0, result.stderr
    assert result.stderr == b""
    assert result.stdout == PLAIN_TABLE


def test_bom_file_matches_no_bom(run_cli, write_bytes, tmp_path):
    with_bom = write_bytes(tmp_path, "bom.csv", BOM + PLAIN)
    without = write_bytes(tmp_path, "plain.csv", PLAIN)
    a = run_cli(with_bom)
    b = run_cli(without)
    assert a.returncode == b.returncode == 0
    assert a.stdout == b.stdout == PLAIN_TABLE
    assert a.stdout.startswith(b"| name |")
    assert "﻿" not in a.stdout.decode("utf-8")


@pytest.mark.parametrize("args", [(), ("-",)])
def test_bom_stdin_matches_no_bom(run_cli, args):
    result = run_cli(*args, stdin=BOM + PLAIN)
    assert result.returncode == 0, result.stderr
    assert result.stdout == PLAIN_TABLE


def test_bom_with_output_file(run_cli, write_bytes, tmp_path):
    src = write_bytes(tmp_path, "bom.csv", BOM + PLAIN)
    out = tmp_path / "out.md"
    result = run_cli(src, "-o", out)
    assert result.returncode == 0, result.stderr
    assert out.read_bytes() == PLAIN_TABLE


def test_only_first_bom_is_dropped(run_cli):
    result = run_cli(stdin=BOM + BOM + b"a\n" + BOM + b"b\n")
    assert result.returncode == 0, result.stderr
    text = result.stdout.decode("utf-8")
    assert text == "| ﻿a |\n| --- |\n| ﻿b |\n"


def test_api_drops_only_one_leading_bom():
    assert csvmd.convert("﻿h\nv\n") == "| h |\n| --- |\n| v |\n"
    assert csvmd.convert("﻿﻿h\n") == "| ﻿h |\n| --- |\n"


def test_c_locale_and_ascii_ioencoding_still_emit_utf8(run_cli):
    result = run_cli(stdin=BOM + PLAIN, env=_hostile_env())
    assert result.returncode == 0, result.stderr
    assert result.stdout == PLAIN_TABLE


def test_c_locale_with_file_input_and_output(run_cli, write_bytes, tmp_path):
    src = write_bytes(tmp_path, "in-é.csv", PLAIN)
    out = tmp_path / "out.md"
    result = run_cli(src, "-o", out, env=_hostile_env())
    assert result.returncode == 0, result.stderr
    assert result.stdout == b""
    assert out.read_bytes() == PLAIN_TABLE


def test_c_locale_error_message_is_still_reported(run_cli):
    result = run_cli(stdin=b"\xff", env=_hostile_env())
    assert result.returncode == 1
    assert result.stdout == b""
    assert b"csvmd: error:" in result.stderr
    assert b"UTF-8" in result.stderr


@pytest.mark.parametrize("newline", [b"\n", b"\r\n", b"\r"])
def test_output_has_lf_only_and_no_bom(run_cli, newline):
    data = BOM + newline.join([b"h1,h2", "é,\"a\r\nb\"".encode("utf-8"), b"x,y"]) + newline
    result = run_cli(stdin=data)
    assert result.returncode == 0, result.stderr
    assert not result.stdout.startswith(BOM)
    assert b"\r" not in result.stdout
    assert result.stdout.endswith(b" |\n")
    assert result.stdout == "| h1 | h2 |\n| --- | --- |\n| é | a<br>b |\n| x | y |\n".encode()
