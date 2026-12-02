"""Pure conversion logic: CSV text in, GitHub Flavored Markdown table text out. No I/O."""

import csv
import io
import re

_PIPE_RUN = re.compile(r"(\\*)\|")

# Python's default csv field limit is 131072 characters; cells of 1,000,000+ must parse.
# A fixed 2**31 - 1 is used because sys.maxsize can overflow the C long on some platforms.
_FIELD_SIZE_LIMIT = 2**31 - 1
csv.field_size_limit(_FIELD_SIZE_LIMIT)


class CsvmdError(Exception):
    """Raised for every conversion error."""


def escape_cell(value: str) -> str:
    """Escape one cell so it stays a single GFM table cell.

    Line breaks (CRLF, then CR, then LF) become ``<br>``. A pipe preceded by a run of n
    backslashes becomes 2n+1 backslashes followed by the pipe. Nothing else changes.
    """
    value = value.replace("\r\n", "<br>").replace("\r", "<br>").replace("\n", "<br>")
    return _PIPE_RUN.sub(lambda m: m.group(1) * 2 + "\\|", value)


def _render_line(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |\n"


_FORBIDDEN_DELIMITERS = frozenset({'"', "\r", "\n"})


def validate_delimiter(delimiter: object) -> None:
    """Raise CsvmdError unless ``delimiter`` is one character other than '"', CR and LF."""
    if not isinstance(delimiter, str) or len(delimiter) != 1:
        raise CsvmdError(f"delimiter must be exactly one character, got {delimiter!r}")
    if delimiter in _FORBIDDEN_DELIMITERS:
        raise CsvmdError(f"delimiter must not be {delimiter!r}")


def convert(text: str, delimiter: str = ",") -> str:
    """Convert decoded CSV text into a Markdown pipe table, ending with a newline.

    One leading U+FEFF (byte order mark) is ignored.
    """
    if text.startswith("\ufeff"):
        text = text[1:]
    return convert_without_bom(text, delimiter)


def convert_without_bom(text: str, delimiter: str = ",") -> str:
    """Like ``convert`` but keeps a leading U+FEFF as cell data.

    The CLI uses this after decoding with ``utf-8-sig``, which has already removed the one
    BOM that is ignored; any further U+FEFF is part of the first cell.
    """
    validate_delimiter(delimiter)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    try:
        rows = [row for row in reader if row != []]
    except csv.Error as exc:
        raise CsvmdError(f"malformed CSV at line {reader.line_num}: {exc}") from None

    if not rows:
        raise CsvmdError("input is empty")

    width = max(len(row) for row in rows)
    lines = []
    for index, row in enumerate(rows):
        cells = [escape_cell(cell) for cell in row]
        cells.extend([""] * (width - len(cells)))
        lines.append(_render_line(cells))
        if index == 0:
            lines.append(_render_line(["---"] * width))
    return "".join(lines)
