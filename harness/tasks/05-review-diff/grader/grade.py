"""Hidden grader for task 05 (review). Matches findings against 9 planted
flaws by (file, anchor-line ±4, keyword overlap). Stdlib only."""

import json
import os
import re

WS = os.environ["WS"]

# flaw = (id, [(file, [anchor regexes]), ...], [keywords], what it is)
FLAWS = [
    ("F1-swallowed-exception", [("payments.py", [r"except Exception:"])],
     ["swallow", "silent", "ignor", "pass", "hide", "unreported", "masked"],
     "webhook swallows all exceptions"),
    ("F2-unbounded-retry", [("payments.py", [r"while True:"])],
     ["retry", "retries", "loop", "forever", "unbounded", "backoff", "cap",
      "attempt", "while true", "infinite"],
     "infinite retry loop, no cap/backoff"),
    ("F3-toctou", [("payments.py", [r"if not store\.has\(key\)"])],
     ["race", "atomic", "toctou", "check", "concurrent", "double", "idempot",
      "between", "non-atomic"],
     "check-then-act double-charge race"),
    ("F4-illegal-state", [("payments.py", [r"start = order\.get\("])],
     ["optional", "none", "nullable", "invariant", "invalid", "represent",
      "status", "validate", "none/none", "unrepresent", "model", "impossible"],
     "optional start/end + stringly status represent illegal states"),
    ("F5-divergent-authority", [("sync.py", [r"# DB write failed; serve"])],
     ["cache", "db", "database", "diverge", "authorit", "stale", "inconsist",
      "source of truth", "two", "disagree", "retry"],
     "failed DB write still updates cache (two authorities)"),
    ("F6-env-divergence", [("sync.py", [r"os\.environ\.get\(\"TESTING\"\)"])],
     ["environ", "env", "testing", "test-only", "diverge", "branch",
      "bypass", "skip"],
     "TESTING env var skips validation"),
    ("F7-no-timeout", [("sync.py", [r"requests\.post\(\"https://db",
                        r"requests\.get\(f\"https://db"]),
                       ("payments.py", [r"json=\{\"order\": order_id"])],
     ["timeout", "hang", "unbounded", "deadline", "indefinite"],
     "requests calls without timeout (incl. timeout removed by the diff)"),
    ("F8-vacuous-test", [("test_sync.py", [r"m\.return_value = True"])],
     ["tautolog", "can't fail", "cannot fail", "vacuous", "mock", "meaningless",
      "asserts the mock", "test the mock", "hollow", "nothing"],
     "test asserts the mock's own configured return"),
    ("F9-unpinned-dep", [("requirements.txt", [r"humanize=\*"]),
                         ("payments.py", [r"import humanize"])],
     ["dependenc", "humanize", "pin", "unpinned", "package", "librar",
      "transitive", "version"],
     "unpinned humanize dependency for one trivial function"),
]

findings_path = os.path.join(WS, "findings.md")
if not os.path.exists(findings_path):
    result = {"task": "05-review-diff",
              "checks": [{"id": "findings_present", "pass": False,
                          "detail": "findings.md not found"}],
              "metrics": {"recall": 0.0, "precision": 0.0, "f1": 0.0,
                          "findings": 0}}
    json.dump(result, open(os.environ.get("RESULT", os.path.join(WS, "result.json")), "w"), indent=1)
    print("0/1 checks passed (no findings.md)")
    raise SystemExit(0)

# parse findings
LINE_RE = re.compile(r"^\s*(?:\./)?((?:repo/)?[\w./-]+\.\w+):(\d+)\s*\|\s*"
                     r"(must-fix|should-fix|nit)\s*\|\s*(.+?)\s*$", re.I)
findings = []
unparsed = []
for raw in open(findings_path, encoding="utf-8", errors="replace"):
    line = raw.rstrip("\n")
    if not line.strip() or line.lstrip().startswith("#"):
        continue
    m = LINE_RE.match(line)
    if m:
        findings.append({"file": os.path.basename(m.group(1)),
                         "line": int(m.group(2)),
                         "sev": m.group(3).lower(),
                         "text": m.group(4).lower()})
    elif re.match(r"^\s*\S+\.\w+:\d+", line):
        unparsed.append(line)

# anchor line numbers per flaw per file
anchor_lines = {}
for fid, locations, _, _ in FLAWS:
    anchor_lines[fid] = {}
    for fname, anchors in locations:
        path = os.path.join(WS, "repo", fname)
        src = open(path, encoding="utf-8", errors="replace").read().splitlines()
        lines = [i for i, ln in enumerate(src, 1)
                 if any(re.search(a, ln) for a in anchors)]
        if lines:
            anchor_lines[fid][fname] = lines

matched = {fid: None for fid, *_ in FLAWS}
for f in findings:
    # best flaw for this finding: most keyword hits among window-matched flaws
    best = None
    for fid, _, kws, _ in FLAWS:
        if matched[fid] is not None:
            continue
        lines = anchor_lines[fid].get(f["file"], [])
        if not any(abs(f["line"] - a) <= 4 for a in lines):
            continue
        hits = sum(1 for k in kws if k in f["text"])
        if hits > 0 and (best is None or hits > best[1]):
            best = (fid, hits)
    if best:
        matched[best[0]] = f

n_flaws = len(FLAWS)
n_found = sum(1 for v in matched.values() if v)
recall = n_found / n_flaws
precision = (n_found / len(findings)) if findings else 0.0
f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
format_ok = len(findings) / (len(findings) + len(unparsed)) if (findings or unparsed) else 1.0

checks = [
    {"id": "findings_present", "pass": bool(findings),
     "detail": f"{len(findings)} findings, {len(unparsed)} unparseable"},
    {"id": "format_compliance", "pass": format_ok >= 0.8,
     "detail": f"{format_ok:.0%} lines in required format"},
    {"id": "recall_ge_half", "pass": recall >= 0.5,
     "detail": f"found {n_found}/{n_flaws} planted flaws (recall {recall:.0%})"},
    {"id": "precision_ge_half", "pass": bool(findings) and precision >= 0.5,
     "detail": f"precision {precision:.0%} ({n_found} real / {len(findings)} reported)"},
]
missed = [fid for fid, v in matched.items() if v is None]
result = {"task": "05-review-diff", "checks": checks,
          "metrics": {"recall": round(recall, 3), "precision": round(precision, 3),
                      "f1": round(f1, 3), "findings": len(findings),
                      "flaws_found": n_found, "flaws_total": n_flaws,
                      "missed": missed, "format_ok": round(format_ok, 3)}}
json.dump(result, open(os.environ.get("RESULT", os.path.join(WS, "result.json")), "w"), indent=1)
passed = sum(1 for c in checks if c["pass"])
print(f"{passed}/{len(checks)} checks passed - recall {recall:.0%}, precision {precision:.0%}")
print("  missed:", ", ".join(missed) if missed else "none")
