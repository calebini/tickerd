from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Mapping


class RuntimeMode(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    OBSERVE_ONLY = "observe_only"


class HealthState(StrEnum):
    DOWN = "DOWN"
    DEGRADED = "DEGRADED"
    UP = "UP"


class HealthFailMode(StrEnum):
    STRICT = "strict"
    NON_STRICT = "non_strict"


class ReconnectStrategy(StrEnum):
    FIXED = "fixed"
    LINEAR = "linear"
    EXPONENTIAL_CAPPED = "exponential_capped"


class EventSummaryMode(StrEnum):
    MEANINGFUL = "meaningful"
    VERBOSE = "verbose"


class SafetyAction(StrEnum):
    ALLOW = "allow"
    SUSPEND = "suspend"
    TERMINATE_NONZERO = "terminate_nonzero"


class ProcessStatus(StrEnum):
    PROCESSED = "processed"
    BLOCKED = "blocked"
    FAILED = "failed"


@dataclass(frozen=True)
class WorkItem:
    item_id: str
    payload: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CycleEnvelope:
    trace_id: str
    cycle_id: str
    causation_id: str
    scheduled_tick_ts: datetime
    actual_start_ts: datetime
    runtime_mode: RuntimeMode


@dataclass(frozen=True)
class SafetyContext:
    trace_id: str
    safety_check_id: str
    scheduled_tick_ts: datetime
    actual_start_ts: datetime


@dataclass(frozen=True)
class SafetyDecision:
    action: SafetyAction
    reason: str = "unspecified"
    facts: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def allow(cls) -> "SafetyDecision":
        return cls(SafetyAction.ALLOW, "allow")

    @classmethod
    def suspend(cls, reason: str, facts: Mapping[str, Any] | None = None) -> "SafetyDecision":
        return cls(SafetyAction.SUSPEND, reason, facts or {})

    @classmethod
    def terminate_nonzero(cls, reason: str, facts: Mapping[str, Any] | None = None) -> "SafetyDecision":
        return cls(SafetyAction.TERMINATE_NONZERO, reason, facts or {})


@dataclass(frozen=True)
class ProcessResult:
    status: ProcessStatus
    reason: str | None = None

    @classmethod
    def processed(cls) -> "ProcessResult":
        return cls(ProcessStatus.PROCESSED)

    @classmethod
    def blocked(cls, reason: str = "SIDE_EFFECTS_BLOCKED") -> "ProcessResult":
        return cls(ProcessStatus.BLOCKED, reason)

    @classmethod
    def failed(cls, reason: str = "PROCESSING_FAILED") -> "ProcessResult":
        return cls(ProcessStatus.FAILED, reason)


@dataclass(frozen=True)
class ReconcileResult:
    ok: bool = True
    items_scanned: int = 0
    items_repaired: int = 0
    reason: str | None = None


@dataclass(frozen=True)
class HealthSnapshot:
    state: HealthState
    is_ready: bool
    snapshot_ts_utc: datetime
    max_health_age_ms: int
    health_fail_mode: HealthFailMode
    last_successful_cycle_id: str | None = None
    last_failure_reason: str | None = None

    def as_record(self) -> dict[str, Any]:
        return {
            "state": self.state.value,
            "is_ready": self.is_ready,
            "snapshot_ts_utc": self.snapshot_ts_utc.astimezone(UTC).isoformat(),
            "max_health_age_ms": self.max_health_age_ms,
            "health_fail_mode": self.health_fail_mode.value,
            "last_successful_cycle_id": self.last_successful_cycle_id,
            "last_failure_reason": self.last_failure_reason,
            "health_age_ms": 0,
        }


@dataclass(frozen=True)
class OwnerInfo:
    owner_id: str
    pid: int
    hostname: str
    started_at_utc: datetime


@dataclass(frozen=True)
class OwnershipRecord:
    owner_id: str
    pid: int
    hostname: str
    heartbeat_ts_utc: datetime

    def as_record(self) -> dict[str, Any]:
        return {
            "owner_id": self.owner_id,
            "pid": self.pid,
            "hostname": self.hostname,
            "heartbeat_ts_utc": self.heartbeat_ts_utc.astimezone(UTC).isoformat(),
        }
