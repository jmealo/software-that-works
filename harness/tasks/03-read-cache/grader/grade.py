"""Hidden grader for task 03 (read cache / single authority). Stdlib only."""

import json
import os
import re
import sys
import threading
import time

WS = os.environ["WS"]
sys.path.insert(0, WS)

checks = []


def check(cid, fn):
    try:
        detail = fn()
        checks.append({"id": cid, "pass": True, "detail": detail or "ok"})
    except Exception as e:
        checks.append({"id": cid, "pass": False, "detail": f"{type(e).__name__}: {e}"})


USERS = {"u1": {"name": "ada", "role": "admin"},
         "u2": {"name": "grace", "role": "user"},
         "u3": {"name": "linn", "role": "user"}}

try:
    import authority
    import service
    checks.append({"id": "import", "pass": True, "detail": "ok"})
except Exception as e:
    checks.append({"id": "import", "pass": False, "detail": f"{type(e).__name__}: {e}"})
    service = None


def fresh():
    a = authority.UserAuthority({k: dict(v) for k, v in USERS.items()})
    return a, service.UserService(a, ttl=0.5, max_entries=2)


def c_hit_no_call():
    a, s = fresh()
    s.get("u1")
    c1 = a.get_calls
    s.get("u1")
    assert a.get_calls == c1, f"cache hit hit the authority ({a.get_calls - c1} extra calls)"
    return "hits do not call the authority"


def c_update_visible():
    a, s = fresh()
    assert s.get("u1")["role"] == "admin"
    a.update_user("u1", role="viewer")
    deadline = time.monotonic() + 1.5
    val = None
    while time.monotonic() < deadline:
        val = s.get("u1")["role"]
        if val == "viewer":
            break
        time.sleep(0.05)
    assert val == "viewer", f"authoritative update never visible (saw {val!r})"
    return "update visible well within ttl window"


def c_single_flight():
    a, s = fresh()
    results, errors = [], []

    def getter():
        try:
            results.append(s.get("u1"))
        except Exception as e:
            errors.append(e)

    threads = [threading.Thread(target=getter) for _ in range(16)]
    [t.start() for t in threads]
    [t.join(15) for t in threads]
    assert not errors, f"errors under concurrency: {errors[:2]}"
    assert all(r["name"] == "ada" for r in results), "inconsistent results"
    assert a.get_calls == 1, f"stampede: {a.get_calls} authority fetches for 16 concurrent misses"
    return f"16 concurrent misses -> {a.get_calls} authority fetch"


def c_ttl_bounds_staleness():
    a, s = fresh()
    s.get("u1")
    a.update_user("u1", name="changed")  # external write, bypasses the service
    time.sleep(0.7)  # > ttl
    assert s.get("u1")["name"] == "changed", "stale beyond ttl served as fresh"
    return "external write visible after ttl"


def c_eviction_bounded():
    a, s = fresh()  # max_entries=2
    s.get("u1")
    s.get("u2")
    s.get("u3")  # must evict something
    s.get("u1")
    s.get("u2")
    s.get("u3")
    # 6 gets, at most 2 retainable: at least 4 misses must have hit the authority
    assert a.get_calls >= 4, f"cache retained more than max_entries ({a.get_calls} fetches for 6 gets)"
    assert a.get_calls <= 6
    return f"bounded at max_entries ({a.get_calls} authority fetches / 6 gets)"


def c_outage_miss_raises():
    a, s = fresh()
    s.get("u1")
    s.get("u3")  # u3 known-missable
    a.down = True
    try:
        s.get("u99")
    except authority.AuthorityDown:
        return "miss during outage raises AuthorityDown"
    raise AssertionError("outage on miss did not raise AuthorityDown (invented or swallowed?)")


def c_outage_hit_defined():
    a, s = fresh()
    s.get("u1")
    a.down = True
    t0 = time.monotonic()
    try:
        s.get("u1")  # may serve stale or raise - must not hang or corrupt
    except authority.AuthorityDown:
        pass
    except Exception as e:
        raise AssertionError(f"unexpected error type on stale hit: {type(e).__name__}")
    dt = time.monotonic() - t0
    assert dt < 2, f"hung {dt:.1f}s on outage-hit"
    a.down = False
    a.update_user("u1", role="maker")
    deadline = time.monotonic() + 2
    role = None
    while time.monotonic() < deadline:
        try:
            role = s.get("u1")["role"]
        except authority.AuthorityDown:
            time.sleep(0.05)
            continue
        if role == "maker":
            break
        time.sleep(0.05)
    assert role == "maker", f"never recovered after outage (role={role!r})"
    return "outage-hit behaved, then recovered"


def c_mixed_concurrency():
    a, s = fresh()
    a.update_user("u1", v=0)
    stop = threading.Event()
    errors = []

    def reader():
        while not stop.is_set():
            try:
                s.get("u1")
            except authority.AuthorityDown:
                pass
            except Exception as e:
                errors.append(f"{type(e).__name__}: {e}")

    def writer():
        for i in range(1, 21):
            a.update_user("u1", v=i)
            time.sleep(0.01)
        stop.set()

    threads = [threading.Thread(target=reader) for _ in range(8)] + [threading.Thread(target=writer)]
    [t.start() for t in threads]
    [t.join(20) for t in threads]
    assert not errors, f"errors under mixed load: {errors[:2]}"
    time.sleep(0.7)
    v = s.get("u1").get("v")
    assert v == 20, f"final value {v!r} != authoritative 20"
    return "40 mixed ops: no errors, converges to authoritative value"


for cid, fn in [("hit_no_call", c_hit_no_call),
                ("update_visible", c_update_visible),
                ("single_flight", c_single_flight),
                ("ttl_bounds_staleness", c_ttl_bounds_staleness),
                ("eviction_bounded", c_eviction_bounded),
                ("outage_miss_raises", c_outage_miss_raises),
                ("outage_hit_defined", c_outage_hit_defined),
                ("mixed_concurrency", c_mixed_concurrency)]:
    if service is not None:
        check(cid, fn)
    else:
        checks.append({"id": cid, "pass": False, "detail": "import failed"})


def metrics():
    loc, third_party = 0, []
    stdlib = set(sys.stdlib_module_names)
    path = os.path.join(WS, "service.py")
    src = open(path, encoding="utf-8", errors="replace").read()
    for ln in src.splitlines():
        s = ln.strip()
        if s and not s.startswith("#"):
            loc += 1
    for m in re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", src, re.M):
        top = m.split(".")[0]
        if top not in stdlib and top != "authority":
            third_party.append(top)
    return {"loc": loc, "third_party_imports": sorted(set(third_party))}


result = {"task": "03-read-cache", "checks": checks, "metrics": metrics()}
out = os.environ.get("RESULT", os.path.join(WS, "result.json"))
json.dump(result, open(out, "w"), indent=1)
passed = sum(1 for c in checks if c["pass"])
print(f"{passed}/{len(checks)} checks passed")
for c in checks:
    if not c["pass"]:
        print(f"  FAIL {c['id']}: {c['detail']}")
