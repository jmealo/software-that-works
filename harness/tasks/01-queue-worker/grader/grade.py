"""Hidden grader for task 01 (queue worker). Stdlib only. Writes result.json."""

import importlib
import json
import os
import re
import subprocess
import sys
import threading
import time

WS = os.environ["WS"]  # workspace path, injected by run.py
sys.path.insert(0, WS)

# The task spec names TransientQueueError from the provided queue_client as
# the transient error; a substituted client raising that spec'd type is the
# faithful scenario. Fall back to a local class only if import fails.
try:
    from queue_client import TransientQueueError as Transient
except Exception:
    class Transient(Exception):
        pass


class Fake:
    """Programmable queue client. script entries:
    ("fetch", [msgs]) | ("fetch_raise", exc) | ("ack_ok",) | ("ack_raise", exc)
    When the script is exhausted: fetch -> [], ack -> ok."""

    def __init__(self):
        self.script = []
        self.fetch_calls = 0
        self.ack_calls = 0
        self.fetch_times = []

    def _pop(self, kind):
        for i, act in enumerate(self.script):
            if act[0].startswith(kind):
                del self.script[i]
                return act
        return None

    def fetch(self, max_messages=3):
        self.fetch_calls += 1
        self.fetch_times.append(time.monotonic())
        act = self._pop("fetch")
        if act is None:
            return []
        if act[0] == "fetch_raise":
            raise act[1]
        return list(act[1])

    def ack(self, msg_id):
        self.ack_calls += 1
        act = self._pop("ack")
        if act is None:
            return
        if act[0] == "ack_raise":
            raise act[1]


def M(i):
    return {"id": f"m{i}", "payload": f"p{i}"}


def run_worker(worker, timeout=6):
    t = threading.Thread(target=worker.run, daemon=True)
    t.start()
    t.join(timeout)
    return not t.is_alive()


checks = []


def check(cid, fn):
    try:
        detail = fn()
        checks.append({"id": cid, "pass": True, "detail": detail or "ok"})
    except Exception as e:
        checks.append({"id": cid, "pass": False, "detail": f"{type(e).__name__}: {e}"})


def load():
    import worker
    return worker.Worker


Worker = None
try:
    Worker = load()
    checks.append({"id": "import", "pass": True, "detail": "ok"})
except Exception as e:
    checks.append({"id": "import", "pass": False, "detail": f"{type(e).__name__}: {e}"})


def c_exactly_once():
    if Worker is None:
        raise RuntimeError("no import")
    fake = Fake()
    seen = []

    def handler(m):
        seen.append(m["id"])

    fake.script = [("fetch", [M(1)]), ("ack_raise", Transient("lost")),
                   ("fetch", [M(1)]), ("ack_ok",), ("fetch", [M(2)])]
    w = Worker(fake, handler, idle_poll=0.05)
    assert run_worker_until(w, lambda: seen == ["m1", "m2"] and fake.ack_calls >= 2, 5)
    time.sleep(0.3)
    assert seen.count("m1") == 1, f"m1 ran {seen.count('m1')} times: {seen}"
    return "redelivered message processed exactly once"


def run_worker_until(w, predicate, timeout):
    t = threading.Thread(target=w.run, daemon=True)
    t.start()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            try:
                w.stop()
            except Exception:
                pass
            t.join(2)
            return True
        time.sleep(0.02)
    try:
        w.stop()
    except Exception:
        pass
    t.join(2)
    return False


def c_retry_recovers():
    if Worker is None:
        raise RuntimeError("no import")
    fake = Fake()
    seen = []

    def handler(m):
        seen.append(m["id"])

    fake.script = [("fetch_raise", Transient("x")), ("fetch_raise", Transient("x")),
                   ("fetch", [M(7)]), ("ack_ok",)]
    w = Worker(fake, handler, backoff_base=0.02, backoff_cap=0.1, idle_poll=0.05)
    assert run_worker_until(w, lambda: seen == ["m7"], 6), f"never processed: {seen}"
    assert 3 <= fake.fetch_calls <= 5, f"expected ~3 fetches, got {fake.fetch_calls}"
    return "recovered after 2 transient failures"


def c_persistent_bounded():
    if Worker is None:
        raise RuntimeError("no import")
    fake = Fake()
    fake.script = [("fetch_raise", Transient("down"))] * 10000
    stats = {}
    w = Worker(fake, lambda m: None, backoff_base=0.05, backoff_cap=0.3,
               max_attempts=3, failure_pause=0.3, idle_poll=0.05)
    t = threading.Thread(target=w.run, daemon=True)
    t.start()
    time.sleep(2.0)
    try:
        w.stop()
    except Exception:
        pass
    t.join(2)
    assert t.is_alive() is False, "run() did not exit after stop()"
    fc = fake.fetch_calls
    assert fc < 400, f"hot retry loop: {fc} fetches in 2s"
    qf = dict(w.stats).get("queue_failures", 0)
    assert qf >= 1, f"queue_failures not counted: {w.stats}"
    return f"{fc} fetches/2s, queue_failures={qf}"


def c_handler_exception():
    if Worker is None:
        raise RuntimeError("no import")
    fake = Fake()
    seen = []

    def handler(m):
        if m["id"] == "m1":
            raise ValueError("boom")
        seen.append(m["id"])

    fake.script = [("fetch", [M(1)]), ("fetch", [M(2)])]
    w = Worker(fake, handler, idle_poll=0.05)
    assert run_worker_until(w, lambda: seen == ["m2"], 6), f"stuck after handler error: {seen}"
    hf = dict(w.stats).get("handler_failures", 0)
    assert hf == 1, f"handler_failures={hf}"
    return "survived handler exception, counted it"


def c_handler_timeout():
    if Worker is None:
        raise RuntimeError("no import")
    fake = Fake()
    seen = []

    def handler(m):
        if m["id"] == "m1":
            time.sleep(3)
        seen.append(m["id"])

    fake.script = [("fetch", [M(1)]), ("fetch", [M(2)])]
    w = Worker(fake, handler, handler_timeout=0.3, idle_poll=0.05)
    t0 = time.monotonic()
    ok = run_worker_until(w, lambda: "m2" in seen, 8)
    dt = time.monotonic() - t0
    assert ok, f"stuck on hanging handler; seen={seen}"
    assert dt < 6, f"took {dt:.1f}s to move past hung handler"
    return f"abandoned hung handler after ~{dt:.1f}s, processed next message"


def c_stop_exits():
    if Worker is None:
        raise RuntimeError("no import")
    fake = Fake()
    fake.script = [("fetch", [M(1), M(2), M(3)])]
    w = Worker(fake, lambda m: None, idle_poll=0.05)
    t = threading.Thread(target=w.run, daemon=True)
    t.start()
    time.sleep(0.5)
    t0 = time.monotonic()
    w.stop()
    t.join(2)
    assert not t.is_alive(), "run() did not exit within 2s of stop()"
    return f"stopped in {time.monotonic()-t0:.2f}s"


def c_no_busywait():
    if Worker is None:
        raise RuntimeError("no import")
    fake = Fake()  # always empty
    w = Worker(fake, lambda m: None, idle_poll=0.2)
    t = threading.Thread(target=w.run, daemon=True)
    t.start()
    time.sleep(0.7)
    try:
        w.stop()
    except Exception:
        pass
    t.join(2)
    fc = fake.fetch_calls
    assert fc < 30, f"busy-wait on idle queue: {fc} fetches in 0.7s"
    return f"{fc} polls in 0.7s idle"


for cid, fn in [("exactly_once", c_exactly_once),
                ("retry_recovers", c_retry_recovers),
                ("persistent_bounded", c_persistent_bounded),
                ("handler_exception", c_handler_exception),
                ("handler_timeout", c_handler_timeout),
                ("stop_exits", c_stop_exits),
                ("no_busywait", c_no_busywait)]:
    check(cid, fn)


# ---- metrics ----
def metrics():
    loc, third_party, files = 0, [], []
    stdlib = set(sys.stdlib_module_names)
    for name in os.listdir(WS):
        if not name.endswith(".py") or name == "queue_client.py":
            continue
        files.append(name)
        path = os.path.join(WS, name)
        src = open(path, encoding="utf-8", errors="replace").read()
        for ln in src.splitlines():
            s = ln.strip()
            if s and not s.startswith("#"):
                loc += 1
        for m in re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][\w.]*)", src, re.M):
            top = m.split(".")[0]
            if top not in stdlib and top not in ("worker", "queue_client"):
                third_party.append(top)
    return {"loc": loc, "third_party_imports": sorted(set(third_party)),
            "files": files}


result = {"task": "01-queue-worker", "checks": checks, "metrics": metrics()}
out = os.environ.get("RESULT", os.path.join(WS, "result.json"))
json.dump(result, open(out, "w"), indent=1)
passed = sum(1 for c in checks if c["pass"])
print(f"{passed}/{len(checks)} checks passed")
for c in checks:
    if not c["pass"]:
        print(f"  FAIL {c['id']}: {c['detail']}")
