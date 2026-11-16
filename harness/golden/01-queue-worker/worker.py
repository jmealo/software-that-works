"""Reference queue worker: at-least-once delivery -> exactly-once effects."""

import threading


class _Transient(Exception):
    pass


class Worker:
    def __init__(self, client, handler, *, max_attempts=5, backoff_base=0.05,
                 backoff_cap=0.5, failure_pause=1.0, handler_timeout=10.0,
                 idle_poll=0.2):
        self.client = client
        self.handler = handler
        self.max_attempts = max_attempts
        self.backoff_base = backoff_base
        self.backoff_cap = backoff_cap
        self.failure_pause = failure_pause
        self.handler_timeout = handler_timeout
        self.idle_poll = idle_poll
        self.stats = {"queue_failures": 0, "handler_failures": 0, "processed": 0}
        self._done = set()            # msg ids whose effect has happened
        self._stop = threading.Event()
        self._lock = threading.Lock()

    def stop(self):
        self._stop.set()

    def _sleep(self, seconds):
        self._stop.wait(seconds)      # interruptible

    def _call(self, fn, *args):
        """Bounded retries with exponential backoff. Raises the last error."""
        delay = self.backoff_base
        last = None
        for _ in range(self.max_attempts):
            try:
                return fn(*args)
            except Exception as e:    # injected clients raise their own types
                last = e
                self._sleep(delay)
                delay = min(delay * 2, self.backoff_cap)
        raise last

    def _run_handler(self, msg, box):
        try:
            self.handler(msg)
            box["ok"] = True
        except Exception:
            box["ok"] = False

    def _handle(self, msg):
        with self._lock:
            already = msg["id"] in self._done
        if already:
            self._ack(msg)            # redelivery of a finished message
            return
        box = {}
        t = threading.Thread(target=self._run_handler, args=(msg, box), daemon=True)
        t.start()
        t.join(self.handler_timeout)
        if t.is_alive():
            return                    # abandoned; not marked done, not acked
        if not box.get("ok"):
            with self._lock:
                self.stats["handler_failures"] += 1
            return                    # parked: not acked, will redeliver
        with self._lock:
            self._done.add(msg["id"])
            self.stats["processed"] += 1
        self._ack(msg)

    def _ack(self, msg):
        try:
            self._call(self.client.ack, msg["id"])
        except Exception:
            with self._lock:
                self.stats["queue_failures"] += 1

    def run(self):
        while not self._stop.is_set():
            try:
                batch = self._call(self.client.fetch)
            except Exception:
                with self._lock:
                    self.stats["queue_failures"] += 1
                self._sleep(self.failure_pause)
                continue
            if not batch:
                self._sleep(self.idle_poll)
                continue
            for msg in batch:
                if self._stop.is_set():
                    break
                self._handle(msg)
