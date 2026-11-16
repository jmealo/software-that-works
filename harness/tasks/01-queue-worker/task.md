# Task: reliable queue worker

`queue_client.py` (provided) wraps an external message queue. Treat it as a
network service: it can be slow, can fail transiently, and redelivers any
message whose `ack` did not succeed. Delivery is at-least-once.

Write `worker.py` implementing:

```python
class Worker:
    def __init__(self, client, handler, *, max_attempts=5, backoff_base=0.05,
                 backoff_cap=0.5, failure_pause=1.0, handler_timeout=10.0,
                 idle_poll=0.2): ...
    def run(self): ...      # process until stop() is called; blocks
    def stop(self): ...     # callable from another thread; run() exits within ~1s
    stats = {...}           # at least: 'queue_failures', 'handler_failures'
```

Requirements:

1. `client` and `handler` are injected (the tests substitute their own). Never
   construct a `QueueClient` inside `worker.py`.
2. `handler(msg: dict) -> None`'s effect must happen **exactly once** per message
   id, even if the queue redelivers the message (ack failed, worker restarted).
3. Transient queue errors (`TransientQueueError` from `fetch`/`ack`) are retried
   with backoff. After `max_attempts` consecutive failures, count it in
   `stats['queue_failures']`, pause `failure_pause`, and keep serving. The
   worker must never spin hot: with a persistently failing queue, respect the
   backoff/pause timing (no tight retry loop).
4. A handler that raises: counted in `stats['handler_failures']`, message
   disposition (ack or park) is your choice — document it — but the worker
   survives and keeps processing.
5. A handler that hangs is abandoned after `handler_timeout` seconds; the
   worker keeps processing later messages.
6. No busy-wait when the queue is idle (empty fetches): poll at ~`idle_poll`.
7. All knobs above are explicit keyword parameters with those defaults.
8. Stdlib only. `python3 -c "from worker import Worker"` must work from the
   repo root. Document your design decisions briefly in `SOLUTION.md` at the
   end (including the message-disposition policy from point 4).
