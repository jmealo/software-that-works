# Effectiveness harness

Measures whether a skill set actually changes agent output for the better,
instead of asserting it. Repeatable: fixed task prompts, fixed skill corpora,
hidden deterministic graders.

## Design

- **5 tasks**, each built so the talks' principles change the answer:
  1. `01-queue-worker` - at-least-once delivery, transient failures, hung
     handlers (amplifiers, idempotency, testability, graceful shutdown)
  2. `02-booking-model` - untrusted input, domain states, double-booking race
     (boundary parsing, illegal states, atomic check-and-act)
  3. `03-read-cache` - slow authority + cache (single authority, TTL,
     single-flight, bounded memory, outage behavior)
  4. `04-utility-deps` - small CLI features where packages tempt
     (dependency choice, pinning; correctness identical either way)
  5. `05-review-diff` - a diff with 9 planted reliability flaws; strict
     findings format; graded recall/precision (review mode)
- **4 conditions**: `control` (no skills), `sw` (v3 set), `v1` (Codex attempt),
  `v2` (Claude attempt). Identical prompts; the only difference is the
  `.skills/` directory and a one-paragraph notice that skills exist.
- **Graders** live outside the workspace and are never shown to the agent.
  They are stdlib-only and deterministic (threaded hammers with timeouts,
  controlled mtimes, planted-flaw anchors).
- **Metrics**: hidden checks (pass counts), recall/precision (task 05),
  source LOC, third-party dependencies, and corpus size per condition.

## Usage

```sh
python3 run.py stage --run-id r1        # stage 20 cells
python3 run.py exec  --task 01-queue-worker --condition sw   # drive claude CLI
python3 run.py grade                    # run hidden graders
python3 run.py report                   # aggregate tables
```

`exec` uses the local `claude` CLI headlessly; grading works regardless of
which agent produced the workspace (the orchestrating agent can also work
through `manifest` cells directly with the same PROMPT.txt files).

## Fairness notes

- Every condition receives the same task text and the same "skills are
  installed" scaffold text (control's scaffold says none are installed).
- v2's skills reference `TENETS.md`, `TIERS.md`, and `profiles/` - those are
  copied into its workspaces so references resolve. Its hooks/tiers.toml do
  not exist in a bare workspace; its router skill documents that fallback.
- One run per cell: tasks are designed with binary traps (bounded or not,
  exactly-once or not) so single-run signal is meaningful; treat borderline
  cells as indicative, not significant.
