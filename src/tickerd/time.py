from __future__ import annotations

import time
from datetime import UTC, datetime
from math import floor
from threading import Event
from typing import Protocol


class Clock(Protocol):
    def now(self) -> datetime:
        """Return timezone-aware UTC-ish wall-clock time."""

    def sleep(self, seconds: float) -> None:
        """Sleep for at most seconds."""

    def monotonic(self) -> float:
        """Return elapsed seconds unaffected by wall-clock adjustments."""

    def wait(self, seconds: float, wake: Event) -> None:
        """Wait at most seconds, returning promptly when wake is set."""


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)

    def sleep(self, seconds: float) -> None:
        time.sleep(max(0.0, seconds))

    def monotonic(self) -> float:
        return time.monotonic()

    def wait(self, seconds: float, wake: Event) -> None:
        wake.wait(max(0.0, seconds))


def datetime_to_ms(value: datetime) -> int:
    return int(value.timestamp() * 1000)


def ms_to_datetime(value: int) -> datetime:
    return datetime.fromtimestamp(value / 1000, tz=UTC)


def next_tick_boundary_ms(now_ms: int, tick_interval_ms: int) -> int:
    return floor(now_ms / tick_interval_ms) * tick_interval_ms + tick_interval_ms


def reconcile_boundary_ms(now_ms: int, reconcile_interval_ms: int) -> int:
    return floor(now_ms / reconcile_interval_ms) * reconcile_interval_ms


def reconcile_due(
    now_ms: int,
    reconcile_interval_ms: int,
    last_reconcile_boundary_ms: int | None,
) -> tuple[bool, int]:
    boundary = reconcile_boundary_ms(now_ms, reconcile_interval_ms)
    return last_reconcile_boundary_ms is None or boundary > last_reconcile_boundary_ms, boundary


def next_scheduled_tick_after_cycle_end(cycle_end_ms: int, tick_interval_ms: int) -> int:
    """Return one future boundary. Missed boundaries are collapsed, not replayed."""

    return next_tick_boundary_ms(cycle_end_ms, tick_interval_ms)
