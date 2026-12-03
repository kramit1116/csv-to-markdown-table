# Provenance

This project was built unattended by Forge 0.1.0 on 2026-12-03, from a one-line idea, with Claude Code doing the research, design, code and fixes.

Forge itself (plain code, no AI) ran every check below from a fresh clone in a sandbox and kept the output. Hidden acceptance tests were written from the contract alone by a session that never saw the code, and an independent read-only audit looked for faked tests and logic. The checks below are from the last verification before this documentation pass; it was verified again afterwards.

## Contract

An offline command-line tool that converts CSV from a file or stdin into a correctly escaped GitHub Flavored Markdown table.

- **AC-1** Converting examples/sample.csv produces exactly examples/sample.md (the normative example). Tables use the exact header, separator and row line format with LF endings, both via the CLI and via csvmd.convert
- **AC-2** Input is read from a file path argument, from stdin when INPUT is omitted, and from stdin when INPUT is '-', with identical output in all three cases
- **AC-3** -o/--output writes the table to a file (creating or replacing it) with bytes identical to stdout output, and prints nothing to stdout
- **AC-4** Pipes are escaped with the 2n+1 backslash rule, CR/LF/CRLF inside cells become <br>, and all other Markdown/HTML and backslashes pass through unchanged, so every record stays one table row
- **AC-5** Quoted fields (embedded delimiters, doubled quotes, embedded line breaks) parse correctly, and -d/--delimiter accepts any single character plus the '\t' and 'tab' aliases for TAB
- **AC-6** Uneven rows lose no data: short rows are padded with empty cells, the header is widened with empty cells when a data row is wider, empty lines are skipped, and header-only input yields a header plus separator row
- **AC-7** Input is decoded as UTF-8 with one leading BOM ignored for both files and stdin, non-ASCII text round-trips, and output is UTF-8 with LF line endings regardless of locale or PYTHONIOENCODING
- **AC-8** Empty input, missing/unreadable/directory input, invalid UTF-8, malformed CSV and unwritable output exit 1 with 'csvmd: error:' on stderr, empty stdout and no created or modified output file; usage errors (bad delimiter, unknown option) exit 2
- **AC-9** A cell of 1,000,000 characters converts intact, and a 50,000-row by 5-column CSV converts via the CLI in under 10 seconds
- **AC-10** The runtime package imports only Python standard library modules and declares no runtime dependencies, so it runs offline with no accounts

## Last verification (round 1)

| tier | check | result | summary |
|---|---|---|---|
| T0 | setup | pass | setup: ok (5s) |
| T0 | secrets | pass | secret scan: clean |
| T0 | frozen | pass | frozen contract unchanged |
| T0 | hook | pass | commit-msg hook intact |
| T0 | canary | pass | no holdout leakage |
| T0 | test-shrink | pass | tests: 90, skipped: 0 |
| T0 | scope | pass | changes inside the scope fence |
| T1 | tests | pass | test suite: ok (6s) |
| T2 | AC-1 | pass | AC-1 Converting examples/sample.csv produces exactly examples/sam: ok (0s) |
| T2 | AC-2 | pass | AC-2 Input is read from a file path argument, from stdin when INP: ok (1s) |
| T2 | AC-3 | pass | AC-3 -o/--output writes the table to a file (creating or replacin: ok (1s) |
| T2 | AC-4 | pass | AC-4 Pipes are escaped with the 2n+1 backslash rule, CR/LF/CRLF i: ok (0s) |
| T2 | AC-5 | pass | AC-5 Quoted fields (embedded delimiters, doubled quotes, embedded: ok (1s) |
| T2 | AC-6 | pass | AC-6 Uneven rows lose no data: short rows are padded with empty c: ok (0s) |
| T2 | AC-7 | pass | AC-7 Input is decoded as UTF-8 with one leading BOM ignored for b: ok (1s) |
| T2 | AC-8 | pass | AC-8 Empty input, missing/unreadable/directory input, invalid UTF: ok (2s) |
| T2 | AC-9 | pass | AC-9 A cell of 1,000,000 characters converts intact, and a 50,000: ok (1s) |
| T2 | AC-10 | pass | AC-10 The runtime package imports only Python standard library mod: ok (0s) |
| T3 | holdout | pass | hidden tests: 20 passed |
| T4 | setup | pass | clean-room setup: ok (3s) |
| T4 | quickstart-1 | pass | quickstart: uv run python -m csvmd examples/sample.csv: ok (0s) |
| T4 | quickstart-2 | pass | quickstart: uv run python -m csvmd --help: ok (0s) |
| T6 | ci-main | pass | GitHub Actions: 1 workflow run(s) green on main |
| T5 | audit | pass | audit: no blockers (5 note(s) go to Known limitations) |
| T0 | setup#2 | pass | setup: ok (2s) |
| T2 | AC-1#2 | pass | AC-1 Converting examples/sample.csv produces exactly examples/sam: ok (1s) |
| T2 | AC-2#2 | pass | AC-2 Input is read from a file path argument, from stdin when INP: ok (1s) |
| T2 | AC-3#2 | pass | AC-3 -o/--output writes the table to a file (creating or replacin: ok (1s) |
| T2 | AC-4#2 | pass | AC-4 Pipes are escaped with the 2n+1 backslash rule, CR/LF/CRLF i: ok (0s) |
| T2 | AC-5#2 | pass | AC-5 Quoted fields (embedded delimiters, doubled quotes, embedded: ok (1s) |
| T2 | AC-6#2 | pass | AC-6 Uneven rows lose no data: short rows are padded with empty c: ok (0s) |
| T2 | AC-7#2 | pass | AC-7 Input is decoded as UTF-8 with one leading BOM ignored for b: ok (1s) |
| T2 | AC-8#2 | pass | AC-8 Empty input, missing/unreadable/directory input, invalid UTF: ok (2s) |
| T2 | AC-9#2 | pass | AC-9 A cell of 1,000,000 characters converts intact, and a 50,000: ok (1s) |
| T2 | AC-10#2 | pass | AC-10 The runtime package imports only Python standard library mod: ok (0s) |
| T3 | holdout#2 | pass | hidden tests: 20 passed |
| T4 | setup#2 | pass | clean-room setup: ok (4s) |
| T4 | quickstart-1#2 | pass | quickstart: uv run python -m csvmd examples/sample.csv: ok (0s) |
| T4 | quickstart-2#2 | pass | quickstart: uv run python -m csvmd --help: ok (0s) |
