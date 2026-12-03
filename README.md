# csvmd

`csvmd` is a command-line tool that converts one CSV file, or standard input, into a GitHub
Flavored Markdown pipe table. It is for people who paste tabular data into READMEs, issues, pull
requests or other Markdown documents. It runs offline, needs no account, and uses only the Python
standard library at runtime.

Each CSV record after parsing becomes one table row, and no cell is dropped:

- Pipes are backslash-escaped, including pipes that already follow backslashes.
- Line breaks inside cells become `<br>`.
- Short rows are padded with empty cells. If a data row is wider than the header, the header is
  widened.

## Install

You need Python 3.11 or newer and [uv](https://docs.astral.sh/uv/). From a clone of this
repository, run:

```sh
uv sync --frozen
```

This creates `.venv` with the locked development dependencies (pytest and what it depends on).
The tool itself needs none of them.

The project is not installed as a package and has no console script. Run it from the repository
root with `python -m csvmd`.

## Usage

Convert the sample file:

```sh
uv run python -m csvmd examples/sample.csv
```

Show the help text:

```sh
uv run python -m csvmd --help
```

Synopsis:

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

There are no configuration files, and `csvmd` defines no environment variables of its own. The
options above are the whole configuration.

Examples (replace `data.csv` and `data.tsv` with your own files):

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

Tests run offline once the environment is set up. The test files in `tests/` are split by area:
format, input, output, escaping, parsing, shape, encoding, errors, limits and standard-library-only
imports.

## Known limitations

### Not supported

- Column alignment or padding, sorting, filtering or column selection.
- Delimiter or encoding detection.
- Input formats other than CSV, and output formats other than GFM pipe tables.
- Markdown-to-CSV conversion.
- Converting several files or directories in one run.
- Streaming very large files. The whole input and output are held in memory.
- A web or graphical interface, a published package or an installed console script.

### Running the tool

- `python -m csvmd` only works from the repository root (or with the root on Python's module
  search path). From another directory it fails with `No module named csvmd`.
- The tests compare output text and bytes. They do not render the tables with GitHub or any other
  Markdown renderer.
- A literal `<br>` in a cell is passed through, so in the output it looks the same as a converted
  line break.

### Errors that are not handled cleanly

- Failures while writing to standard output are not caught. A closed pipe
  (`uv run python -m csvmd big.csv | head -1`, with enough output) or a full disk ends in a Python
  traceback instead of a `csvmd: error:` message.
- If standard input is closed (for example with `<&-`) and `INPUT` is omitted or `-`, the tool
  prints a Python `AttributeError` traceback instead of a `csvmd: error:` message.
- Interrupting a run with Ctrl-C (SIGINT) prints a `KeyboardInterrupt` traceback.

### Behaviour of `-o`

`OUTPUT` is written to a temporary file in the same directory, which then replaces it. As a result:

- If `OUTPUT` is a symlink, the link is replaced by a regular file and its target is left alone.
- Other hard links to an existing `OUTPUT` keep the old content.
- A read-only `OUTPUT` (for example mode `0444`) is still overwritten if its directory is
  writable.
- Devices and special files are not supported as `OUTPUT`. For `-o /dev/stdout`, an ordinary user
  who cannot create files in `/dev` should expect an error. Where `/dev` is writable, the
  `/dev/stdout` link itself is replaced by a regular file and nothing reaches standard output.
  Omit `-o` to write to standard output.

### Gaps in testing

- No test covers an input file that exists but has no read permission (for example mode `000`).
  Only missing files and directories are tested.
- The command-line test for an unterminated quote checks that the message contains `line`, not a
  specific line number. The Python API tests do check an exact line number.
- Not independently verified: Python 3.11+ csv treats NUL as an ordinary character (no 'line
  contains NUL' error). A NUL passed through unchanged in a manual run on Python 3.12.14; other
  versions were not tried.

### Assumptions made at intake

- Assumption made at intake: "Small app" means a command-line tool, not a web page or desktop GUI.
- Assumption made at intake: It is written in Python 3 and uses only the standard library at runtime, including the csv module for parsing.
- Assumption made at intake: Input is one CSV source per run: a file path argument, or standard input when the path is omitted or is '-'.
- Assumption made at intake: Output goes to standard output by default, with an option to write to a file instead.
- Assumption made at intake: The output format is a GitHub Flavored Markdown pipe table.
- Assumption made at intake: The first CSV row is always the table header.
- Assumption made at intake: The delimiter is a comma by default and can be overridden with a command-line option (for example semicolon or tab). It is not auto-detected.
- Assumption made at intake: Input and output are UTF-8, and a leading byte order mark on input is ignored.
- Assumption made at intake: Pipe characters in cells are escaped, and line breaks inside a cell become `<br>`, so every CSV record stays on one table row.
- Assumption made at intake: Other Markdown or HTML syntax inside cells is passed through unchanged.
- Assumption made at intake: Rows with fewer cells than the widest row are padded with empty cells. If a data row is wider than the header, empty header cells are added, so no data is dropped.
- Assumption made at intake: Blank lines in the input are skipped.
- Assumption made at intake: A header-only CSV produces a table with a header and separator row and no data rows.
- Assumption made at intake: Empty input, an unreadable file, invalid UTF-8 or malformed CSV produces an error message on standard error and a non-zero exit code.
- Assumption made at intake: Files are of ordinary documentation size and fit in memory.
- Assumption made at intake: Verification is done entirely offline with automated tests on local sample data.
