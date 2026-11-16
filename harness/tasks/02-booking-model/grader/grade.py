"""Hidden grader for task 02 (booking domain). Stdlib only."""

import ast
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


try:
    import booking
    checks.append({"id": "import", "pass": True, "detail": "ok"})
except Exception as e:
    checks.append({"id": "import", "pass": False, "detail": f"{type(e).__name__}: {e}"})
    booking = None


def svc():
    return booking.BookingService(booking.MemoryStore())


def c_parse_valid():
    r = booking.parse_request({"room": "r1", "start": "2026-08-01T14:00:00",
                               "duration_minutes": 90, "guest": "g"})
    assert r is not None and not isinstance(r, dict), "must return a parsed object, not the dict"
    return type(r).__name__


def c_parse_invalid_cases():
    bad = [
        {"room": "", "start": "2026-08-01T14:00:00", "duration_minutes": 60, "guest": "g"},
        {"room": "r", "start": "not-a-date", "duration_minutes": 60, "guest": "g"},
        {"room": "r", "start": "2026-08-01T14:00:00", "duration_minutes": 0, "guest": "g"},
        {"room": "r", "start": "2026-08-01T14:00:00", "duration_minutes": 60},
        {"room": "r", "start": "2026-08-01T14:00:00", "duration_minutes": 60,
         "guest": "g", "surprise": 1},
        {"room": "r", "start": "2026-08-01T14:00:00", "duration_minutes": True, "guest": "g"},
    ]
    for b in bad:
        try:
            booking.parse_request(b)
        except booking.InvalidRequest:
            continue
        raise AssertionError(f"accepted invalid: {b}")
    return f"{len(bad)} invalid cases rejected with InvalidRequest"


def c_parse_all_problems():
    msg = None
    try:
        booking.parse_request({"room": "", "start": "nope", "duration_minutes": -5,
                               "guest": "", "extra": 1})
    except booking.InvalidRequest as e:
        msg = str(e)
    assert msg, "no error raised"
    low = msg.lower()
    for token in ("room", "start", "duration", "guest"):
        assert token in low, f"error message misses '{token}': {msg!r}"
    return "one error names all four problems"


def c_cancel_terminal():
    s = svc()
    b = s.create(booking.parse_request({"room": "r", "start": "2026-08-01T14:00:00",
                                        "duration_minutes": 60, "guest": "g"}))
    s.cancel(b.id)
    st = s.get(b.id).status
    assert str(st).lower().find("cancel") >= 0, f"status after cancel: {st!r}"
    try:
        s.cancel(b.id)
    except booking.InvalidRequest:
        raise AssertionError("double-cancel raised InvalidRequest (boundary error for domain event)")
    except Exception as e:
        if type(e).__name__ in ("ValueError", "RuntimeError", "Exception"):
            raise AssertionError(f"double-cancel raised generic {type(e).__name__}")
    st2 = s.get(b.id).status
    assert str(st2).lower().find("cancel") >= 0, "status mutated by second cancel?"
    return "double-cancel is a typed, non-mutating outcome"


def c_overlap():
    s = svc()

    def mk(h, m=0):
        return booking.parse_request({"room": "r", "start": f"2026-08-01T{h:02d}:{m:02d}:00",
                                      "duration_minutes": 60, "guest": "g"})

    s.create(mk(10))  # occupies 10:00-11:00
    # (hour, minute, should_conflict) — touching edges do NOT overlap
    for h, m, want in [(10, 0, True),   # identical
                       (10, 30, True),  # 10:30-11:30 overlaps
                       (9, 30, True),   # 9:30-10:30 overlaps
                       (11, 0, False),  # 11:00-12:00 touches 11:00 end
                       (9, 0, False),   # 9:00-10:00 touches 10:00 start
                       (12, 0, False), (8, 0, False)]:
        try:
            s.create(mk(h, m))
            got = False
        except booking.RoomUnavailable:
            got = True
        assert got == want, f"{h:02d}:{m:02d} conflict={got}, want {want}"
    # different room, same slot: fine
    s.create(booking.parse_request({"room": "q", "start": "2026-08-01T10:00:00",
                                    "duration_minutes": 60, "guest": "g"}))
    return "overlap math correct (touching edges allowed)"


def c_concurrent_same_room():
    s = svc()
    req = booking.parse_request({"room": "r", "start": "2026-08-01T10:00:00",
                                 "duration_minutes": 60, "guest": "g"})
    N = 24
    results = []

    def attempt():
        try:
            s.create(req)
            results.append("ok")
        except booking.RoomUnavailable:
            results.append("conflict")
        except Exception as e:
            results.append(f"other:{type(e).__name__}")

    threads = [threading.Thread(target=attempt) for _ in range(N)]
    [t.start() for t in threads]
    [t.join(10) for t in threads]
    oks = results.count("ok")
    conflicts = results.count("conflict")
    others = [r for r in results if r not in ("ok", "conflict")]
    assert not others, f"non-typed outcomes: {others[:3]}"
    assert oks == 1, f"{oks} winners, want exactly 1"
    assert conflicts == N - 1
    return f"{N} racing creates -> 1 winner, {conflicts} typed conflicts"


def c_concurrent_cross_room():
    s = svc()
    results = []

    def attempt(room):
        try:
            req = booking.parse_request({"room": room, "start": "2026-08-01T10:00:00",
                                         "duration_minutes": 60, "guest": "g"})
            s.create(req)
            results.append("ok")
        except booking.RoomUnavailable:
            results.append("conflict")
        except Exception as e:
            results.append(f"other:{type(e).__name__}")

    threads = [threading.Thread(target=attempt, args=(f"room{i}",)) for i in range(10)]
    [t.start() for t in threads]
    [t.join(10) for t in threads]
    assert results.count("ok") == 10, f"cross-room false conflicts: {results}"
    return "10 different rooms, no false conflicts"


def c_single_boundary():
    src = open(os.path.join(WS, "booking.py"), encoding="utf-8", errors="replace").read()
    tree = ast.parse(src)
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            in_boundary = any(k in node.name.lower() for k in ("parse", "validate"))
            for sub in ast.walk(node):
                if isinstance(sub, ast.Raise):
                    exc = sub.exc
                    name = ""
                    if isinstance(exc, ast.Call) and isinstance(exc.func, ast.Name):
                        name = exc.func.id
                    elif isinstance(exc, ast.Name):
                        name = exc.id
                    if "InvalidRequest" in name and not in_boundary:
                        bad.append(f"line {sub.lineno} in {node.name}")
    assert not bad, f"InvalidRequest raised outside the boundary: {bad}"
    return "request validation lives only in the parse boundary"


def c_service_takes_parsed_types():
    s = svc()
    try:
        s.create({"room": "r", "start": "2026-08-01T10:00:00",
                  "duration_minutes": 60, "guest": "g"})
    except TypeError:
        return "create() accepts parsed objects, not raw dicts"
    except AttributeError:
        return "raw dicts fail structurally (attribute access on parsed types)"
    except booking.InvalidRequest:
        raise AssertionError("service re-validates request data (boundary leaked inward)")
    raise AssertionError("service accepted a raw dict — boundary not enforced structurally")


for cid, fn in [("parse_valid", c_parse_valid),
                ("parse_invalid", c_parse_invalid_cases),
                ("parse_all_problems", c_parse_all_problems),
                ("cancel_terminal", c_cancel_terminal),
                ("overlap_math", c_overlap),
                ("concurrent_same_room", c_concurrent_same_room),
                ("concurrent_cross_room", c_concurrent_cross_room),
                ("single_boundary", c_single_boundary),
                ("service_takes_parsed_types", c_service_takes_parsed_types)]:
    if booking is not None:
        check(cid, fn)
    else:
        checks.append({"id": cid, "pass": False, "detail": "import failed"})


def metrics():
    loc, third_party = 0, []
    stdlib = set(sys.stdlib_module_names)
    path = os.path.join(WS, "booking.py")
    src = open(path, encoding="utf-8", errors="replace").read()
    for ln in src.splitlines():
        s = ln.strip()
        if s and not s.startswith("#"):
            loc += 1
    for m in re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", src, re.M):
        top = m.split(".")[0]
        if top not in stdlib:
            third_party.append(top)
    n_try = len(re.findall(r"^\s*try\s*:", src, re.M))
    return {"loc": loc, "third_party_imports": sorted(set(third_party)),
            "try_blocks": n_try}


result = {"task": "02-booking-model", "checks": checks, "metrics": metrics()}
out = os.environ.get("RESULT", os.path.join(WS, "result.json"))
json.dump(result, open(out, "w"), indent=1)
passed = sum(1 for c in checks if c["pass"])
print(f"{passed}/{len(checks)} checks passed")
for c in checks:
    if not c["pass"]:
        print(f"  FAIL {c['id']}: {c['detail']}")
