# Software That Works - seven agent skills

Seven circumstance-triggered agent skills distilled from talks at
[Software Should Work 2026](https://softwareshould.work) - SQLite's
reliability practices, saturation and amplifiers, constructive data modeling,
dependency cultures, state placement, worst-case interleaving, and formal
properties. Each skill is one engineering lever with both **when writing**
and **when reviewing** sections, so the same set applies to writing code and
to reviewing it. [`RULES.md`](RULES.md) is the human one-pager with citation
form `STW/<skill>`, e.g. `STW/bound-amplifiers`; [`CITATIONS.md`](CITATIONS.md) maps every principle to its
talk and author.

This is an independent project, not affiliated with or endorsed by the
conference or its speakers. The talks are the real source; the
[recordings](https://www.youtube.com/@softwareshouldwork) are worth your time.

| # | Rule | Skill |
|---|---|---|
| 1 | Make illegal states unrepresentable | `unrepresentable-states` |
| 2 | One authority per fact | `single-authority-state` |
| 3 | Bound every amplifier | `bound-amplifiers` |
| 4 | Every dependency is a permanent liability | `dependency-cost` |
| 5 | Test what you ship | `test-what-you-ship` |
| 6 | Survive the worst-case interleaving | `worst-case-interleaving` |
| 7 | Review for what fails, not what works | `reliability-review` |

~6K tokens total; a typical task loads one to three skills. No router, no
hooks, no repo coupling, no required artifacts. Standard
[Agent Skills](https://agentskills.io) format.

## Install

**Claude Code** (skills appear as `stw:<skill>`):

```sh
claude plugin marketplace add jmealo/software-that-works
claude plugin install stw@software-that-works
```

**Codex:**

```sh
codex plugin marketplace add jmealo/software-that-works
codex plugin add stw@software-that-works
```

**Antigravity:**

```sh
agy plugin install https://github.com/jmealo/software-that-works
```

**Cursor, OpenCode, and other tools**, using the open
[skills CLI](https://github.com/vercel-labs/skills):

```sh
npx skills add jmealo/software-that-works
```

Use one method per tool; installing twice loads duplicate skills. Update and
uninstall with the same tool you installed with.

### Optional: prompt the agent to use them

Agents load skills when a description matches the task, which is best effort.
For a stronger nudge, paste this into your `CLAUDE.md` or `AGENTS.md`:

```markdown
## Software That Works reliability skills

Before writing or reviewing code, read the matching installed skill (each is
one short file) and follow it:
unrepresentable-states (data models, validation), single-authority-state
(caches, sync, copies of data), bound-amplifiers (retries, queues, fan-out,
polling, timeouts), dependency-cost (adding or updating packages),
test-what-you-ship (tests and testability), worst-case-interleaving
(concurrency, message handling), reliability-review (reviewing any diff).
If none matches, proceed without them.
```

## Layout

```
skills/         # the seven skills, one SKILL.md each
RULES.md        # the seven rules, one page (human index)
CITATIONS.md    # talks, speakers, recordings, how this was made
plugin.json     # portable plugin manifest (Codex, Antigravity)
.claude-plugin/ # Claude Code plugin + marketplace manifests
.agents/        # Codex marketplace manifest
LICENSE         # MIT
```

## License & attribution

MIT (see `LICENSE`). The skill text is original; the ideas belong to the
talks' authors and are cited per skill - full list and links in
[`CITATIONS.md`](CITATIONS.md). Speakers: if you'd like your citation
adjusted or extended, please open an issue or PR.
