---
name: unrepresentable-states
description: Use when defining or reviewing data models, domain types, API payloads, parsers, or validation logic - whenever code checks for states that "can't happen", throws on its own inputs, or repeats the same validation in multiple layers. Applies to designing structs/classes/enums and to choosing between runtime checks and type-level guarantees.
---

# Make illegal states unrepresentable

Model data so the values you don't want cannot be constructed, instead of constructing them and checking afterward. Every runtime check for an "impossible" state is code that exists only because the model permits that state. Remove the permission and the checking code - and its tests, and its bugs - leave with it.

## When writing

- Build types from what must exist, not restrictions on what might arrive. A non-empty list is `(first, rest)`, not a list plus a length check. A time range is `(start, duration)` with a duration type that is positive by construction, never `(start, end)` - the second can hold `end < start`; the first cannot hold an invalid range once the duration is validated where it is built.
- Replace parallel optional fields ("email *or* phone", both nullable) with one enum of the valid combinations. Exhaustive matching then forces every consumer to handle each case, and adding a case becomes a compile error at every site that missed it - the type system is an obligation-propagation machine; use it to carry the "handle this case" obligation to whoever must handle it.
- Convert untrusted input to your domain types at one boundary ("parse, don't validate"). Past that boundary, code holds parsed values and re-checking is dead weight. One conversion, one place errors are reported.
- Pick the loosest type that still lets every function be *total* - no throws, no panics, no "should never happen" on inputs the type allows. Strengthen a type only where a real failure would otherwise live, not for precision's own sake.
- Place obligations where they're handled best. If a callee could accept `T` instead of `T | null` and stay total, then every caller's null-check is waste - push the obligation to the party that can actually recover, usually by moving parsing up and the total function down.
- Skip wrapper types around primitives (`UserId`, `EmailString`) unless a real mix-up class has happened or is plausible - they are ceremony unless they prevent something.

## When reviewing

- Within already-parsed domain logic, a function that throws on an input its own signature allows: the model is wrong, not the caller. Flag it when a stronger model would prevent a concrete defect. Boundary parsers may reject untrusted input, and operations may return errors for external failures even when their inputs are valid.
- The same field validated in more than one layer: the boundary parse is missing. Flag one, delete the rest.
- Parallel nullable fields, overlapping boolean flags, stringly-typed status: all representable illegal states. Flag with the enum or product type that replaces them.
- A comment saying "should never happen": either it can (handle it) or the type should make it impossible (delete the check). Never let both survive.

## Micro-example

Before: `Booking(start: dt, end: dt, status: str)` - every caller checks `end > start` and spells the status right, some forget.
After: `Booking(start: dt, duration: PositiveDuration, status: BookingStatus)`, where `PositiveDuration` and `BookingStatus` are parsed once at the boundary - an invalid range or bad status cannot be constructed past it, and the downstream checks are deleted.

*Sources: Alexis King - "The Unreasonable Effectiveness of Constructive Data Modeling" (SSW 2026) · "Parse, Don't Validate" - https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/*
