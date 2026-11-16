# STW-7 — Software That Works, seven agent skills

Seven circumstance-triggered agent skills distilled from the eleven talks at
[Software Should Work 2026](https://softwareshouldwork.com) (SQLite, Saturation,
Constructive Data Modeling, Dependency Cultures, Put State in the Right Place,
…). Each skill is one engineering lever with both **when writing** and
**when reviewing** sections, so the same set improves implementation and code
review. [`RULES.md`](RULES.md) is the human one-pager with citation form
`STW-7/<n>`.

| # | Rule | Skill |
|---|---|---|
| 1 | Make illegal states unrepresentable | `unrepresentable-states` |
| 2 | One authority per fact | `single-authority-state` |
| 3 | Bound every amplifier | `bound-amplifiers` |
| 4 | Every dependency is a permanent liability | `dependency-cost` |
| 5 | Test what you ship | `test-what-you-ship` |
| 6 | Survive the worst-case interleaving | `worst-case-interleaving` |
| 7 | Review for what fails, not what works | `reliability-review` |

~5K tokens total; a typical task loads one to three skills. No router, no
hooks, no repo coupling, no required artifacts.

## Install

**Any coding tool, one command** (auto-detects Claude Code, Codex, Cursor,
OpenCode, Gemini CLI, ZCode, and anything using `~/.agents/skills`):

```sh
git clone https://github.com/YOU/stw-skills && cd stw-skills && ./install.sh
```

Options: `--list`, `--tool claude`, `--project <repo>`, `--dir <path>`,
`--dry-run`, `--force`, `--uninstall`. Idempotent; never overwrites skills it
didn't install (the 7 names are owned, verified by frontmatter + provenance
marker before any removal).

**Via the open [skills CLI](https://github.com/vercel-labs/skills)** (once
this repo is on GitHub — the `skills/` layout is already compatible):

```sh
npx skills add YOU/stw-skills
```

## What it changes (measured)

Benchmarked with a 5-task A/B harness (trap tasks, hidden deterministic
graders, four conditions: no skills / this set / two earlier distillations):
functional checks were passed by every condition, but this set was the only
one to find all nine planted review flaws (others called the vacuous-test
flaw a non-finding), at ~⅓ the token cost of the tenets-and-artifacts
approach. Harness and full comparison: `../v3/harness/`, `../v3/REPORT.md`.

## Layout

```
skills/<name>/SKILL.md   # the seven skills (standard Agent Skills format)
RULES.md                 # STW-7 one-pager (human index)
install.sh               # cross-tool installer (POSIX sh, no deps)
refresh.sh               # re-sync skills/ + RULES.md from ../v3 (source of truth)
```

`../v3/` holds the research artifacts: provenance (talk → skill), the
effectiveness harness, and the comparison report. Skills there are the source
of truth; run `./refresh.sh` after editing them.

License: MIT.
