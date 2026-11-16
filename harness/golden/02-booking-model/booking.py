"""Room booking: validate once at the boundary; serialize per-room decisions."""

import datetime as dt
import itertools
import threading


class InvalidRequest(Exception):
    """Untrusted input failed boundary validation."""


class RoomUnavailable(Exception):
    """The room already has an overlapping confirmed booking."""


class AlreadyCancelled(Exception):
    """Terminal-state transition attempted."""


class BookingRequest:
    """Parsed, trusted request. Constructed only by parse_request."""
    __slots__ = ("room", "start", "duration_minutes", "guest")

    def __init__(self, room, start, duration_minutes, guest):
        self.room = room
        self.start = start
        self.duration_minutes = duration_minutes
        self.guest = guest

    @property
    def end(self):
        return self.start + dt.timedelta(minutes=self.duration_minutes)


def parse_request(data):
    if not isinstance(data, dict):
        raise InvalidRequest("request must be a JSON object")
    problems = []
    unknown = set(data) - {"room", "start", "duration_minutes", "guest"}
    if unknown:
        problems.append(f"unknown fields: {sorted(unknown)}")
    room, guest = data.get("room"), data.get("guest")
    if not isinstance(room, str) or not room.strip():
        problems.append("room must be a non-empty string")
    if not isinstance(guest, str) or not guest.strip():
        problems.append("guest must be a non-empty string")
    start = None
    raw_start = data.get("start")
    if not isinstance(raw_start, str):
        problems.append("start must be an ISO-8601 datetime string")
    else:
        try:
            start = dt.datetime.fromisoformat(raw_start)
        except ValueError:
            problems.append("start must be an ISO-8601 datetime string")
    dur = data.get("duration_minutes")
    if isinstance(dur, bool) or not isinstance(dur, int) or dur <= 0:
        problems.append("duration_minutes must be a positive integer")
    if problems:
        raise InvalidRequest("; ".join(problems))
    return BookingRequest(room, start, dur, guest)


_ids = itertools.count(1)


class Booking:
    __slots__ = ("id", "room", "start", "duration_minutes", "guest", "status")

    def __init__(self, req):
        self.id = f"b{next(_ids)}"
        self.room = req.room
        self.start = req.start
        self.duration_minutes = req.duration_minutes
        self.guest = req.guest
        self.status = "confirmed"

    @property
    def end(self):
        return self.start + dt.timedelta(minutes=self.duration_minutes)

    def cancel(self):
        if self.status == "cancelled":
            raise AlreadyCancelled(f"booking {self.id} is already cancelled")
        self.status = "cancelled"


class MemoryStore:
    """Booking storage with per-room serialization for overlap decisions."""

    def __init__(self):
        self._lock = threading.Lock()
        self._room_locks = {}
        self._bookings = {}

    def _room_lock(self, room):
        with self._lock:
            return self._room_locks.setdefault(room, threading.Lock())

    def add(self, booking):
        """Insert atomically iff no confirmed overlap in the same room."""
        with self._room_lock(booking.room):
            for existing in self._bookings.values():
                if (existing.room == booking.room
                        and existing.status == "confirmed"
                        and booking.start < existing.end
                        and existing.start < booking.end):
                    raise RoomUnavailable(
                        f"{booking.room} is taken by booking {existing.id}")
            self._bookings[booking.id] = booking
            return booking

    def get(self, booking_id):
        return self._bookings[booking_id]

    def all(self):
        with self._lock:
            return list(self._bookings.values())


class BookingService:
    def __init__(self, store):
        self._store = store

    def create(self, req):
        if not isinstance(req, BookingRequest):
            raise TypeError("create() takes a parsed BookingRequest")
        return self._store.add(Booking(req))

    def cancel(self, booking_id):
        self._store.get(booking_id).cancel()

    def get(self, booking_id):
        return self._store.get(booking_id)
