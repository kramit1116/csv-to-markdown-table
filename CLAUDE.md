# csvmd: CSV to GitHub Flavored Markdown table CLI

This is an offline Python CLI. It reads one CSV source (a file, or stdin) and writes a GitHub
Flavored Markdown pipe table to stdout or to a file. The contract is in GOAL.md. GOAL.md, PLAN.md,
TEST_PLAN.md and DESIGN.md are frozen, so do not edit them.

## Stack
- Python >= 3.11. The runtime uses only the standard library: csv, argparse, io, os, re, sys and tempfile.
- The dev/test dependency is pytest 9.2.0, pinned in `[dependency-groups] dev`. No other packages.
- Environment and lockfile are managed with uv. pyproject.toml has no `[build-system]`, so the
  project is not installed as a package and there is no console script.

## Commands (run from the repo root)
- Setup: `uv sync --frozen`
- Tests: `uv run pytest -q`
- One criterion: `uv run pytest -q tests/test_escaping.py`
- Run the tool: `uv run python -m csvmd examples/sample.csv`, or `... -o out.md -d ';'`
- After changing dependencies: `uv lock`, then commit `uv.lock`
- There are no lint or typecheck commands. Do not add tools that research did not verify.

## Layout
- `csvmd/__init__.py` exports `convert`, `escape_cell` and `CsvmdError`.
- `csvmd/core.py` holds the parsing, escaping and table rendering. It does no I/O.
- `csvmd/cli.py` handles argparse (`prog="csvmd"`), reads bytes, decodes, writes, and maps errors to exit codes.
- `csvmd/__main__.py` calls `sys.exit(cli.main())`.
- `examples/sample.csv` and `examples/sample.md` hold the exact normative example from GOAL.md.
  AC-1 checks them byte for byte.
- `tests/conftest.py` puts the repo root on sys.path and provides the `run_cli` subprocess helper.
- `tests/test_<area>.py` has one file per criterion. The mapping is in TEST_PLAN.md.

## Behaviour that must not drift
- Read all input as bytes and decode with `utf-8-sig` in strict mode. Parse with
  `csv.reader(io.StringIO(text, newline=""), delimiter=d, strict=True)`. Skip `[]` rows only.
- Raise the field size limit with `csv.field_size_limit(2**31 - 1)`. Never use `sys.maxsize`.
- Pad every row, the header included, to the widest record. Each line is
  `"| " + " | ".join(cells) + " |"` followed by `\n`. The separator cells are `---`.
- To escape a cell, first map CRLF, then CR, then LF to `<br>`. Then a pipe preceded by n
  backslashes becomes 2n+1 backslashes followed by the pipe. Change nothing else.
- Write output as UTF-8 bytes, either to `sys.stdout.buffer` or to a temp file in the output
  directory that is then moved into place with `os.replace`. Never use text-mode stdout.
- Runtime errors print `csvmd: error: <msg>` to stderr and exit 1, with nothing on stdout and the
  output file untouched. Usage errors go through `parser.error` and exit 2.
- The required message contents are: the path for I/O errors, `UTF-8` for decode errors, `empty`
  for empty input, and `CSV` plus `line N` (from `reader.line_num`) for malformed CSV.
- Do not use `argparse.FileType`, which is deprecated since Python 3.14.

## Testing rules
- CLI tests run `[sys.executable, "-m", "csvmd", ...]` with `cwd=REPO_ROOT` and compare bytes exactly.
- Never mock csv, the I/O or the conversion. Never skip a test or loosen an assertion to make it pass.
- Use `tmp_path` for files. Tests must not use the network.

## Conventions
- Commits use Conventional Commits: `type(scope): subject`, lowercase, imperative mood, no
  trailing period, 72 characters or fewer, with a `Refs: AC-n` footer.
- Scopes: core, cli, tests, docs, build.
- Keep each change to one logical step and stay inside `scope_allow` in GOAL.md.
- No features beyond GOAL.md. Alignment, column selection, batch mode and similar are non-goals.
- Never commit secrets or `.env` files.

## Built by Forge

- Commits follow Conventional Commits 1.0.0; the commit-msg hook enforces it.
- The contract lives outside this repo and is frozen; work within it.
- Never skip, delete or weaken tests to make a check pass.

