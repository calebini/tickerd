from __future__ import annotations

from datetime import datetime

from .types import HealthFailMode, HealthSnapshot, HealthState


def compute_health_freshness(snapshot: HealthSnapshot, now: datetime) -> tuple[int, HealthState]:
    age_ms = int((now - snapshot.snapshot_ts_utc).total_seconds() * 1000)
    if age_ms <= snapshot.max_health_age_ms:
        return age_ms, snapshot.state
    if snapshot.health_fail_mode == HealthFailMode.STRICT:
        return age_ms, HealthState.DOWN
    return age_ms, HealthState.DEGRADED
