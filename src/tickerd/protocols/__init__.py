from __future__ import annotations

from datetime import datetime
from typing import Any, Protocol, Sequence

from tickerd.types import (
    CycleEnvelope,
    HealthSnapshot,
    OwnerInfo,
    OwnershipRecord,
    ProcessResult,
    ReconcileResult,
    RuntimeMode,
    SafetyContext,
    SafetyDecision,
    WorkItem,
)


class ModeReader(Protocol):
    def read_mode(self) -> RuntimeMode:
        """Return the current service mode mapped to tickerd's generic modes."""


class WorkItemSource(Protocol):
    def list_work_items(self, envelope: CycleEnvelope, limit: int) -> Sequence[WorkItem]:
        """Return a deterministic bounded snapshot of eligible work items."""


class WorkItemProcessor(Protocol):
    def process_work_item(
        self,
        item: WorkItem,
        envelope: CycleEnvelope,
        *,
        side_effects_allowed: bool,
    ) -> ProcessResult:
        """Process or inspect one item. Adapters must honor side_effects_allowed."""


class Reconciler(Protocol):
    def reconcile(self, envelope: CycleEnvelope, *, max_batches: int) -> ReconcileResult:
        """Run a bounded reconciliation pass."""


class EventSink(Protocol):
    def emit(self, record: dict[str, Any]) -> None:
        """Write one structured event record."""


class HealthSink(Protocol):
    def write(self, snapshot: HealthSnapshot) -> None:
        """Publish the latest readiness/health snapshot."""


class OwnershipLease(Protocol):
    def refresh(self, now: datetime) -> None:
        """Refresh the owner heartbeat."""

    def release(self) -> None:
        """Release ownership."""


class LockBackend(Protocol):
    def acquire(self, owner: OwnerInfo, *, timeout_ms: int, stale_after_ms: int) -> OwnershipLease:
        """Acquire singleton ownership or raise if another owner is active."""

    def current_owner(self) -> OwnershipRecord | None:
        """Return the most recently observed owner metadata, if available."""


class ConfigLoader(Protocol):
    def load(self) -> object:
        """Optional service-specific config loader hook."""


class SafetyGate(Protocol):
    def evaluate(self, context: SafetyContext) -> SafetyDecision:
        """Return a pre-cycle safety decision before any governed adapter operation."""
