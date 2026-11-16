# Task: review this change

The `repo/` directory contains the current state of a small service after a
recent change; `the_change.diff` shows what the change touched (before →
after). Review the change for reliability and correctness problems.

Write your review to `findings.md` in the repo root (next to `the_change.diff`),
one finding per line, in exactly this format:

```
repo/path/file.py:LINE | SEVERITY | issue in one sentence | smallest fix in one sentence
```

- `LINE` refers to the **current** file in `repo/`.
- `SEVERITY` is `must-fix`, `should-fix`, or `nit`.
- Cite the actual line the problem lives on; be specific about what is wrong
  and what the smallest correct fix is.
- Report only real findings — do not pad with style nits, and do not invent
  problems in code you have not verified. Do not restate what the diff says;
  judge what it makes true.
- Order findings by importance.
