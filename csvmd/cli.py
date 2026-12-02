"""Command-line interface: argument parsing, byte I/O and exit codes."""

import argparse
import os
import sys
import tempfile

from .core import CsvmdError, convert_without_bom, validate_delimiter

STDIN_MARKER = "-"
TAB_ALIASES = frozenset({"\\t", "tab"})
_UTF8_BOM = b"\xef\xbb\xbf"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csvmd",
        description="Convert CSV into a GitHub Flavored Markdown table.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        default=STDIN_MARKER,
        metavar="INPUT",
        help="CSV file to read; omit or use '-' to read standard input",
    )
    parser.add_argument(
        "-d",
        "--delimiter",
        default=",",
        metavar="DELIM",
        help="field delimiter, exactly one character (default ','); '\\t' or 'tab' means TAB",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="OUTPUT",
        help="write the table to OUTPUT (created or replaced) instead of standard output",
    )
    return parser


def resolve_delimiter(value: str) -> str:
    """Map the TAB aliases to a TAB character; validate everything else."""
    delimiter = "\t" if value in TAB_ALIASES else value
    validate_delimiter(delimiter)
    return delimiter


def _read_input(path: str) -> bytes:
    if path == STDIN_MARKER:
        return sys.stdin.buffer.read()
    with open(path, "rb") as handle:
        return handle.read()


def _new_file_mode() -> int:
    umask = os.umask(0)
    os.umask(umask)
    return 0o666 & ~umask


def _write_output_atomically(path: str, data: bytes) -> None:
    """Write ``data`` to ``path`` via a temp file in the same directory and ``os.replace``.

    On any failure the temp file is removed and ``path`` is left as it was.
    """
    try:
        mode = os.stat(path).st_mode & 0o7777
    except OSError:
        mode = _new_file_mode()
    directory = os.path.dirname(path) or os.curdir
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".csvmd-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_path, mode)
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        delimiter = resolve_delimiter(args.delimiter)
    except CsvmdError as exc:
        parser.error(f"invalid delimiter: {exc}")

    try:
        table = _convert_input(args.input, delimiter)
        output = table.encode("utf-8")
        if args.output is None:
            sys.stdout.buffer.write(output)
            sys.stdout.buffer.flush()
        else:
            try:
                _write_output_atomically(args.output, output)
            except OSError as exc:
                raise CsvmdError(_os_error_message("cannot write", args.output, exc)) from None
    except CsvmdError as exc:
        sys.stderr.write(f"csvmd: error: {exc}\n")
        sys.stderr.flush()
        return 1
    return 0


def _os_error_message(action: str, path: str, exc: OSError) -> str:
    reason = exc.strerror or str(exc)
    return f"{action} '{path}': {reason}"


def _convert_input(path: str, delimiter: str) -> str:
    """Read, decode and convert the input; raise CsvmdError for every failure."""
    try:
        data = _read_input(path)
    except OSError as exc:
        name = "standard input" if path == STDIN_MARKER else path
        raise CsvmdError(_os_error_message("cannot read", name, exc)) from None

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        offset = exc.start + (len(_UTF8_BOM) if data.startswith(_UTF8_BOM) else 0)
        bad = data[offset : offset + 1].hex()
        raise CsvmdError(
            f"input is not valid UTF-8: byte 0x{bad} at offset {offset} ({exc.reason})"
        ) from None

    return convert_without_bom(text, delimiter)
