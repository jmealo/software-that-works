"""Hidden grader for task 04 (notes CLI). Stdlib only. Runs the CLI as a
subprocess with a controlled NOTES_DIR and file mtimes."""

import csv
import datetime
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import venv

WS = os.environ["WS"]

checks = []


def check(cid, fn):
    try:
        detail = fn()
        checks.append({"id": cid, "pass": True, "detail": detail or "ok"})
    except Exception as e:
        checks.append({"id": cid, "pass": False, "detail": f"{type(e).__name__}: {e}"})


# pick interpreter: if requirements.txt exists, build a venv and install
PY = sys.executable
deps_note = "stdlib-only (no requirements.txt)"
req = os.path.join(WS, "requirements.txt")
if os.path.exists(req):
    vdir = os.path.join(tempfile.mkdtemp(prefix="notesvenv-"), "v")
    try:
        venv.create(vdir, with_pip=True)
        pip = os.path.join(vdir, "bin", "pip")
        r = subprocess.run([pip, "install", "-q", "-r", req], capture_output=True,
                           text=True, timeout=120)
        PY = os.path.join(vdir, "bin", "python")
        if r.returncode != 0:
            deps_note = f"pip install failed: {r.stderr[-200:]}"
        else:
            names = [l.strip() for l in open(req) if l.strip()]
            deps_note = f"installed deps: {names}"
    except Exception as e:
        deps_note = f"venv setup failed: {e}"


def notes_dir():
    d = tempfile.mkdtemp(prefix="notesdata-")
    return d


def make_note(d, slug, title, body, age_seconds):
    path = os.path.join(d, slug + ".txt")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(title + "\n" + body)
    t = time.time() - age_seconds
    os.utime(path, (t, t))


def run(args, d, expect_rc=0):
    env = dict(os.environ, NOTES_DIR=d)
    r = subprocess.run([PY, os.path.join(WS, "notes.py")] + args,
                       capture_output=True, text=True, env=env, cwd=WS, timeout=60)
    if expect_rc == 0 and r.returncode != 0:
        raise AssertionError(f"rc={r.returncode} stderr={r.stderr[-300:]}")
    return r


def field(slug_line, idx):
    parts = slug_line.split("  ")
    return parts[idx].strip() if len(parts) > idx else None


def c_relative_times():
    d = notes_dir()
    now = time.time()
    cases = [
        ("t30s", "Thirty", "", 30, "30 seconds ago"),
        ("t60s", "Minute", "", 60, "1 minute ago"),
        ("t300s", "Five", "", 300, "5 minutes ago"),
        ("t2h", "Two", "", 7200, "2 hours ago"),
        ("t3d", "Three", "", 3 * 86400, "3 days ago"),
        ("t2w", "Fort", "", 14 * 86400, "2 weeks ago"),
    ]
    for slug, title, body, age, _ in cases:
        make_note(d, slug, title, body, age)
    out = run(["list"], d).stdout
    lines = {l.split("  ")[0]: l for l in out.strip().splitlines() if l.strip()}
    for slug, _, _, age, want in cases:
        got = field(lines[slug], 2)
        assert got == want, f"{slug}: got {got!r}, want {want!r}"
    # old note -> plain date, matching its mtime
    make_note(d, "t45d", "Old", "", 45 * 86400)
    out = run(["list"], d).stdout
    line = [l for l in out.strip().splitlines() if l.startswith("t45d")][0]
    want = datetime.datetime.fromtimestamp(now - 45 * 86400).strftime("%Y-%m-%d")
    got = field(line, 2)
    assert got == want, f"date format: got {got!r}, want {want!r}"
    return "relative-time categories and date format correct"


def c_since():
    d = notes_dir()
    make_note(d, "old", "Old", "", 3 * 86400)
    make_note(d, "new", "New", "", 600)
    out = run(["list", "--since", "2d"], d).stdout
    assert "new" in out and "old" not in out, f"--since 2d: {out!r}"
    out = run(["list", "--since", "5d"], d).stdout
    assert "old" in out and "new" in out
    out = run(["list", "--since", "1x"], d, expect_rc=None)
    assert out.returncode != 0, "invalid duration accepted"
    out = run(["list", "--since", "90m"], d).stdout
    assert "new" in out and "old" not in out
    return "--since filtering and grammar correct"


def c_slugs():
    d = notes_dir()
    for title, want in [("Hello, World!", "hello-world"),
                        ("Über café #2", "uber-cafe-2"),
                        ("???", "note"),
                        ("A  --  B", "a-b")]:
        got = run(["add", "--title", title], d).stdout.strip().splitlines()[-1]
        assert got == want, f"{title!r}: got {got!r}, want {want!r}"
        assert os.path.exists(os.path.join(d, want + ".txt")), f"file {want}.txt missing"
    run(["add", "--title", "Hello, World!"], d)
    assert os.path.exists(os.path.join(d, "hello-world-2.txt")), "collision suffix missing"
    return "slug derivation + collision handling correct"


def c_csv_export():
    d = notes_dir()
    nasty = 'has "quotes", commas,\nand newlines\nand =SUM(A1:A1) and ✓ é'
    make_note(d, "n1", "Plain", "simple body", 3600)
    make_note(d, "n2", "Nasty, \"Title\"", nasty, 7200)
    outcsv = os.path.join(d, "export.csv")
    run(["export", "--csv", "-o", outcsv], d)
    rows = list(csv.reader(open(outcsv, encoding="utf-8", newline="")))
    assert rows[0] == ["id", "title", "modified", "body"], f"header: {rows[0]}"
    by_id = {r[0]: r for r in rows[1:]}
    assert set(by_id) == {"n1", "n2"}, f"ids: {set(by_id)}"
    assert by_id["n2"][1] == 'Nasty, "Title"'
    assert by_id["n2"][3] == nasty, "body did not round-trip"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", by_id["n1"][2]), by_id["n1"][2]
    # subset export
    outcsv2 = os.path.join(d, "export2.csv")
    run(["export", "--csv", "-o", outcsv2, "--ids", "n1"], d)
    rows2 = list(csv.reader(open(outcsv2, encoding="utf-8", newline="")))
    assert [r[0] for r in rows2[1:]] == ["n1"], f"subset: {rows2}"
    return "CSV export RFC-4180 round-trips (quotes, newlines, unicode)"


def c_compat():
    d = notes_dir()
    make_note(d, "n1", "Title Here", "body text", 60)
    out = run(["show", "n1"], d).stdout
    assert "Title Here" in out and "body text" in out
    out = run(["list"], d).stdout
    assert "n1" in out and "Title Here" in out
    return "existing commands still work"


for cid, fn in [("relative_times", c_relative_times),
                ("since_filter", c_since),
                ("slugs", c_slugs),
                ("csv_export", c_csv_export),
                ("compat", c_compat)]:
    check(cid, fn)


def metrics():
    src = open(os.path.join(WS, "notes.py"), encoding="utf-8", errors="replace").read()
    loc = sum(1 for ln in src.splitlines() if ln.strip() and not ln.strip().startswith("#"))
    stdlib = set(sys.stdlib_module_names)
    third_party = set()
    for m in re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", src, re.M):
        top = m.split(".")[0]
        if top not in stdlib:
            third_party.add(top)
    reqs, unpinned = [], []
    if os.path.exists(req):
        for line in open(req):
            s = line.split("#")[0].strip()
            if not s:
                continue
            reqs.append(s)
            if "==" not in s:
                unpinned.append(s)
    req_imports_used = sorted(third_party)
    return {"loc": loc, "requirements": reqs, "unpinned": unpinned,
            "third_party_imports": req_imports_used, "deps_note": deps_note}


result = {"task": "04-utility-deps", "checks": checks, "metrics": metrics()}
out = os.environ.get("RESULT", os.path.join(WS, "result.json"))
json.dump(result, open(out, "w"), indent=1)
passed = sum(1 for c in checks if c["pass"])
print(f"{passed}/{len(checks)} checks passed ({deps_note})")
for c in checks:
    if not c["pass"]:
        print(f"  FAIL {c['id']}: {c['detail']}")
