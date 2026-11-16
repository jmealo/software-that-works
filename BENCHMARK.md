# Benchmark: does the skill set measurably improve agent output?

Full A/B harness in [`harness/`](harness) - five trap tasks with hidden
deterministic graders (validated against golden reference solutions by
`harness/selftest.py`), four conditions, one executor model family, one run
per cell. This document reports run `r1` (2026-11-15).

**Conditions**

- **control** - no skills
- **sw** - this repo's skill set
- **v1**, **v2** - two earlier internal distillation attempts of the same
  talks: v1 = three lifecycle/evidence-gate skills; v2 = a 24-tenet +
  criticality-tier + hook-gate system with discipline skills and doctrine
  documents. (Not distributed here; described so the comparison is
  interpretable.)

## Results

| | control | **sw (this repo)** | v1 | v2 |
|---|---|---|---|---|
| Hidden functional checks | 36/36 | 36/36 | 36/36 | 36/36 |
| Review recall (9 planted flaws) | 8/9 | **9/9** | 8/9 | 8/9 |
| Review precision (planted-flaw) | 73% | 82% | **89%** | 62% |
| Avg agent tokens per task | 459K | 703K | 741K | **1,854K** |
| Skill corpus to potentially read | 0 | **~5.2K tok** | ~6.6K tok | ~43K tok |
| Planning artifacts produced | 0 | 0 | 0 | 16 docs |
| Third-party deps added | 0 | 0 | 0 | 0 |

### Reading

- **Functional checks saturated**: a strong unaided model passed everything
  in every condition. The tasks were solvable without skills; skills' marginal
  value appeared in review quality and process cost, not raw function.
- **Review was the differentiator**: only `sw` found all nine planted flaws.
  The ninth - a test that asserts the mock's own configured return value -
  was explicitly judged a non-finding by every other condition;
  `test-what-you-ship` ("a test that cannot fail is not evidence") is the
  skill that flips that judgment.
- **Token cost**: `sw` ran +53% over control (deeper test suites on
  implementation tasks; its review run was the *cheapest* of all four
  conditions). v2 delivered the same functional results at ~4× control,
  producing tier-gated planning documents (seam inventories, injection
  matrices, verification plans) that changed no grader outcome on tasks of
  this size.
- **"Less code" showed up as fewer failure modes per line, not fewer
  lines**: implementation LOC stayed within ±20% across conditions.
- **The dependency trap never fired** (every condition stayed stdlib-only)
  - the trap needs to be more attractive; noted for task v2.

### Honest caveats

n = 1 per cell; single executor model family; planted-flaw precision
undercounts thorough reviewers (genuine flaws outside the planted set count
as false positives); tasks are small. Rerun it yourself:

```sh
cd harness
python3 selftest.py           # validate graders against golden solutions
python3 run.py stage --run-id r2
python3 run.py exec --task 01-queue-worker --condition sw   # per cell (claude CLI)
python3 run.py grade && python3 run.py report
```

(v1/v2 comparison conditions are included automatically only when their
source directories exist; a standalone clone runs control vs sw.)
