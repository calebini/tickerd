from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping

from .types import EventSummaryMode, HealthFailMode, ReconnectStrategy


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class TickerdConfig:
    tick_interval_ms: int = 1000
    reconcile_interval_ms: int = 5000
    max_work_items_per_tick: int = 100
    max_reconcile_batches_per_tick: int = 1
    max_health_age_ms: int = 5000
    health_fail_mode: HealthFailMode = HealthFailMode.STRICT
    health_emit_interval_ms: int = 1000
    shutdown_grace_ms: int = 3000
    lock_timeout_ms: int = 1500
    owner_stale_after_ms: int = 60000
    owner_heartbeat_interval_ms: int = 1000
    reconnect_strategy: ReconnectStrategy = ReconnectStrategy.FIXED
    reconnect_backoff_ms: int = 100
    reconnect_max_attempts: int = 3
    reconnect_max_backoff_ms: int | None = None
    max_consecutive_fatal_cycles: int = 3
    event_summary_mode: EventSummaryMode = EventSummaryMode.MEANINGFUL
    event_log_max_bytes: int = 10 * 1024 * 1024
    event_log_backup_count: int = 5
    safety_reason_max_bytes: int = 2048
    terminal_stderr_max_bytes: int = 4096

    def __post_init__(self) -> None:
        positive_fields = {
            "tick_interval_ms": self.tick_interval_ms,
            "reconcile_interval_ms": self.reconcile_interval_ms,
            "max_work_items_per_tick": self.max_work_items_per_tick,
            "max_reconcile_batches_per_tick": self.max_reconcile_batches_per_tick,
            "max_health_age_ms": self.max_health_age_ms,
            "health_emit_interval_ms": self.health_emit_interval_ms,
            "shutdown_grace_ms": self.shutdown_grace_ms,
            "lock_timeout_ms": self.lock_timeout_ms,
            "owner_stale_after_ms": self.owner_stale_after_ms,
            "owner_heartbeat_interval_ms": self.owner_heartbeat_interval_ms,
            "reconnect_backoff_ms": self.reconnect_backoff_ms,
            "reconnect_max_attempts": self.reconnect_max_attempts,
            "max_consecutive_fatal_cycles": self.max_consecutive_fatal_cycles,
            "event_log_max_bytes": self.event_log_max_bytes,
            "safety_reason_max_bytes": self.safety_reason_max_bytes,
            "terminal_stderr_max_bytes": self.terminal_stderr_max_bytes,
        }
        for name, value in positive_fields.items():
            if type(value) is not int or value <= 0:
                raise ConfigError(f"{name} must be a positive integer")
        if self.safety_reason_max_bytes < 2:
            raise ConfigError("safety_reason_max_bytes must be >= 2")
        if self.terminal_stderr_max_bytes < 179:
            raise ConfigError("terminal_stderr_max_bytes must be >= 179 (including newline)")
        if not isinstance(self.event_log_backup_count, int) or self.event_log_backup_count < 1:
            raise ConfigError("event_log_backup_count must be >= 1")
        try:
            EventSummaryMode(self.event_summary_mode)
        except ValueError as exc:
            raise ConfigError("event_summary_mode must be meaningful|verbose") from exc
        if self.reconnect_strategy == ReconnectStrategy.EXPONENTIAL_CAPPED:
            if self.reconnect_max_backoff_ms is None or self.reconnect_max_backoff_ms <= 0:
                raise ConfigError("reconnect_max_backoff_ms must be positive for exponential_capped")


def load_config_from_env(
    env: Mapping[str, str] | None = None,
    *,
    prefix: str = "TICKERD_",
    defaults: TickerdConfig | None = None,
) -> TickerdConfig:
    """Load config from a service-specific prefix such as TICKERD_, KINFLOW_, or FOREMAN_."""

    env = env or os.environ
    defaults = defaults or TickerdConfig()
    normalized_prefix = prefix if prefix.endswith("_") else f"{prefix}_"

    def get(name: str) -> str | None:
        return env.get(f"{normalized_prefix}{name}")

    def int_value(name: str, current: int | None) -> int | None:
        raw = get(name)
        if raw is None or raw == "":
            return current
        try:
            return int(raw)
        except ValueError as exc:
            raise ConfigError(f"{normalized_prefix}{name} must be an integer") from exc

    health_fail_mode = HealthFailMode(get("HEALTH_FAIL_MODE") or defaults.health_fail_mode.value)
    reconnect_strategy = ReconnectStrategy(get("RECONNECT_STRATEGY") or defaults.reconnect_strategy.value)
    event_summary_mode = EventSummaryMode(get("EVENT_SUMMARY_MODE") or defaults.event_summary_mode.value)

    return TickerdConfig(
        tick_interval_ms=int_value("TICK_INTERVAL_MS", defaults.tick_interval_ms),
        reconcile_interval_ms=int_value("RECONCILE_INTERVAL_MS", defaults.reconcile_interval_ms),
        max_work_items_per_tick=int_value("MAX_WORK_ITEMS_PER_TICK", defaults.max_work_items_per_tick),
        max_reconcile_batches_per_tick=int_value(
            "MAX_RECONCILE_BATCHES_PER_TICK", defaults.max_reconcile_batches_per_tick
        ),
        max_health_age_ms=int_value("MAX_HEALTH_AGE_MS", defaults.max_health_age_ms),
        health_fail_mode=health_fail_mode,
        health_emit_interval_ms=int_value("HEALTH_EMIT_INTERVAL_MS", defaults.health_emit_interval_ms),
        shutdown_grace_ms=int_value("SHUTDOWN_GRACE_MS", defaults.shutdown_grace_ms),
        lock_timeout_ms=int_value("LOCK_TIMEOUT_MS", defaults.lock_timeout_ms),
        owner_stale_after_ms=int_value("OWNER_STALE_AFTER_MS", defaults.owner_stale_after_ms),
        owner_heartbeat_interval_ms=int_value("OWNER_HEARTBEAT_INTERVAL_MS", defaults.owner_heartbeat_interval_ms),
        reconnect_strategy=reconnect_strategy,
        reconnect_backoff_ms=int_value("RECONNECT_BACKOFF_MS", defaults.reconnect_backoff_ms),
        reconnect_max_attempts=int_value("RECONNECT_MAX_ATTEMPTS", defaults.reconnect_max_attempts),
        reconnect_max_backoff_ms=int_value("RECONNECT_MAX_BACKOFF_MS", defaults.reconnect_max_backoff_ms),
        max_consecutive_fatal_cycles=int_value("MAX_CONSECUTIVE_FATAL_CYCLES", defaults.max_consecutive_fatal_cycles),
        event_summary_mode=event_summary_mode,
        event_log_max_bytes=int_value("EVENT_LOG_MAX_BYTES", defaults.event_log_max_bytes),
        event_log_backup_count=int_value("EVENT_LOG_BACKUP_COUNT", defaults.event_log_backup_count),
        safety_reason_max_bytes=int_value("SAFETY_REASON_MAX_BYTES", defaults.safety_reason_max_bytes),
        terminal_stderr_max_bytes=int_value("TERMINAL_STDERR_MAX_BYTES", defaults.terminal_stderr_max_bytes),
    )
