from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import uuid4

from .config import TickerdConfig
from .protocols import EventSink, ModeReader, Reconciler, WorkItemProcessor, WorkItemSource
from .time import datetime_to_ms, reconcile_due
from .types import (
    CycleEnvelope,
    EventSummaryMode,
    HealthSnapshot,
    HealthState,
    ProcessStatus,
    RuntimeMode,
)


class KernelFatalError(RuntimeError):
    pass


class RuntimeKernel:
    def __init__(
        self,
        config: TickerdConfig,
        *,
        mode_reader: ModeReader,
        work_source: WorkItemSource,
        processor: WorkItemProcessor,
        reconciler: Reconciler,
        event_sink: EventSink,
        trace_id: str | None = None,
    ) -> None:
        self.config = config
        self.mode_reader = mode_reader
        self.work_source = work_source
        self.processor = processor
        self.reconciler = reconciler
        self.event_sink = event_sink
        self.trace_id = trace_id or str(uuid4())
        self.cycle_seq = 0
        self.last_reconcile_boundary_ms = 0
        self.health_state = HealthState.DOWN
        self.is_ready = False
        self.first_successful_cycle = False
        self.last_successful_cycle_id: str | None = None
        self.last_failure_reason: str | None = None

    def startup(self, now: datetime) -> HealthSnapshot:
        causation_id = f"ROOT:STARTUP:{self.trace_id}"
        self.event_sink.emit({"event": "startup", "step": "health_down", "trace_id": self.trace_id, "causation_id": causation_id})
        self.health_state = HealthState.DEGRADED
        self.is_ready = True
        snapshot = self._snapshot(now)
        self.event_sink.emit({"event": "startup", "step": "ready_true", "trace_id": self.trace_id, "causation_id": causation_id})
        return snapshot

    def shutdown(self, now: datetime, reason: str = "requested") -> HealthSnapshot:
        causation_id = f"ROOT:SHUTDOWN:{self.trace_id}"
        self.is_ready = False
        self.health_state = HealthState.DOWN
        self.last_failure_reason = reason
        self.event_sink.emit(
            {
                "event": "shutdown",
                "trace_id": self.trace_id,
                "causation_id": causation_id,
                "shutdown_ts_utc": now.isoformat(),
                "reason": reason,
            }
        )
        return self._snapshot(now)

    def run_cycle(self, scheduled_tick_ts: datetime, actual_start_ts: datetime) -> dict[str, Any]:
        self.cycle_seq += 1
        cycle_id = f"{self.trace_id}:{self.cycle_seq}"
        runtime_mode = self.mode_reader.read_mode()
        causation_id = f"ROOT:{cycle_id}"
        envelope = CycleEnvelope(
            trace_id=self.trace_id,
            cycle_id=cycle_id,
            causation_id=causation_id,
            scheduled_tick_ts=scheduled_tick_ts,
            actual_start_ts=actual_start_ts,
            runtime_mode=runtime_mode,
        )

        now_ms = datetime_to_ms(actual_start_ts)
        do_reconcile, reconcile_boundary = reconcile_due(
            now_ms,
            self.config.reconcile_interval_ms,
            self.last_reconcile_boundary_ms,
        )
        tick_drift_ms = int((actual_start_ts - scheduled_tick_ts).total_seconds() * 1000)

        items = list(self.work_source.list_work_items(envelope, self.config.max_work_items_per_tick))
        items_processed = 0
        items_blocked = 0
        items_failed = 0
        health_transition: tuple[HealthState, HealthState] | None = None

        side_effects_allowed = runtime_mode == RuntimeMode.ACTIVE
        for item in items:
            if runtime_mode == RuntimeMode.SUSPENDED:
                items_blocked += 1
                self.event_sink.emit(self._item_event("work_item_blocked", item.item_id, envelope, "SUSPENDED"))
                continue

            result = self.processor.process_work_item(
                item,
                envelope,
                side_effects_allowed=side_effects_allowed,
            )
            if result.status == ProcessStatus.PROCESSED:
                items_processed += 1
            elif result.status == ProcessStatus.BLOCKED:
                items_blocked += 1
                self.event_sink.emit(
                    self._item_event("work_item_blocked", item.item_id, envelope, result.reason or "BLOCKED")
                )
            elif result.status == ProcessStatus.FAILED:
                items_failed += 1
                self.event_sink.emit(self._item_event("work_item_failed", item.item_id, envelope, result.reason or "FAILED"))
            else:
                raise KernelFatalError(f"unknown process status: {result.status}")

        reconcile_ok = True
        reconcile_ran = False
        if do_reconcile:
            reconcile_ran = True
            for _ in range(self.config.max_reconcile_batches_per_tick):
                result = self.reconciler.reconcile(envelope, max_batches=1)
                reconcile_ok = reconcile_ok and result.ok
                if not result.ok:
                    break
            if reconcile_ok:
                self.last_reconcile_boundary_ms = reconcile_boundary

        cycle_success = items_failed == 0 and reconcile_ok
        if cycle_success:
            self.last_successful_cycle_id = cycle_id
            self.last_failure_reason = None
            if not self.first_successful_cycle:
                health_transition = (self.health_state, HealthState.UP)
                self.health_state = HealthState.UP
                self.first_successful_cycle = True
        else:
            self.last_failure_reason = "cycle_failed"
            if self.health_state == HealthState.UP:
                health_transition = (self.health_state, HealthState.DEGRADED)
                self.health_state = HealthState.DEGRADED

        if health_transition is not None and health_transition[0] != health_transition[1]:
            self.event_sink.emit(
                {
                    "event": "health_transition",
                    "trace_id": self.trace_id,
                    "cycle_id": cycle_id,
                    "causation_id": causation_id,
                    "from_state": health_transition[0].value,
                    "to_state": health_transition[1].value,
                    "is_ready": self.is_ready,
                }
            )

        summary = {
            "event": "cycle_summary",
            "trace_id": self.trace_id,
            "cycle_id": cycle_id,
            "causation_id": causation_id,
            "runtime_mode": runtime_mode.value,
            "scheduled_tick_ts": scheduled_tick_ts.isoformat(),
            "actual_start_ts": actual_start_ts.isoformat(),
            "tick_drift_ms": tick_drift_ms,
            "items_scanned": len(items),
            "items_processed": items_processed,
            "items_blocked": items_blocked,
            "items_failed": items_failed,
            "reconcile_ran": reconcile_ran,
            "reconcile_boundary_ms": reconcile_boundary if reconcile_ran else None,
            "cycle_success": cycle_success,
        }
        if self._should_emit_cycle_summary(summary):
            self.event_sink.emit(summary)
        return summary

    def health_snapshot(self, now: datetime) -> HealthSnapshot:
        return self._snapshot(now)

    def mark_down(self, now: datetime, reason: str) -> HealthSnapshot:
        self.is_ready = False
        self.health_state = HealthState.DOWN
        self.last_failure_reason = reason
        return self._snapshot(now)

    def _snapshot(self, now: datetime) -> HealthSnapshot:
        return HealthSnapshot(
            state=self.health_state,
            is_ready=self.is_ready,
            snapshot_ts_utc=now,
            max_health_age_ms=self.config.max_health_age_ms,
            health_fail_mode=self.config.health_fail_mode,
            last_successful_cycle_id=self.last_successful_cycle_id,
            last_failure_reason=self.last_failure_reason,
        )

    @staticmethod
    def _item_event(event: str, item_id: str, envelope: CycleEnvelope, reason: str) -> dict[str, Any]:
        return {
            "event": event,
            "item_id": item_id,
            "trace_id": envelope.trace_id,
            "cycle_id": envelope.cycle_id,
            "causation_id": envelope.causation_id,
            "reason": reason,
        }

    def _should_emit_cycle_summary(self, summary: dict[str, Any]) -> bool:
        if EventSummaryMode(self.config.event_summary_mode) == EventSummaryMode.VERBOSE:
            return True
        return not (
            summary["cycle_success"] is True
            and summary["reconcile_ran"] is False
            and summary["items_scanned"] == 0
            and summary["items_processed"] == 0
            and summary["items_blocked"] == 0
            and summary["items_failed"] == 0
        )
