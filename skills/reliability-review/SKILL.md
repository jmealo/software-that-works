---
name: reliability-review
description: Use when asked to review, critique, or approve code — a diff, PR, patch, or existing module — regardless of language or stack. Use instead of ad-hoc review checklists when the goal is finding reliability and correctness problems, not style. Composes the other reliability skills into one pass over the change.
---

# Review for reliability

Read the diff twice: once for what it does when everything works, once for what it does when something fails — the second read finds the bugs. Judge what the code makes true or possible, not what its comments claim. Then report only what matters: a review that buries three real findings under thirty style nits is a failed review, because it trains authors to stop reading reviews.

## The pass, in expected-value order

1. **Silent failure.** Swallowed exceptions, logged-but-ignored errors, default values masking failure, missing timeouts on remote calls. Anything that fails quietly will fail permanently.
2. **Unbounded amplifiers.** Retries without cap or jitter, unbounded queues and buffers, fan-out without a worst-case product, polling that scales with clients. Ask of each: what bounds it, what happens at the bound, who can see it?
3. **Concurrency gaps.** Check-then-act without an atomic closer, non-idempotent handlers on redelivering queues, read-modify-write races, unwritten assumptions ("single worker"). Walk the worst interleaving.
4. **Illegal-but-representable states.** Parallel nullable fields, stringly-typed statuses, overlapping flags, validation repeated across layers — each is a future "impossible" bug report.
5. **Duplicated authority.** Two write paths to one fact, a cache without invalidation or TTL, success shown before the authority confirms. Ask: who owns this fact, and where's the copy that will disagree?
6. **Dependency deltas.** New or bumped packages: what does it save versus what it drags in (transitive count), is it pinned, is the update justified by a stated reason, is it behind a seam?
7. **Evidence quality.** Tests that can't fail, environment-sniffing test/prod divergence, mocks installed by patching imports, failure paths of IO boundaries left unexercised, missing invariant asserts.
8. **Blast radius.** Can one bad input, tenant, or dependency failure take down everything, or is it contained? Containment (failing small) often beats prevention (promising to never fail).

## Output contract

One finding per line: `path:line | must-fix | what is true that shouldn't be | the smallest change that fixes it`. "Must-fix" = ships a reliability bug or blocks rollback; everything else is "should-fix" or "nit" — and nits go in one summary line at the end, not one per finding. Verify each claim in the code before writing it; cite the line. If you found nothing in a category after checking it, say so in one line — a checked-quiet category is information, an unchecked one is a hole.

*Source: composite of SSW 2026 talks — most directly Hipp (SQLite), Hochstein (Saturation), Wayne (Bugs in Systems That Don't Exist), King (Constructive Data Modeling), Feldman (Dependency Cultures).*
