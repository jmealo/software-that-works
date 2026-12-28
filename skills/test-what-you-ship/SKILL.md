---
name: test-what-you-ship
description: Use when writing or reviewing tests, designing module boundaries for testability, dealing with flaky or slow tests, fault injection, coverage questions, or any code that behaves differently in test versus production. Also when choosing what to assert and how to test error paths, clocks, randomness, IO, or failure handling.
---

# Test what you ship

Testability is a design property, not a retrofit: a finished component that can't have its world substituted is untestable by construction, and that was decided at interface time. And tests are only evidence if they exercise the artifact you ship and can actually fail for the defect you care about.

## When writing

- Give every real-world dependency a seam: clock, randomness, filesystem, network, environment, identity. The seam is an interface the logic accepts, with the production instance constructed at one composition site. If you can't point to that single construction line, you have an import, not a seam - and "we'll mock it" is not a design.
- Make tests able to *fail the world on demand*: a test control that can refuse a connection, time out, reject the nth write, return garbage. Ship test controls enabled-but-inert in the real artifact (like SQLite's `sqlite3_test_control`), switched by arguments - never by the code sniffing its environment. If test and production take different branches (`if TESTING`), you are testing an object you don't ship.
- Derive tests from properties, not implementation structure. Separate **safety** ("the bad thing never happens" - no double-charge) from **liveness** ("the good thing eventually happens" - the job completes); retries buy liveness and quietly sell safety, so test both directions.
- Prefer weak, granular checks over strong aggregate ones: "can't add item to cart" localizes a failure; "can't complete checkout" doesn't. This is the real reason unit tests beat end-to-end tests for diagnosis.
- Exercise both directions of every branch and the boundaries between them - off-by-ones, empty, one, full, each flag bit. Then exercise the failure paths: dependency down, slow, wrong, duplicated input, partial write.
- Use `assert` as an executable comment for invariants ("this list is sorted here") - a passing assert is trusted documentation; prose is not.
- Layer techniques as criticality rises - each catches a different bug class: unit/branch → fault injection → property/fuzz → adversarial review. Stopping after the first layer is where the next bug lives.
- Write comments that state intent well enough that the code could be regenerated from them; that bar also makes them worth an agent's tokens later.

## When reviewing

- Tests that cannot fail (asserting only that a mock was called or returned what the test configured it to return, asserting a constant, no assertion at all): flag as fake evidence. Exception: when the call is the behavior (a message sent, a charge made), assert its count, and its arguments against values written in the test, not computed by the code under test. For a call that must not happen, assert zero calls.
- Environment-sniffing divergence (`if os.environ.get("TEST")`, `NODE_ENV` switches in logic): flag - differences must be arguments, not environment checks.
- Patching an import to install a mock (binds to call site, breaks silently on refactor): flag; require the seam.
- Untested failure paths on IO boundaries - the exact places production actually breaks: flag with the specific fault to inject.

*Sources: D. Richard Hipp - "Reliability Lessons From SQLite" (SSW 2026), whose slide "Fly what you test, test what you fly" names this skill - slides: https://sqlite.org/talks/shouldwork-20260716.pdf · How SQLite Is Tested - https://www.sqlite.org/testing.html · Hillel Wayne - "How to Find Bugs in Systems That Don't Exist" (SSW 2026) - https://www.hillelwayne.com*
