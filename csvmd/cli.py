"""Command-line interface: argument parsing, byte I/O and exit codes."""

import argparse
import sys

from .core import CsvmdError, convert, validate_delimiter

STDIN_MARKER = "-"
TAB_ALIASES = frozenset({"\\t", "tab"})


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


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        delimiter = resolve_delimiter(args.delimiter)
    except CsvmdError as exc:
        parser.error(f"invalid delimiter: {exc}")

    try:
        data = _read_input(args.input)
        text = data.decode("utf-8-sig")
        table = convert(text, delimiter)
    except CsvmdError as exc:
        sys.stderr.write(f"csvmd: error: {exc}\n")
        return 1

    sys.stdout.buffer.write(table.encode("utf-8"))
    sys.stdout.buffer.flush()
    return 0
