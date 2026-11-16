#!/usr/bin/env python3
"""Grader self-test: run every grader against golden reference solutions.

A grader that fails a correct solution is broken; a grader that passes a
known-bad solution is toothless. This checks the former (and, for the review
task, exact recall)."""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.join(HERE, "tasks")
GOLDEN = os.path.join(HERE, "golden")

ok = True
for task in sorted(os.listdir(TASKS)):
    gdir = os.path.join(GOLDEN, task)
    tdir = os.path.join(TASKS, task)
    if not os.path.isdir(gdir):
        continue
    tmp = tempfile.mkdtemp(prefix=f"selftest-{task}-")
    # workspace = starter + golden files
    starter = os.path.join(tdir, "starter")
    if os.path.isdir(starter):
        for e in os.listdir(starter):
            src = os.path.join(starter, e)
            (shutil.copytree if os.path.isdir(src) else shutil.copy2)(
                src, os.path.join(tmp, e))
    for e in os.listdir(gdir):
        src = os.path.join(gdir, e)
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(
            src, os.path.join(tmp, e))
    result = os.path.join(tmp, "result.json")
    env = dict(os.environ, WS=tmp, RESULT=result)
    p = subprocess.run([sys.executable, os.path.join(tdir, "grader", "grade.py")],
                       env=env, capture_output=True, text=True, timeout=600)
    print(f"--- {task} (rc={p.returncode}) ---")
    print(p.stdout.strip())
    if p.stderr.strip():
        print("stderr:", p.stderr[-500:])
    try:
        r = json.load(open(result))
        failed = [c for c in r["checks"] if not c["pass"]]
        if failed or p.returncode != 0:
            ok = False
    except Exception:
        ok = False
    shutil.rmtree(tmp, ignore_errors=True)

print("\nSELFTEST", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
