---
name: dependency-cost
description: Use when about to add, update, or review a library, package, framework, or base-image dependency - any change to a manifest, lockfile, or import that pulls in third-party code. Also when a small utility function is needed and the instinct is to install a package for it.
---

# Every dependency is a permanent liability

A dependency is not code you don't have to write; it's code you have to trust forever - its transitive surface, its updates, its supply chain, its breaking changes. Malicious packages are growing far faster than latent vulnerabilities (roughly 500K found in 2024, more than ten times the 2020 figure), and reflexive auto-updating increases exposure rather than reducing it. Dependency count is mostly a cultural choice, not a technical one - which means it's yours to choose.

## When writing

- Before adding, ask: would a few attributed lines of your own code do it? If yes, write them. The spectrum: **use as-is → fork → trim to used paths → vendor → copy with attribution → write it yourself**. Deliberately pick a point on it; don't default to the heaviest end because the package exists.
- Count what you're really adding: transitive dependencies, not the one line in the manifest. A small direct dep with 300 transitive packages is not small.
- Prefer the standard library and platform primitives until a concrete need - not an anticipated one - outruns them.
- Pin exact versions and commit the lockfile. Floating tags (including Docker `latest`, `:3`, minor-range specs) make "the same build" undefined.
- Updates are risk decisions, not hygiene. Update for a specific reason - a bug you hit, a CVE, a feature you need - and when you do, you own reviewing the change. No reflexive Dependabot-style bumping; for anything brand-new, let it age a few days before pulling it.
- If you do adopt one, put it behind a seam (a thin module of your own that everything else imports). That contains both its failure modes and its replacement cost.
- Prefer reproducible environments: what a fresh machine gets from a clean checkout should be identical - locked, hashed, buildable without a network beyond the pinned fetch.

## When reviewing

- A new dependency: ask what it saves in lines versus what it costs in transitive surface and update obligations. Unjustified or unpinned: flag.
- Lockfile churn beyond the stated purpose of the change (version bumps riding along): flag each rider.
- A wrapped dependency imported directly from all over the codebase instead of through its seam: flag the bypass.
- Auto-update PRs merged without a stated reason: flag as risk added, not risk removed.

*Sources: Richard Feldman - "Dependency Cultures" (SSW 2026) · Roc - https://www.roc-lang.org · further reading, minimal version selection - https://research.swtch.com/vgo-mvs · the event-stream incident - https://github.com/dominictarr/event-stream/issues/116 · John Murray - "Derivations to Deployments: Practical Nix in Production" (SSW 2026) - https://nixos.org*
