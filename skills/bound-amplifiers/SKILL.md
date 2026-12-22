---
name: bound-amplifiers
description: Use when writing or reviewing retries, queues, fan-out, pub/sub, webhooks, polling, batch jobs, recursive handlers, prefetching, or any loop that calls another system - anywhere one event can produce more than one unit of work. Also for timeout, backoff, backpressure, rate-limit, and load-shedding decisions.
---

# Bound every amplifier

An amplifier is any mechanism where one event creates more than one unit of work: a retry, a fan-out to N consumers, a queue feeding a poller, an error that triggers an alert that triggers a page. Unbounded amplifiers are how healthy systems die at scale - retry storms, thundering herds, queue overflow, port exhaustion - and humans reliably underestimate them because exponential growth looks like steady growth to a logarithmic brain.

## When writing

- Inventory amplifiers mechanically: retries, fan-out/pub-sub/webhooks, queues and buffers, polling loops, batches, recursion, prefetch, cascading handlers (outputs becoming inputs). Treat "outputs become inputs" as exponential until bounded.
- For each amplifier, answer three questions in code, not comments: **What bounds it?** (max attempts, queue capacity, rate, concurrency, depth). **What happens at the bound?** (drop, shed load, fail fast, backpressure - something deliberate). **Who can see it?** (a counter or signal that trips before headroom is gone).
- Retries: only idempotent operations; capped attempts; exponential backoff **with jitter** - synchronized retries are a herd; a deadline that spans the whole operation, not per-attempt timeouts stacked without limit.
- Queues and buffers: bounded by default. At capacity, drop or reject with backpressure - never silently grow. Write down what gets dropped and who is told.
- Fan-out: N consumers × each one's retries is multiplication. Budget the worst case: one incoming event × fan-out × retries × per-request cost.
- Degradation order when overloaded: shed load, then serve stale, then fail fast - in that order. Queueing forever is the one forbidden answer, because it converts an overload into an outage plus a delayed second overload.
- Limits will still be hit, so make them adjustable while the system runs (feature flags, dynamic config): during an incident, responders need knobs to turn, not a redeploy.
- Every remote call gets a timeout. No exceptions - an unbounded wait is an amplifier with its bound hidden in someone else's timeout.

## When reviewing

- `while True` around a remote call, retry without a cap, backoff without jitter: flag each.
- Unbounded queue/channel/map that grows with input: flag with "what fills this, and what happens when it's full?"
- Fan-out without a stated worst-case product, missing deadlines, polling that scales with client count: flag.
- A limit with no signal when it's hit is unmeasured, not bounded: flag the missing counter.

*Sources: Lorin Hochstein - "Saturation: How Your Software Will Fail at Scale" (SSW 2026) · awesome-limits - https://github.com/lorin/awesome-limits · Marianne Bellotti - "System Daydreams and Logarithmic Colored Glasses" (SSW 2026) - https://youtu.be/Q4y0xNFoW00*
