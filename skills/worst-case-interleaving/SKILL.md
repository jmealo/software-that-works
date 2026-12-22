---
name: worst-case-interleaving
description: Use when writing or reviewing concurrent or distributed logic - check-then-act sequences, shared mutable state, locks, background workers, message handlers, at-least-once delivery, idempotency keys, distributed coordination, or any protocol spanning multiple processes, threads, or services.
---

# Survive the worst-case interleaving

Concurrency bugs are design bugs with a schedule. Before writing concurrent or distributed logic, write down its states and transitions, mark every point where the world can interleave - message duplicated, reordered, delayed, or lost; a process pausing or dying between two steps; two actors racing - and then walk the *worst* interleaving at each point, assuming an adversary chooses the timing. If the design fails on paper, no amount of careful implementation saves it; the abstraction is already broken.

## When writing

- Find the check-then-act gaps ("if not exists: write", read-modify-write, get-then-update). Collapse them into one atomic step - a transaction, a unique constraint, compare-and-swap, an idempotency key - rather than guarding the gap with a lock. Making two steps one removes the interleaving entirely; a lock leaves the gap in place and adds an assumption everyone must keep.
- If you can't be atomic, you own both failure modes: "ran twice" (make the effect idempotent) and "never ran" (make it reconcilable later). At-least-once delivery plus non-idempotent handlers is the classic double-charge; write which one you have.
- Separate safety ("never booked twice") from liveness ("everyone eventually gets a booking"). Retry logic is a liveness fix that quietly breaks safety; know which you're buying with each mechanism.
- Write the assumptions correctness depends on - single consumer, exactly-once delivery, atomic write, monotonic clock, no partial failure - next to the code that depends on them. Production incidents are violated assumptions that were never written down; when one is violated, the comment is the diagnosis.
- For a protocol that matters, sketch the state machine and hand-check adversarial interleavings (or model-check it if you have the tool). Thirty minutes of "what's the worst that can happen here?" beats months of rework - and catches what monitoring only tells you in production.

## When reviewing

- Any gap between checking a condition and acting on it, with concurrency possible: flag it and name the atomic primitive that closes it.
- A handler for at-least-once delivery without an idempotency mechanism: flag as "will double-execute."
- "Should never happen" or "only one worker runs this" in concurrent code, asserted rather than enforced: flag the assumption that must be written down or made structural.
- Unlocked read-modify-write on shared state, and trusting client-side ordering: flag.

*Sources: Hillel Wayne - "How to Find Bugs in Systems That Don't Exist" (SSW 2026) - https://www.hillelwayne.com · Marianne Bellotti - "System Daydreams and Logarithmic Colored Glasses" (SSW 2026) - https://youtu.be/Q4y0xNFoW00*
