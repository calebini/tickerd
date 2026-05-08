from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from .config import TickerdConfig
from .events import ListEventSink
from .kernel import RuntimeKernel
from .protocols import ModeReader, Reconciler, WorkItemProcessor, WorkItemSource
from .types import RuntimeMode


@dataclass(frozen=True)
class AdapterComponents:
    mode_reader: ModeReader
    work_source: WorkItemSource
    processor: WorkItemProcessor
    reconciler: Reconciler


def assert_basic_adapter_conformance(components: AdapterComponents, config: TickerdConfig | None = None) -> None:
    """Reusable smoke suite for service adapters.

    This is intentionally pytest-free so adapters can call it from unittest, pytest, or custom checks.
    """

    config = config or TickerdConfig(tick_interval_ms=1000, reconcile_interval_ms=2000)
    events = ListEventSink()
    kernel = RuntimeKernel(
        config,
        mode_reader=components.mode_reader,
        work_source=components.work_source,
        processor=components.processor,
        reconciler=components.reconciler,
        event_sink=events,
        trace_id="conformance",
    )
    start = datetime(2026, 1, 1, tzinfo=UTC)
    snapshot = kernel.startup(start)
    if not snapshot.is_ready:
        raise AssertionError("adapter startup did not produce a ready kernel snapshot")

    summary = kernel.run_cycle(start + timedelta(seconds=1), start + timedelta(seconds=1))
    required = {
        "trace_id",
        "cycle_id",
        "causation_id",
        "items_scanned",
        "items_processed",
        "items_blocked",
        "items_failed",
        "cycle_success",
    }
    missing = required - set(summary)
    if missing:
        raise AssertionError(f"cycle summary missing fields: {sorted(missing)}")
    if not str(summary["causation_id"]).startswith("ROOT:"):
        raise AssertionError("cycle summary causation_id must use ROOT:<cycle_id>")


class StaticModeReader:
    def __init__(self, mode: RuntimeMode) -> None:
        self.mode = mode

    def read_mode(self) -> RuntimeMode:
        return self.mode
