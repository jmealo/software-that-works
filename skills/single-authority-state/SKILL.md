---
name: single-authority-state
description: Use when deciding where state lives, when writing or reviewing caches, client/server or replica sync, optimistic updates, offline queues, read models, or any code that stores a copy of data owned elsewhere. Also when a bug report says two parts of the system disagree about the same fact.
---

# One authority per fact

Every fact gets exactly one authoritative home - the component that decides its value. Everything else holding that value is a cache, and a cache without an invalidation story is a second authority waiting to disagree. Duplicated authority is the root of most "the data is wrong" bugs: two write paths drift, and neither knows it's lying.

## When writing

- For each piece of state, name its authority out loud (the database? the server? this single process? the user's input?). If you can't name one, that's the design bug to fix first.
- Derived values are recomputed or invalidated, never stored and hoped for. If you store one, write down what invalidates it and when.
- Never report an unconfirmed outcome. User intent can show instantly ("sending…"), but success is what the authority says, after it says so. An optimistic write that displays success before confirmation is a lie with a rollback problem - model pending as a real state.
- Caches: pick and enforce a freshness bound (TTL or explicit invalidation on write), collapse concurrent misses to one upstream fetch (single-flight), and decide now what happens when the authority is down - serve stale, queue the write, or fail; never fork the truth to keep serving.
- Writes go to the authority, then propagate outward. A write path that updates a copy without the authority (or the authority without the copies' invalidation) is the drift bug.
- Prefer the authority pushing changes (subscriptions, streaming) over everyone polling it - polls desynchronize from each other as the system grows, and each poller chooses its own staleness.

## When reviewing

- Two code paths that write the same fact: flag it; one must be the authority and the other must delegate.
- A cache entry with no invalidation or TTL: flag with "when does this become wrong, and who finds out?"
- UI or API responses asserting success before the authoritative write confirms: flag as a pending-state omission.
- "Sync" code that copies A to B without saying which direction wins on conflict: flag - that's the line that decides, silently.

*Sources: Delaney Gillilan - "Put State in the Right Place" (SSW 2026) · Datastar - https://data-star.dev · single-writer model: D. Richard Hipp, SQLite - https://www.sqlite.org*
