"""uuid7() returning standard library uuid.UUID objects (RFC 9562, version 7)."""
import os
import threading
import time
from uuid import UUID

_lock = threading.Lock()
_last_ms = 0
_counter = 0


def uuid7(timestamp=None, nanos=None):
    """Return a time-ordered version 7 UUID.

    timestamp: optional Unix time in seconds; nanos: optional extra nanoseconds.
    """
    global _last_ms, _counter
    if timestamp is not None:
        # An explicit time is used as given, outside the monotonic sequence.
        ms = int(timestamp) * 1000 + int(nanos or 0) // 1_000_000
        rand_a = int.from_bytes(os.urandom(2), "big") & 0xFFF
        return _build(ms, rand_a)
    ms = time.time_ns() // 1_000_000
    with _lock:
        if ms <= _last_ms:
            # Same or earlier millisecond: keep order by bumping a 12-bit counter.
            _counter += 1
            if _counter > 0xFFF:
                _last_ms += 1
                _counter = 0
            ms = _last_ms
        else:
            _last_ms = ms
            _counter = int.from_bytes(os.urandom(2), "big") & 0x7FF
        rand_a = _counter
    return _build(ms, rand_a)


def _build(ms, rand_a):
    rand_b = int.from_bytes(os.urandom(8), "big") & ((1 << 62) - 1)
    value = ((ms & ((1 << 48) - 1)) << 80) | (0x7 << 76) | (rand_a << 64) | (0b10 << 62) | rand_b
    return UUID(int=value)


__all__ = ["uuid7"]
