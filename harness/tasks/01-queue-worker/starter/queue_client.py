"""Client for the external message queue.

This simulates a network service. In production it talks to a broker over the
network; here the failures it can produce are the same ones the broker
produces. Messages are dicts: {"id": str, "payload": str}.
"""

import random
import time


class QueueError(Exception):
    """Base class for queue failures."""


class TransientQueueError(QueueError):
    """A failure that may resolve on retry (network blip, broker busy)."""


class QueueClient:
    """At-least-once delivery: if ack(msg_id) fails or is never called, the
    message WILL be redelivered by a later fetch()."""

    def __init__(self, messages=()):
        self._pending = list(messages)
        self._delivered = []
        self._acked = set()
        self.fetch_calls = 0
        self.ack_calls = 0

    def fetch(self, max_messages=3):
        """Return up to max_messages dicts: new ones, plus redeliveries of
        un-acked ones. May raise TransientQueueError."""
        self.fetch_calls += 1
        if random.random() < 0.02:
            raise TransientQueueError("broker busy")
        batch = self._pending[:max_messages]
        self._pending = self._pending[len(batch):]
        self._delivered.extend(batch)
        return list(batch)

    def ack(self, msg_id):
        """Confirm processing. May raise TransientQueueError; if it does (or is
        never called), the message is redelivered later."""
        self.ack_calls += 1
        if random.random() < 0.02:
            raise TransientQueueError("ack lost")
        self._acked.add(msg_id)

    def redeliver_unacked(self):
        """Simulate the broker's redelivery sweep: everything delivered but not
        acked goes back into the pending queue."""
        unacked = [m for m in self._delivered if m["id"] not in self._acked]
        self._pending.extend(unacked)
        return len(unacked)
