from __future__ import annotations

from datetime import datetime
from typing import Any, Callable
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


class CycleInterrupted(Exception):
    """An observed shutdown prevented the next adapter call."""


class AdapterFailure(Exception):
    """A guarded adapter call failed (distinct from infrastructure)."""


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
        self.last_reconcile_boundary_ms: int | None = None
        self.health_state = HealthState.DOWN
        self.is_ready = False
        self.first_successful_cycle = False
        self.last_successful_cycle_id: str | None = None
        self.last_failure_reason: str | None = None
        self._cycle_summary: dict[str, Any] | None = None

    def startup(self, now: datetime) -> HealthSnapshot:
        causation_id = f"ROOT:STARTUP:{self.trace_id}"
        self.event_sink.emit(
            {"event": "startup", "step": "health_down", "trace_id": self.trace_id, "causation_id": causation_id}
        )
        self.health_state = HealthState.DEGRADED
        self.is_ready = True
        snapshot = self._snapshot(now)
        self.event_sink.emit(
            {"event": "startup", "step": "ready_true", "trace_id": self.trace_id, "causation_id": causation_id}
        )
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

    def run_cycle(
        self,
        scheduled_tick_ts: datetime,
        actual_start_ts: datetime,
        *,
        before_call: Callable[[], None] | None = None,
        before_completion: Callable[[], None] | None = None,
        defer_completion: bool = False,
    ) -> dict[str, Any]:
        """Execute serial calls; the runner may defer health/reporting until classification."""
        self.cycle_seq += 1
        cycle_id = f"{self.trace_id}:{self.cycle_seq}"
        boundary_check = before_call or (lambda: None)
        do_reconcile, boundary = reconcile_due(
            datetime_to_ms(actual_start_ts),
            self.config.reconcile_interval_ms,
            self.last_reconcile_boundary_ms,
        )
        summary: dict[str, Any] = {
            "event": "cycle_summary",
            "trace_id": self.trace_id,
            "cycle_id": cycle_id,
            "causation_id": f"ROOT:{cycle_id}",
            "runtime_mode": None,
            "scheduled_tick_ts": scheduled_tick_ts.isoformat(),
            "actual_start_ts": actual_start_ts.isoformat(),
            "tick_drift_ms": int((actual_start_ts - scheduled_tick_ts).total_seconds() * 1000),
            "items_scanned": 0,
            "items_processed": 0,
            "items_blocked": 0,
            "items_failed": 0,
            "reconcile_ran": False,
            "reconcile_boundary_ms": None,
            "cycle_success": False,
            "completion_committed": False,
            "cycle_failed": False,
            "interrupted": False,
            "failure_reason": None,
        }
        self._cycle_summary = summary

        def invoke(call: Callable[[], Any]) -> Any:
            boundary_check()
            try:
                return call()
            except Exception as exc:
                raise AdapterFailure(type(exc).__name__) from exc

        try:
            mode = invoke(lambda: RuntimeMode(self.mode_reader.read_mode()))
            summary["runtime_mode"] = mode.value
            envelope = CycleEnvelope(
                self.trace_id, cycle_id, f"ROOT:{cycle_id}", scheduled_tick_ts, actual_start_ts, mode
            )

            def discover() -> list[tuple[Any, str]]:
                discovered = list(self.work_source.list_work_items(envelope, self.config.max_work_items_per_tick))
                validated = []
                for item in discovered:
                    item_id = item.item_id
                    if type(item_id) is not str:
                        raise TypeError("work item item_id must be a string")
                    validated.append((item, item_id))
                return validated

            items = invoke(discover)
            summary["items_scanned"] = len(items)
            for item, item_id in items:
                boundary_check()
                if mode == RuntimeMode.SUSPENDED:
                    summary["items_blocked"] += 1
                    self.event_sink.emit(self._item_event("work_item_blocked", item_id, envelope, "SUSPENDED"))
                    continue

                def process() -> tuple[ProcessStatus, str | None]:
                    result = self.processor.process_work_item(
                        item, envelope, side_effects_allowed=mode == RuntimeMode.ACTIVE
                    )
                    return ProcessStatus(result.status), result.reason

                status, reason = invoke(process)
                if status == ProcessStatus.PROCESSED:
                    summary["items_processed"] += 1
                elif status == ProcessStatus.BLOCKED:
                    summary["items_blocked"] += 1
                    self.event_sink.emit(self._item_event("work_item_blocked", item_id, envelope, reason or "BLOCKED"))
                else:
                    summary["items_failed"] += 1
                    summary["cycle_failed"] = True
                    summary["failure_reason"] = "cycle_failed"
                    self.event_sink.emit(self._item_event("work_item_failed", item_id, envelope, reason or "FAILED"))
            if do_reconcile:
                for index in range(self.config.max_reconcile_batches_per_tick):
                    boundary_check()
                    summary["reconcile_ran"] = True
                    summary["reconcile_boundary_ms"] = boundary
                    ok = invoke(lambda: bool(self.reconciler.reconcile(envelope, max_batches=1).ok))
                    if not ok:
                        summary["cycle_failed"] = True
                        summary["failure_reason"] = "cycle_failed"
                        break
                    if index == self.config.max_reconcile_batches_per_tick - 1:
                        # Interpret the final returned result before observing pending shutdown.
                        self.last_reconcile_boundary_ms = boundary
            (before_completion or boundary_check)()
        except CycleInterrupted:
            summary["interrupted"] = True
        except AdapterFailure as exc:
            summary["cycle_failed"] = True
            summary["failure_reason"] = str(exc)
        summary["cycle_success"] = not summary["cycle_failed"] and not summary["interrupted"]
        if not defer_completion:
            self.finish_cycle(summary)
        return summary

    def finish_cycle(self, summary: dict[str, Any], publish_health: Callable[[], None] | None = None) -> None:
        """Commit success only if the cycle's reporting/publication succeeds."""
        previous = (
            self.health_state,
            self.last_successful_cycle_id,
            self.last_failure_reason,
            self.first_successful_cycle,
        )
        if summary["cycle_success"]:
            self.health_state = HealthState.UP
            self.last_successful_cycle_id = summary["cycle_id"]
            self.last_failure_reason = None
            self.first_successful_cycle = True
        elif summary["cycle_failed"]:
            self.health_state = HealthState.DEGRADED
            self.last_failure_reason = summary["failure_reason"]
        try:
            if previous[0] != self.health_state:
                self.event_sink.emit(
                    {
                        "event": "health_transition",
                        "trace_id": self.trace_id,
                        "cycle_id": summary["cycle_id"],
                        "causation_id": summary["causation_id"],
                        "from_state": previous[0].value,
                        "to_state": self.health_state.value,
                        "is_ready": self.is_ready,
                        "provisional": True,
                    }
                )
            if self._should_emit_cycle_summary(summary):
                self.event_sink.emit({**summary, "provisional": True})
            if publish_health is not None:
                publish_health()
        except BaseException:
            (
                self.health_state,
                self.last_successful_cycle_id,
                self.last_failure_reason,
                self.first_successful_cycle,
            ) = previous
            summary["cycle_success"] = False
            raise
        summary["completion_committed"] = True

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
