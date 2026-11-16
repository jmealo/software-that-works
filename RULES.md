# The STW-7 — Software That Works, in seven rules

Distilled from the eleven talks at Software Should Work 2026. Each rule is a
one-line test you can apply to a design, a diff, or a review comment; the
linked skill carries the full guidance and loads only when its circumstance
matches. Cite them as `STW-7/<n>` (e.g. "STW-7/3: unbounded retry").

1. **Make illegal states unrepresentable.** If a function throws on input its
   own types allow, the model is wrong, not the caller. Build types from what
   must exist; convert untrusted input once, at one boundary.
   → `unrepresentable-states`

2. **One authority per fact.** Every other copy is a cache and must know when
   it becomes wrong. Never report an outcome the authority hasn't confirmed.
   → `single-authority-state`

3. **Bound every amplifier.** Anywhere one event can create more than one
   unit of work — retry, queue, fan-out, poll — name the bound, the behavior
   at the bound, and who can see it. Queueing forever is the forbidden
   answer. → `bound-amplifiers`

4. **Every dependency is a permanent liability.** Twenty attributed lines
   beat a transitive tree; pin what you keep; update for reasons, not habit.
   → `dependency-cost`

5. **Test what you ship.** Seams at the world's edges (clock, IO, network),
   failure injected on demand, no test/prod divergence — and a test that
   cannot fail is not evidence. → `test-what-you-ship`

6. **Survive the worst-case interleaving.** Collapse check-then-act into one
   atomic step instead of guarding the gap; assume an adversary schedules
   your threads; write the assumptions correctness depends on next to the
   code that depends on them. → `worst-case-interleaving`

7. **Review for what fails, not what works.** Read the diff twice — once for
   success, once for failure — silent failure first; a review that buries
   three real findings under thirty nits is a failed review.
   → `reliability-review`

The order is a build order: model the data, place the state, bound the work,
count the dependencies, make it testable, survive concurrency, then review
for failure.

*One-line provenance: rules 1 (King), 2 (Gillilan/Datastar), 3
(Hochstein/Saturation + Bellotti/Daydreams), 4 (Feldman/Dependency Cultures),
5 (Hipp/SQLite + Wayne), 6 (Wayne + Bellotti), 7 (composite; blast-radius
item from Code Worth Writing).*
