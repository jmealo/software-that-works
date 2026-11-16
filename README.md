# STW-7 - Software That Works, seven agent skills

Seven circumstance-triggered agent skills distilled from the eleven talks at
[Software Should Work 2026](https://softwareshould.work) - SQLite's
reliability practices, saturation and amplifiers, constructive data modeling,
dependency cultures, state placement, worst-case interleaving, and formal
properties. Each skill is one engineering lever with both **when writing**
and **when reviewing** sections, so the same set improves implementation and
code review. [`RULES.md`](RULES.md) is the human one-pager with citation
form `STW-7/<n>`; [`CITATIONS.md`](CITATIONS.md) maps every principle to its
talk and author.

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
hooks, no repo coupling, no required artifacts. Standard
[Agent Skills](https://agentskills.io) format.

## Install

**One command, any coding tool** - auto-detects Claude Code, Codex, Cursor,
OpenCode, Gemini CLI, ZCode, and anything reading `~/.agents/skills`:

```sh
git clone https://github.com/jmealo/stw-skills && cd stw-skills && ./install.sh
```

Or with the open [skills CLI](https://github.com/vercel-labs/skills):

```sh
npx skills add jmealo/stw-skills
```

Installer options: `--list`, `--tool claude`, `--project <repo>`,
`--dir <path>`, `--dry-run`, `--force`, `--uninstall`. Idempotent; never
touches skills it didn't install (ownership is verified by frontmatter and
provenance marker before any removal).

## Does it actually help? (measured, not asserted)

Benchmarked with a 5-task A/B harness - trap tasks, hidden deterministic
graders, four conditions (no skills / this set / two earlier distillation
attempts of the same talks). Every condition passed the functional checks;
this set was the **only one to find all nine planted review flaws** at
**~⅓ the token cost** of the tenets-and-gates approach.
Numbers, caveats, and how to rerun: [`BENCHMARK.md`](BENCHMARK.md).

```
harness/        # the A/B harness: trap tasks, hidden graders, golden solutions
RULES.md        # STW-7 one-pager (human index)
CITATIONS.md    # talks, speakers, canonical links
install.sh      # cross-tool installer (POSIX sh, no dependencies)
```

## License & attribution

MIT (see `LICENSE`). The skill text is original; the ideas belong to the
talk's authors and are cited per skill - full list and links in
[`CITATIONS.md`](CITATIONS.md). Speakers: if you'd like your citation
adjusted or extended, please open an issue or PR.
