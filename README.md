# csvmd

`csvmd` converts CSV into a GitHub Flavored Markdown pipe table. It reads one CSV source (a file
or standard input) and writes the table to standard output or to a file. It runs offline, needs
no account, and uses only the Python standard library at runtime.

Each CSV record becomes exactly one table row, so no data is lost:

- Pipes are escaped so that GitHub's cell splitter never splits a cell, even after backslashes.
- Line breaks inside cells become `<br>`.
- Short rows are padded with empty cells. If a data row is wider than the header, the header is
  widened.

## Requirements and setup

- Python 3.11 or newer.
- [uv](https://docs.astral.sh/uv/) to create the environment (only pytest is installed, for the tests).

```sh
uv sync --frozen
```

The project is not installed as a package and has no console script. Run it from the repository
root with `python -m csvmd`:

```sh
uv run python -m csvmd examples/sample.csv
```

## Usage

```
python -m csvmd [INPUT] [-o OUTPUT | --output OUTPUT] [-d DELIM | --delimiter DELIM]
python -m csvmd -h | --help
```

| Argument | Meaning |
| --- | --- |
| `INPUT` | Path of the CSV file to read. If omitted or `-`, standard input is read. |
| `-o`, `--output OUTPUT` | Write the table to `OUTPUT` (created or replaced) instead of stdout. Nothing is printed to stdout. The file is written only after the whole conversion succeeds; on any error an existing file is left unchanged and a new one is not created. |
| `-d`, `--delimiter DELIM` | Field delimiter, exactly one character (default `,`). `\t` (backslash, t) and `tab` both mean TAB. An empty value, more than one character, `"`, CR and LF are rejected. The delimiter is never auto-detected. |
| `-h`, `--help` | Print usage and exit 0. |

Examples:

```sh
uv run python -m csvmd data.csv                 # file to stdout
cat data.csv | uv run python -m csvmd           # stdin to stdout
uv run python -m csvmd - -o table.md < data.csv # stdin to a file
uv run python -m csvmd data.csv -d ';'          # semicolon-separated input
uv run python -m csvmd data.tsv -d tab          # tab-separated input
```

## Input

- The whole input is read as bytes and decoded as UTF-8. One leading UTF-8 byte order mark is
  ignored, for files and stdin alike. The encoding is never auto-detected.
- The CSV dialect is Python's `excel` dialect, parsed strictly: `"` quotes fields, `""` inside a
  quoted field is one `"`, and quoted fields may contain the delimiter and line breaks. Records
  may end with LF, CRLF or CR.
- The first record is the header.
- Completely empty lines are skipped. A line holding only whitespace is a record with one cell of
  that whitespace, and a line of `""` is a record with one empty cell.
- Cells of 1,000,000 characters and more are accepted.

## Output

The output is UTF-8 (no BOM), and every line ends with a single LF, regardless of the locale or
`PYTHONIOENCODING`. Line 1 is the header, line 2 is the separator, then one line per data record
in input order. Each line is `"| " + " | ".join(cells) + " |"`, and the separator uses `---` for
every column. Every row, the header included, is padded to the width of the widest record. Cells
are not padded to align columns, so an empty cell shows as two spaces between pipes. Header-only
input produces exactly two lines.

## Escaping rules

Applied to every cell, header cells included, in this order:

1. Each `\r\n`, then each remaining `\r`, then each remaining `\n` becomes `<br>`.
2. Every `|` preceded by a run of exactly n backslashes (n >= 0) becomes 2n+1 backslashes followed
   by `|`.
3. Nothing else changes. Backslashes not followed by `|`, leading and trailing whitespace, and
   all other Markdown or HTML (`*x*`, `<b>`, inline code, `\*`, links) pass through unchanged.

Examples (cell value on the left, written form on the right):

```
a|b            ->  a\|b
a\|b           ->  a\\\|b
a\\|b          ->  a\\\\\|b
||             ->  \|\|
x\y            ->  x\y
line1<LF>line2 ->  line1<br>line2
```

## Example

`examples/sample.csv`:

```csv
name,note,qty
"Smith, J.","uses a|b",3
plain,"line1
line2"
,"back\|slash",7,extra
```

`uv run python -m csvmd examples/sample.csv` prints exactly `examples/sample.md`:

```markdown
| name | note | qty |  |
| --- | --- | --- | --- |
| Smith, J. | uses a\|b | 3 |  |
| plain | line1<br>line2 |  |  |
|  | back\\\|slash | 7 | extra |
```

## Exit codes and errors

| Code | Meaning |
| --- | --- |
| 0 | Success. |
| 1 | Input or output error. stderr has `csvmd: error:` and a message, stdout is empty, and no output file is created or changed. |
| 2 | Usage error, such as an unknown option, too many positional arguments or an invalid delimiter. |

Exit-1 cases and what the message contains:

| Case | Message contains |
| --- | --- |
| `INPUT` does not exist, is a directory, or cannot be read | the path |
| Input is not valid UTF-8 | `UTF-8` |
| Input is empty: zero bytes, only a BOM, or only empty lines | `empty` |
| Malformed CSV, e.g. `a,"b` (unterminated quote) or `"a"b,c` | `CSV` and `line N` |
| `OUTPUT` cannot be written, e.g. its directory does not exist | the path |

## Python API

Importable as `csvmd` from the repository root:

- `csvmd.convert(text: str, delimiter: str = ",") -> str` converts already-decoded CSV text and
  returns the full table exactly as the CLI writes it, including the trailing `\n`. One leading
  U+FEFF is ignored. The delimiter must be one character other than `"`, CR and LF; the CLI's TAB
  aliases are not accepted here.
- `csvmd.escape_cell(value: str) -> str` applies the escaping rules to one cell.
- `csvmd.CsvmdError` is raised for every conversion error: an invalid delimiter, empty input, or
  malformed CSV.

```python
import csvmd

csvmd.convert("a,b\n1,2\n")  # '| a | b |\n| --- | --- |\n| 1 | 2 |\n'
csvmd.escape_cell("a|b")      # 'a\\|b'
```

## Development

```sh
uv sync --frozen
uv run pytest -q
```

Tests run offline. Each acceptance criterion has its own file in `tests/`.

## Not supported

Column alignment or padding, sorting, filtering or column selection; delimiter or encoding
detection; input formats other than CSV and output formats other than GFM pipe tables;
Markdown-to-CSV conversion; converting several files in one run; streaming very large files.
