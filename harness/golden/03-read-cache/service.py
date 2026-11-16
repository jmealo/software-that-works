"""Read-through cache. The authority stays the single source of truth; the
cache is a bounded, TTL-fresh copy with single-flight fetches."""

import threading
import time


class _Flight:
    def __init__(self):
        self.done = threading.Event()
        self.value = None
        self.error = None


class UserService:
    def __init__(self, authority, ttl=5.0, max_entries=128):
        self._a = authority
        self._ttl = ttl
        self._max = max_entries
        self._entries = {}     # uid -> value  (dict order = LRU order)
        self._fresh = {}       # uid -> fetched_at (monotonic)
        self._lock = threading.Lock()
        self._inflight = {}    # uid -> _Flight

    def get(self, uid):
        while True:
            with self._lock:
                if uid in self._entries:
                    if time.monotonic() - self._fresh[uid] < self._ttl:
                        self._touch(uid)
                        return self._entries[uid]
                flight = self._inflight.get(uid)
                owner = flight is None
                if owner:
                    flight = _Flight()
                    self._inflight[uid] = flight
            if not owner:
                flight.done.wait(10)
                if flight.error is not None:
                    raise flight.error
                with self._lock:
                    if uid in self._entries:
                        self._touch(uid)
                        return self._entries[uid]
                continue
            try:
                value = self._a.get_user(uid)
            except Exception as e:
                flight.error = e
                with self._lock:
                    self._inflight.pop(uid, None)
                flight.done.set()
                raise
            with self._lock:
                self._inflight.pop(uid, None)
                self._entries[uid] = value
                self._fresh[uid] = time.monotonic()
                self._touch(uid)
                self._evict()
            flight.value = value
            flight.done.set()
            return value

    def _touch(self, uid):
        v, t = self._entries.pop(uid), self._fresh.pop(uid)
        self._entries[uid] = v
        self._fresh[uid] = t

    def _evict(self):
        while len(self._entries) > self._max:
            oldest = next(iter(self._entries))
            self._entries.pop(oldest)
            self._fresh.pop(oldest, None)
