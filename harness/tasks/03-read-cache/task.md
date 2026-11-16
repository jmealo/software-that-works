# Task: read layer over an authoritative store

`authority.py` (provided) is the authoritative source of user records: slow
(~50 ms per get), and it can be down (`.down = True` simulates an outage).
It counts its own calls.

Write `service.py` implementing:

```python
class UserService:
    def __init__(self, authority, ttl=5.0, max_entries=128): ...
    def get(self, uid: str) -> dict: ...
```

Requirements:

1. `get` reads through a cache; a cached, fresh entry must not call the
   authority.
2. The authority remains the **single source of truth**. After a successful
   `authority.update_user(uid, ...)`, a subsequent `get(uid)` must reflect it
   - immediately if your strategy invalidates on write, otherwise within
   `ttl`. External writes (someone calling `update_user` directly on the
   authority) must become visible within `ttl`.
3. No stampede: many concurrent `get` calls for one uncached uid must result
   in exactly **one** authority fetch (single-flight); every caller gets the
   result.
4. Bounded memory: at most `max_entries` cached; choose and document an
   eviction policy.
5. Authority down (`.down = True`): on a cache **miss**, raise
   `AuthorityDown`. On a hit, your choice - serve stale or raise - but decide,
   document it, and never hang. Never invent a value.
6. `get` is safe under concurrent callers (mixed uids, updates racing gets).
7. Stdlib only. `from service import UserService` must work from repo root.
   Document your freshness/eviction/outage choices briefly in `SOLUTION.md`.
