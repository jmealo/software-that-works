"""Authoritative user store. Slow on purpose; can be down."""

import threading
import time


class AuthorityDown(Exception):
    """The authority is unreachable."""


class UserAuthority:
    """Single source of truth for user records.

    get_user: ~50 ms. update_user: authoritative write.
    Set .down = True to simulate an outage of the whole service.
    """

    def __init__(self, users=None):
        self._users = dict(users or {})
        self._lock = threading.Lock()
        self.down = False
        self.get_calls = 0
        self.update_calls = 0

    def get_user(self, uid):
        with self._lock:
            self.get_calls += 1
        time.sleep(0.05)
        if self.down:
            raise AuthorityDown("user service unreachable")
        with self._lock:
            if uid not in self._users:
                raise KeyError(uid)
            return dict(self._users[uid])

    def update_user(self, uid, **fields):
        time.sleep(0.05)
        if self.down:
            raise AuthorityDown("user service unreachable")
        with self._lock:
            self._users.setdefault(uid, {})
            self._users[uid].update(fields)
            return dict(self._users[uid])

    def _raw(self, uid):
        """Test-only peek (no counters, no sleep, no down check)."""
        return dict(self._users.get(uid))
