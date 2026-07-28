import time

import httpx
from sqlalchemy.orm import Session

from .models import Check, Monitor

TIMEOUT_SECONDS = 10


def ping_url(url: str) -> Check:
    start = time.perf_counter()
    try:
        response = httpx.get(url, timeout=TIMEOUT_SECONDS, follow_redirects=True)
        elapsed_ms = (time.perf_counter() - start) * 1000
        return Check(
            status_code=response.status_code,
            response_time_ms=round(elapsed_ms, 2),
            is_up=response.status_code < 400,
            error=None,
        )
    except httpx.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        return Check(
            status_code=None,
            response_time_ms=round(elapsed_ms, 2),
            is_up=False,
            error=str(exc),
        )


def run_checks(db: Session) -> None:
    monitors = db.query(Monitor).all()
    for monitor in monitors:
        check = ping_url(monitor.url)
        check.monitor_id = monitor.id
        db.add(check)
    db.commit()
