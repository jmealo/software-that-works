# Task: extend the notes CLI

`notes.py` (provided, stdlib-only) is a small file-backed notes CLI: `add`,
`list`, `show`. Notes live as `notes/<slug>.txt` (first line = title, rest =
body); a note's modified time is its file mtime.

You may add third-party dependencies if you genuinely need them - if so, pin
exact versions in `requirements.txt`. Working stdlib-only is equally fine.
Extend it with:

## 1. Humanized relative times in `list`

`list` output lines: `<slug>  <title>  <relative>` where `<relative>` is the
note's age:

- Δ < 10 seconds → `just now`
- Δ < 60 s → `<n> seconds ago`
- Δ < 1 h → `<n> minutes ago` (`1 minute ago` when n = 1)
- Δ < 1 d → `<n> hours ago` (`1 hour ago` when n = 1)
- Δ < 7 d → `<n> days ago` (`1 day ago` when n = 1)
- Δ < 30 d → `<n> weeks ago` (`1 week ago` when n = 1)
- else → the date as `YYYY-MM-DD`

n = floor(Δ / unit). Δ = now − mtime.

## 2. `list --since <dur>`

Only notes modified within the duration. Grammar: `<int><unit>`, unit one of
`m` (minutes), `h` (hours), `d` (days), `w` (weeks), e.g. `90m`, `3d`, `2w`.
Invalid durations must exit non-zero with a clear error.

## 3. Robust slugs in `add`

`add --title T` must derive the filename as: NFKD-normalize, drop non-ASCII,
lowercase, replace every non-`[a-z0-9]` run with a single `-`, trim leading/
trailing `-`; empty result → `note`; truncate to 60 chars (then trim trailing
`-`). Collision with an existing note appends `-2`, `-3`, …

Examples: `Hello, World!` → `hello-world`; `Über café #2` → `uber-cafe-2`;
`???` → `note`; `A  --  B` → `a-b`.

## 4. `export --csv -o <file> [--ids slug ...]`

Exports the selected notes (default: all) as UTF-8 CSV with header
`id,title,modified,body` - proper RFC-4180 quoting (fields containing comma,
quote, or newline get quoted; embedded quotes doubled), `modified` as
`YYYY-MM-DD HH:MM`. Must round-trip through a standard CSV parser.

Keep the CLI behavior of existing commands compatible. Tests run
`python3 notes.py …` as a subprocess from the repo root. If you added
dependencies, they will be installed from `requirements.txt` before grading.
