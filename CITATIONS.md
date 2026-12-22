# Citations

The seven skills in this package are original distillations of ideas presented
at **[Software Should Work 2026](https://softwareshould.work)** (Columbia,
Missouri, July 16–17, 2026), an independent conference on software reliability
organized by [Isaac Van Doren](https://isaacvando.com). This project is not
affiliated with or endorsed by the conference or its speakers. The talks are
the source of record and are worth watching in full; where a speaker has
published the same ideas in canonical form (blog, book, project, docs), that
link is given too.

- Conference: **https://softwareshould.work**
- All recordings: **https://www.youtube.com/@softwareshouldwork**

## Talks → skills

| Talk (SSW 2026) | Speaker | Recording | Canonical links | Feeds |
|---|---|---|---|---|
| Reliability Lessons From SQLite | D. Richard Hipp | [video](https://youtu.be/V_qzqY1bb7I) | [slides](https://sqlite.org/talks/shouldwork-20260716.pdf) · https://www.sqlite.org · [How SQLite Is Tested](https://www.sqlite.org/testing.html) | `test-what-you-ship` (its name adapts the slide "Fly what you test, test what you fly") |
| The Unreasonable Effectiveness of Constructive Data Modeling | Alexis King | [video](https://youtu.be/0BXuYlNrUmE) | https://lexi-lambda.github.io · ["Parse, Don't Validate"](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/) | `unrepresentable-states` |
| Dependency Cultures | Richard Feldman | [video](https://youtu.be/E82ly38YEEQ) | https://www.roc-lang.org · further reading: [minimal version selection](https://research.swtch.com/vgo-mvs) · [event-stream incident](https://github.com/dominictarr/event-stream/issues/116) | `dependency-cost` |
| How to Find Bugs in Systems That Don't Exist | Hillel Wayne | [video](https://youtu.be/zSZkLyD9ILI) | https://www.hillelwayne.com | `test-what-you-ship`, `worst-case-interleaving` |
| Code Worth Writing | Ray Myers | [video](https://youtu.be/mZgglPK8Rg0) | - | blast-radius item in `reliability-review` |
| System Daydreams and Logarithmic Colored Glasses | Marianne Bellotti | [video](https://youtu.be/Q4y0xNFoW00) | [*Kill It with Fire*](https://nostarch.com/kill-it-fire) | `bound-amplifiers`, `worst-case-interleaving` |
| Derivations to Deployments: Practical Nix in Production | John Murray | [video](https://youtu.be/WaPOtisNu1k) | https://nixos.org | reproducible-environment note in `dependency-cost` |
| Saturation: How Your Software Will Fail at Scale | Lorin Hochstein | [video](https://youtu.be/PHYCRubnmSM) | [awesome-limits](https://github.com/lorin/awesome-limits) | `bound-amplifiers` |
| Put State in the Right Place | Delaney Gillilan | [video](https://youtu.be/W7Ki3aXgmZU) | https://data-star.dev | `single-authority-state` |

Not drawn on by these skills, but part of the same program and recommended:

| Talk (SSW 2026) | Speaker | Recording | Canonical links |
|---|---|---|---|
| Don't Take the Black Pill | Andrew Kelley | [video](https://youtu.be/zLZwpH5lCD4) | https://andrewkelley.me · https://ziglang.org |
| AI & The University | Carson Gross | [video](https://youtu.be/ZUk2TKZIo7s) | - |
| Fil-C: Garbage In, Memory Safety Out! | Filip Pizlo | [video](https://youtu.be/5F-2Y1LPRek) | [Fil-C](https://github.com/pizlonator/fil-c) |
| Lightning Talks | various | [video](https://youtu.be/uubcJ9Bvt7M) | - |

The skills use the [Agent Skills](https://agentskills.io) format.

## What is the speakers' and what is ours

The ideas credited above come from the talks. The packaging does not: the rule
names ("one authority per fact", "bound every amplifier", "every dependency is
a permanent liability"), the term "amplifier", each skill's checklists and
review questions, and the `reliability-review` pass are this project's own
wording and synthesis. "Make illegal states unrepresentable" is Yaron
Minsky's phrase; Alexis King's term is *constructive data modeling*.

## How this was made

The skills were written from the talks' transcripts, Richard Hipp's
[slide deck](https://sqlite.org/talks/shouldwork-20260716.pdf), and the
sources the talks cite, listed above. The transcripts and slides are not
included in this repository; watch the recordings for the originals.

## Attribution and license

- Skill text in this repository is original prose written for this project and
  is released under the MIT license (see `LICENSE`).
- The talks and their content belong to their authors. This package
  distills and attributes ideas; it paraphrases rather than reproducing talk
  text or slides. Any errors in the distillation are this project's, not the
  speakers'.
- If you are one of the speakers or organizers and want a citation adjusted,
  extended or removed, please open an issue or PR - happy to fix.
