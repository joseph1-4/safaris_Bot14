"""Phase 6: a small in-memory, per-client-IP request limiter.

Deliberately not a third-party package (e.g. slowapi) -- this app runs as
a single process with no shared cache, so an in-memory dict is correct
for what's actually deployed and keeps the dependency list unchanged.
It will not coordinate across multiple worker processes; revisit if this
is ever run with more than one.
"""

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from app import config

_request_log: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_limiter() -> None:
    """Test-only: clear all tracked request history."""
    _request_log.clear()


def enforce_rate_limit(request: Request) -> None:
    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window_start = now - config.RATE_LIMIT_WINDOW_SECONDS

    timestamps = _request_log[client_ip]
    while timestamps and timestamps[0] < window_start:
        timestamps.popleft()

    if len(timestamps) >= config.RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please slow down and try again shortly.",
        )

    timestamps.append(now)
