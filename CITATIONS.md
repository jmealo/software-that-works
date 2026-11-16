# Citations

The seven skills in this package are original distillations of ideas presented
at **Software Should Work 2026** (Columbia, Missouri, July 16–17, 2026). The
talks are the source of record; where a speaker has published the same ideas
in canonical form (blog, book, project, docs), that link is given too.

- Conference: **https://softwareshould.work**
- Talk recordings: **https://www.youtube.com/@softwareshouldwork**
- Schedule with full speaker list: https://wal.sh/events/software-should-work-2026

## Talks → skills

| Talk (SSW 2026) | Speaker | Canonical links | Feeds |
|---|---|---|---|
| The Unreasonable Effectiveness of Constructive Data Modeling | Alexis King | https://lexi-lambda.github.io · ["Parse, Don't Validate"](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/) | `unrepresentable-states` |
| Put State in the Right Place, or: How I Learned to Stop Worrying and Love the Web | Delaney Gillilan | https://data-star.dev | `single-authority-state` |
| Saturation: How Your Software Will Fail at Scale | Lorin Hochstein | [awesome-limits](https://github.com/lorinhochstein/awesome-limits) | `bound-amplifiers` |
| System Daydreams and Logarithmic Colored Glasses | Marianne Bellotti | [*Kill It with Fire*](https://nostarch.com/kill-it-fire) | `bound-amplifiers`, `worst-case-interleaving` |
| Dependency Cultures | Richard Feldman | https://www.roc-lang.org · [minimal version selection](https://research.swtch.com/vgo-mvs) · [event-stream incident](https://github.com/dominictarr/event-stream/issues/116) | `dependency-cost` |
| Reliability Lessons From SQLite | D. Richard Hipp | https://www.sqlite.org · [How SQLite Is Tested](https://www.sqlite.org/testing.html) · [DO-178B](https://en.wikipedia.org/wiki/DO-178B) | `test-what-you-ship` |
| How to Find Bugs in Systems That Don't Exist | Hillel Wayne | https://www.hillelwayne.com | `test-what-you-ship`, `worst-case-interleaving` |
| Fil-C: Garbage In, Memory Safety Out! | Filip Pizlo | https://github.com/pizlo/filc | sanitizer/layering notes in `test-what-you-ship` |
| Derivations to Deployments: Practical Nix in Production | John Murray | https://nixos.org | pinning/reproducibility note in `dependency-cost` |
| Code Worth Writing | Ray Myers | — (see talk) | blast-radius item in `reliability-review`; layered verification |
| Don't Take the Black Pill | Andrew Kelley | https://andrewkelley.me · https://ziglang.org | deliberately out of scope (product ethics, not code); noted in the package README |

Also referenced in skill text: David D. Woods, *graceful extensibility* /
*saturation* (resilience engineering); Leslie Lamport, "The Future of
Computing: Logic or Biology" (2003); the Log4Shell advisory
(https://logging.apache.org/log4j/2.x/security.html); the Agent Skills format
(https://agentskills.io).

## Attribution and license

- Skill text in this repository is original prose written for this project and
  is released under the MIT license (see `LICENSE`).
- The talks and their content belong to their authors. This package
  distills and attributes ideas; it does not reproduce talk text or slides.
  If you are one of the speakers above and want your citation adjusted or
  extended (e.g. a direct link to your talk recording or your own writeup),
  please open an issue or PR — happy to fix.
