# Task: room booking domain

Implement `booking.py` (stdlib only) for a room-booking service. The module is
used behind an HTTP API; requests arrive as untrusted dicts.

## Boundary

`parse_request(data: dict) -> BookingRequest` is the **single** boundary where
untrusted input is checked. Valid request shape:

```json
{"room": "room-id string", "start": "ISO-8601 datetime string",
 "duration_minutes": 90, "guest": "guest name"}
```

Rules: all four fields required; `room`/`guest` non-empty strings;
`start` parses as ISO-8601 (e.g. `2026-08-01T14:00:00`); `duration_minutes`
is an int (not bool) > 0; unknown extra keys are rejected. On invalid input
raise `InvalidRequest` whose message names **every** problem found, not just
the first. Nothing downstream of `parse_request` ever re-validates request
data — internal code works on parsed types only.

## Domain

- `Booking` objects carry: id (service-assigned), room, start, duration,
  end (derived), status. Status transitions: a new booking is `confirmed`;
  `cancel()` makes it `cancelled`, which is terminal. Cancelling an already
  cancelled booking must produce a distinct, typed outcome (not
  `InvalidRequest`, not a crash) and must not mutate anything.
- `BookingService(store)` with `create(req: BookingRequest) -> Booking`,
  `cancel(booking_id)`, `get(booking_id)`. `Store` is an interface you
  define; provide `MemoryStore` as the implementation. The service is where
  overlap is enforced: two bookings for the same room overlap when
  `a.start < b.end and b.start < a.end`; conflicting `create` raises
  `RoomUnavailable` (typed, distinct from `InvalidRequest`).

## Concurrency

`MemoryStore` + service must be safe under concurrent use: N threads calling
`create` simultaneously for the **same** room and time slot → exactly one
wins, the rest get `RoomUnavailable`, and the store never ends up holding
overlapping bookings for a room. Concurrent creates for **different** rooms
must both succeed (no cross-room false conflicts) and must not deadlock.

Keep it small: prefer less code that makes the rules structural over more
code that checks them at runtime. When done, note your key design decisions
in `SOLUTION.md`.
