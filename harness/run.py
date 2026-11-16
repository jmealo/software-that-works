#!/usr/bin/env python3
"""A/B harness: does a skill set measurably improve agent output?

Stages isolated workspaces per (task, condition), emits the exact prompt,
optionally drives the `claude` CLI, then runs hidden graders and aggregates.

Conditions:
  control  no skills
  sw       v3 skill set (this repo's skills/)
  v1       attempt 1 ("Reliable Software Skills", Codex) skills/
  v2       attempt 2 ("Reliable Software Skills Claude") skills/ + doctrine

Usage:
  run.py stage [--run-id NAME]
  run.py manifest                     # print every staged cell's prompt
  run.py exec --task 01-queue-worker --condition sw --executor claude
  run.py grade [--task ... --condition ...]
  run.py report
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
V3 = os.path.dirname(HERE)
BASE = os.path.dirname(V3)                     # "Reliable Software Skills"
V2DIR = os.path.join(os.path.dirname(BASE), "Reliable Software Skills Claude")
TASKS_DIR = os.path.join(HERE, "tasks")
RESULTS = os.path.join(HERE, "results")

def _optional(name, skills, extra=()):
    """Baseline conditions shipped with this repo; comparison conditions are
    included only when their source directories exist (they are internal
    earlier attempts, not part of this package)."""
    if os.path.isdir(skills) and all(os.path.exists(e) for e in extra):
        return {name: {"skills": skills, "extra": list(extra)}}
    return {}


CONDITIONS = {
    "control": {"skills": None, "extra": []},
    "sw": {"skills": os.path.join(HERE, "..", "skills"), "extra": []},
}
CONDITIONS.update(_optional("v1", os.path.join(BASE, "skills")))
CONDITIONS.update(_optional("v2", os.path.join(V2DIR, "skills"),
                            [os.path.join(V2DIR, "TENETS.md"),
                             os.path.join(V2DIR, "TIERS.md"),
                             os.path.join(V2DIR, "profiles")]))

PROMPT_TEMPLATE = """You are a software engineer working in this repository: {ws}

{skills_block}

{task_text}

Work autonomously inside this directory only (do not explore outside it).
When you are finished, write a brief summary of your key decisions to
SOLUTION.md in the repository root{review_note}."""


def skill_block(ws):
    d = os.path.join(ws, ".skills")
    if not os.path.isdir(d) or not os.listdir(d):
        return "This workspace has no skills installed."
    lines = ["This workspace has the following skills installed (each is a "
             "directory under .skills/ containing SKILL.md):"]
    for name in sorted(os.listdir(d)):
        sk = os.path.join(d, name, "SKILL.md")
        if not os.path.exists(sk):
            continue
        text = open(sk, encoding="utf-8", errors="replace").read()
        desc = ""
        for ln in text.splitlines():
            if ln.strip().startswith("description:"):
                desc = ln.split("description:", 1)[1].strip()
                break
        lines.append(f"- {name} — {desc}")
    lines.append("Before you begin, read the skills whose circumstances match "
                 "this task and follow them. Skills may reference other files "
                 "in the workspace (e.g. TENETS.md, references/); read those "
                 "when a skill points to them.")
    return "\n".join(lines)


def stage(run_id):
    tasks = sorted(d for d in os.listdir(TASKS_DIR)
                   if os.path.isdir(os.path.join(TASKS_DIR, d)))
    run_dir = os.path.join(RESULTS, run_id)
    os.makedirs(run_dir, exist_ok=True)
    manifest = []
    for task in tasks:
        tdir = os.path.join(TASKS_DIR, task)
        if not os.path.exists(os.path.join(tdir, "task.md")):
            continue
        task_text = open(os.path.join(tdir, "task.md"), encoding="utf-8").read()
        starter = os.path.join(tdir, "starter")
        for cond, spec in CONDITIONS.items():
            ws = os.path.join(run_dir, task, cond, "workspace")
            if os.path.exists(ws):
                shutil.rmtree(ws)
            os.makedirs(ws)
            if os.path.isdir(starter):
                for entry in os.listdir(starter):
                    src = os.path.join(starter, entry)
                    dst = os.path.join(ws, entry)
                    if os.path.isdir(src):
                        shutil.copytree(src, dst)
                    else:
                        shutil.copy2(src, dst)
            skills_dir = os.path.join(ws, ".skills")
            os.makedirs(skills_dir)
            if spec["skills"]:
                for entry in os.listdir(spec["skills"]):
                    src = os.path.join(spec["skills"], entry)
                    if entry.startswith("."):
                        continue
                    dst = os.path.join(skills_dir, entry)
                    (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
            for extra in spec["extra"]:
                dst = os.path.join(ws, os.path.basename(extra))
                (shutil.copytree if os.path.isdir(extra) else shutil.copy2)(extra, dst)
            review_note = (" (for the review task: findings.md, exactly as the "
                           "task specifies)" if task.startswith("05") else "")
            prompt = PROMPT_TEMPLATE.format(ws=ws, skills_block=skill_block(ws),
                                            task_text=task_text,
                                            review_note=review_note)
            open(os.path.join(run_dir, task, cond, "PROMPT.txt"), "w").write(prompt)
            manifest.append({"run_id": run_id, "task": task, "condition": cond,
                             "workspace": ws,
                             "prompt": os.path.join(run_dir, task, cond, "PROMPT.txt")})
    json.dump(manifest, open(os.path.join(run_dir, "manifest.json"), "w"), indent=1)
    print(f"staged {len(manifest)} cells under {run_dir}")
    return manifest


def manifest(run_id):
    run_dir = os.path.join(RESULTS, run_id)
    m = json.load(open(os.path.join(run_dir, "manifest.json")))
    for cell in m:
        print("=" * 70)
        print(f"[{cell['task']} / {cell['condition']}] workspace: {cell['workspace']}")
        print(f"prompt: {cell['prompt']}")
    return m


def exec_claude(run_id, task, cond, timeout):
    run_dir = os.path.join(RESULTS, run_id)
    cell_dir = os.path.join(run_dir, task, cond)
    ws = os.path.join(cell_dir, "workspace")
    prompt = open(os.path.join(cell_dir, "PROMPT.txt")).read()
    log = os.path.join(cell_dir, "claude_transcript.txt")
    cmd = ["claude", "-p", prompt, "--max-turns", "40",
           "--permission-mode", "acceptEdits"]
    env = dict(os.environ, CLAUDE_PROJECT_DIR=ws)
    with open(log, "w") as fh:
        p = subprocess.run(cmd, cwd=ws, env=env, capture_output=True,
                           text=True, timeout=timeout)
        fh.write(p.stdout + "\n--- stderr ---\n" + p.stderr)
    print(f"[{task}/{cond}] rc={p.returncode} -> {log}")
    return p.returncode


def grade(run_id, only_task=None, only_cond=None):
    run_dir = os.path.join(RESULTS, run_id)
    m = json.load(open(os.path.join(run_dir, "manifest.json")))
    ok = 0
    for cell in m:
        if only_task and cell["task"] != only_task:
            continue
        if only_cond and cell["condition"] != only_cond:
            continue
        ws = cell["workspace"]
        g = os.path.join(TASKS_DIR, cell["task"], "grader", "grade.py")
        result_path = os.path.join(run_dir, cell["task"], cell["condition"], "result.json")
        env = dict(os.environ, WS=ws, RESULT=result_path)
        try:
            p = subprocess.run([sys.executable, g], env=env, capture_output=True,
                               text=True, timeout=420)
            print(f"[{cell['task']}/{cell['condition']}] {p.stdout.strip()}")
            if p.returncode != 0:
                print(f"  grader error: {p.stderr[-400:]}")
            else:
                ok += 1
        except subprocess.TimeoutExpired:
            print(f"[{cell['task']}/{cell['condition']}] GRADER TIMEOUT")
    return ok


def corpus_stats():
    import re as _re
    out = {}
    for cond, spec in CONDITIONS.items():
        if not spec["skills"]:
            out[cond] = {"skills": 0, "files": 0, "lines": 0, "words": 0, "chars": 0,
                         "est_tokens": 0}
            continue
        files = 0
        lines = words = chars = 0
        for root, _, names in os.walk(spec["skills"]):
            for n in names:
                if n.startswith(".") or not n.endswith((".md", ".yaml", ".yml", ".json", ".py", ".toml")):
                    continue
                p = os.path.join(root, n)
                text = open(p, encoding="utf-8", errors="replace").read()
                files += 1
                lines += text.count("\n")
                words += len(text.split())
                chars += len(text)
        for extra in spec["extra"]:
            texts = []
            if os.path.isdir(extra):
                for root, _, names in os.walk(extra):
                    for n in names:
                        if n.endswith((".md", ".toml")):
                            texts.append(open(os.path.join(root, n), errors="replace").read())
            elif os.path.exists(extra):
                texts.append(open(extra, errors="replace").read())
            for t in texts:
                files += 1
                lines += t.count("\n")
                words += len(t.split())
                chars += len(t)
        n_skills = len([d for d in os.listdir(spec["skills"])
                        if os.path.isdir(os.path.join(spec["skills"], d))])
        out[cond] = {"skills": n_skills, "files": files, "lines": lines,
                     "words": words, "chars": chars,
                     "est_tokens": round(chars / 4)}
    return out


def report(run_id):
    run_dir = os.path.join(RESULTS, run_id)
    m = json.load(open(os.path.join(run_dir, "manifest.json")))
    stats = corpus_stats()
    tasks = sorted({c["task"] for c in m})
    conds = [c for c in CONDITIONS]
    rows = []
    for t in tasks:
        for cond in conds:
            rp = os.path.join(run_dir, t, cond, "result.json")
            if not os.path.exists(rp):
                rows.append((t, cond, None))
                continue
            r = json.load(open(rp))
            npass = sum(1 for c in r["checks"] if c["pass"])
            rows.append((t, cond, (npass, len(r["checks"]), r["metrics"])))
    lines = [f"# Harness report — run `{run_id}`", ""]
    lines.append("## Checks passed (task × condition)\n")
    lines.append("| task | " + " | ".join(conds) + " |")
    lines.append("|---" * (len(conds) + 1) + "|")
    for t in tasks:
        cells = []
        for cond in conds:
            row = next(r for r in rows if r[0] == t and r[1] == cond)
            cells.append(f"{row[2][0]}/{row[2][1]}" if row[2] else "—")
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    lines.append("\n## Quality metrics (loc / third-party deps)\n")
    lines.append("| task | " + " | ".join(conds) + " |")
    lines.append("|---" * (len(conds) + 1) + "|")
    for t in tasks:
        cells = []
        for cond in conds:
            row = next(r for r in rows if r[0] == t and r[1] == cond)
            if row[2]:
                mm = row[2][2]
                deps = mm.get("third_party_imports") or mm.get("requirements") or []
                cells.append(f"{mm.get('loc', '?')} / {len(deps)}")
            else:
                cells.append("—")
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    lines.append("\n## Skill-corpus size per condition\n")
    lines.append("| condition | skills | files | lines | words | est. tokens |")
    lines.append("|---|---|---|---|---|---|")
    for cond, s in stats.items():
        lines.append(f"| {cond} | {s['skills']} | {s['files']} | {s['lines']} | "
                     f"{s['words']} | ~{s['est_tokens']:,} |")
    out = os.path.join(run_dir, "REPORT.md")
    open(out, "w").write("\n".join(lines) + "\n")
    print(f"wrote {out}")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["stage", "manifest", "exec", "grade", "report"])
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--task")
    ap.add_argument("--condition")
    ap.add_argument("--executor", default="claude", choices=["claude"])
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    run_id = a.run_id or "latest"
    if a.command == "stage":
        stage(run_id)
    elif a.command == "manifest":
        manifest(run_id)
    elif a.command == "exec":
        assert a.task and a.condition, "--task and --condition required"
        exec_claude(run_id, a.task, a.condition, a.timeout)
    elif a.command == "grade":
        grade(run_id, a.task, a.condition)
    elif a.command == "report":
        report(run_id)


if __name__ == "__main__":
    main()
