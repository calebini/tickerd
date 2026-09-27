from __future__ import annotations

import io
import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

from tickerd.backoff import ReconnectExhausted, ReconnectState, compute_reconnect_delay_ms
from tickerd.capabilities import RUNTIME_CAPABILITY_DESCRIPTOR, RUNTIME_CAPABILITY_ID, require_runtime_capability
from tickerd.config import TickerdConfig
from tickerd.conformance import AdapterComponents, assert_basic_adapter_conformance
from tickerd.events import EventRecordTooLarge, EventSinkConfigError, JsonlFileEventSink, ListEventSink
from tickerd.health import compute_health_freshness
from tickerd.kernel import RuntimeKernel
from tickerd.locks import InMemoryLockBackend, OwnershipError
from tickerd.runner import ForegroundRunner
from tickerd.sinks import MemoryHealthSink
from tickerd.time import next_scheduled_tick_after_cycle_end, next_tick_boundary_ms, reconcile_due
from tickerd.types import (
    CycleEnvelope,
    EventSummaryMode,
    HealthFailMode,
    HealthSnapshot,
    HealthState,
    OwnerInfo,
    ProcessResult,
    ReconcileResult,
    ReconnectStrategy,
    RuntimeMode,
    SafetyAction,
    SafetyContext,
    SafetyDecision,
    WorkItem,
)


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self.current = start
        self.sleeps: list[float] = []
        self.origin = start

    def now(self) -> datetime:
        return self.current

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.current += timedelta(seconds=seconds)

    def monotonic(self) -> float:
        return (self.current - self.origin).total_seconds()

    def wait(self, seconds: float, wake: object) -> None:
        if not wake.is_set():
            self.sleep(seconds)


class MemoryAdapter:
    def __init__(self, *, mode: RuntimeMode = RuntimeMode.ACTIVE, items: list[WorkItem] | None = None) -> None:
        self.mode = mode
        self.items = items or []
        self.side_effect_flags: list[bool] = []
        self.reconcile_count = 0
        self.fail_processing = False
        self.raise_processing = False
        self.list_calls = 0
        self.process_calls = 0

    def read_mode(self) -> RuntimeMode:
        return self.mode

    def list_work_items(self, envelope: CycleEnvelope, limit: int) -> list[WorkItem]:
        self.list_calls += 1
        return self.items[:limit]

    def process_work_item(
        self,
        item: WorkItem,
        envelope: CycleEnvelope,
        *,
        side_effects_allowed: bool,
    ) -> ProcessResult:
        self.process_calls += 1
        if self.raise_processing:
            raise RuntimeError("boom")
        self.side_effect_flags.append(side_effects_allowed)
        if not side_effects_allowed:
            return ProcessResult.blocked("SIDE_EFFECTS_BLOCKED")
        if self.fail_processing:
            return ProcessResult.failed("TEST_FAILURE")
        return ProcessResult.processed()

    def reconcile(self, envelope: CycleEnvelope, *, max_batches: int) -> ReconcileResult:
        self.reconcile_count += 1
        return ReconcileResult(ok=True)


class SlowAdapter(MemoryAdapter):
    def __init__(self, clock: FakeClock) -> None:
        super().__init__(items=[WorkItem("slow-item")])
        self.clock = clock

    def process_work_item(
        self,
        item: WorkItem,
        envelope: CycleEnvelope,
        *,
        side_effects_allowed: bool,
    ) -> ProcessResult:
        self.clock.current += timedelta(milliseconds=2500)
        return super().process_work_item(item, envelope, side_effects_allowed=side_effects_allowed)


class FailingEventSink:
    def emit(self, record: dict[str, object]) -> None:
        raise OSError(f"event sink failed while writing {record.get('event')}")


class SafetyGateStub:
    def __init__(self, decision: SafetyDecision) -> None:
        self.decision = decision
        self.contexts: list[SafetyContext] = []

    def evaluate(self, context: SafetyContext) -> SafetyDecision:
        self.contexts.append(context)
        return self.decision


class RaisingSafetyGate:
    def __init__(self) -> None:
        self.contexts: list[SafetyContext] = []

    def evaluate(self, context: SafetyContext) -> SafetyDecision:
        self.contexts.append(context)
        raise RuntimeError("unsafe measurement failed")


class FailSafetyStopEventSink(ListEventSink):
    def __init__(self) -> None:
        super().__init__()
        self.safety_stop_failures = 0

    def emit(self, record: dict[str, object]) -> None:
        if record.get("event") == "safety_stop":
            self.safety_stop_failures += 1
            raise OSError("event sink unavailable")
        super().emit(record)


class FailTerminalHealthSink(MemoryHealthSink):
    def __init__(self) -> None:
        super().__init__()
        self.failures = 0

    def write(self, snapshot: HealthSnapshot) -> None:
        if snapshot.state == HealthState.DOWN:
            self.failures += 1
            raise OSError("health sink unavailable")
        super().write(snapshot)


def make_kernel(adapter: MemoryAdapter, events: ListEventSink | None = None, **overrides: object) -> RuntimeKernel:
    config = TickerdConfig(**overrides)
    return RuntimeKernel(
        config,
        mode_reader=adapter,
        work_source=adapter,
        processor=adapter,
        reconciler=adapter,
        event_sink=events or ListEventSink(),
        trace_id="trace-test",
    )


def read_jsonl(path: Path) -> list[dict[str, object]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_cadence_and_no_burst_overrun_helpers() -> None:
    assert next_tick_boundary_ms(1001, 1000) == 2000
    assert next_tick_boundary_ms(3000, 1000) == 4000
    assert next_scheduled_tick_after_cycle_end(3500, 1000) == 4000
    assert next_scheduled_tick_after_cycle_end(9100, 1000) == 10000


def test_capability_descriptor_public_api_exact_identity_and_ordering() -> None:
    assert RUNTIME_CAPABILITY_ID == "tickerd.runtime-capabilities.v2"
    assert RUNTIME_CAPABILITY_DESCRIPTOR["capability_id"] == RUNTIME_CAPABILITY_ID
    assert require_runtime_capability(RUNTIME_CAPABILITY_ID)["capability_id"] == RUNTIME_CAPABILITY_ID
    claim_ids = [claim["id"] for claim in RUNTIME_CAPABILITY_DESCRIPTOR["claims"]]
    assert claim_ids == sorted(claim_ids)

    try:
        require_runtime_capability("tickerd.runtime-capabilities.v1")
    except ValueError:
        pass
    else:
        raise AssertionError("expected exact capability mismatch to fail")


def test_capability_descriptor_claims_match_contract_tokens() -> None:
    operations = tuple(
        RUNTIME_CAPABILITY_DESCRIPTOR["safety_gate"]["governed_adapter_operation_vocabulary"]["operations"]
    )
    assert operations == (
        "list_work_items",
        "reconcile",
        "process_work_item",
        "processor_invocation",
        "external_side_effect_permission",
    )
    assert tuple(RUNTIME_CAPABILITY_DESCRIPTOR["safety_gate"]["precedes"]) == operations
    assert tuple(RUNTIME_CAPABILITY_DESCRIPTOR["safety_gate"]["outcomes"]) == (
        "allow",
        "suspend",
        "terminate_nonzero",
    )
    assert RUNTIME_CAPABILITY_DESCRIPTOR["safety_gate"]["exception_behavior"] == "terminate_nonzero"


def test_root_capability_contract_matches_packaged_descriptor() -> None:
    root_descriptor = json.loads(Path("contracts/tickerd.runtime-capabilities.v1.json").read_text(encoding="utf-8"))
    packaged_descriptor = json.loads(
        Path("src/tickerd/contracts/tickerd.runtime-capabilities.v1.json").read_text(encoding="utf-8")
    )
    assert root_descriptor == packaged_descriptor


def test_runner_no_burst_after_cycle_overrun() -> None:
    clock = FakeClock(datetime(2026, 1, 1, tzinfo=UTC))
    adapter = SlowAdapter(clock)
    events = ListEventSink()
    kernel = make_kernel(adapter, events, tick_interval_ms=1000, reconcile_interval_ms=10000)
    runner = ForegroundRunner(
        TickerdConfig(tick_interval_ms=1000, reconcile_interval_ms=10000),
        kernel=kernel,
        lock_backend=InMemoryLockBackend(),
        health_sink=MemoryHealthSink(),
        event_sink=events,
        clock=clock,
        install_signal_handlers=False,
    )

    result = runner.run(max_cycles=2)
    assert result.cycles_completed == 2
    assert clock.sleeps == [1.0, 0.5]


def test_reconcile_cadence_collapses_missed_boundaries() -> None:
    adapter = MemoryAdapter()
    events = ListEventSink()
    kernel = make_kernel(adapter, events, tick_interval_ms=1000, reconcile_interval_ms=5000)
    start = datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)
    kernel.startup(start)

    first = kernel.run_cycle(start + timedelta(seconds=17), start + timedelta(seconds=17))
    assert first["reconcile_ran"] is True
    assert adapter.reconcile_count == 1
    assert first["reconcile_boundary_ms"] % 5000 == 0

    second = kernel.run_cycle(
        start + timedelta(seconds=17, milliseconds=500), start + timedelta(seconds=17, milliseconds=500)
    )
    assert second["reconcile_ran"] is False
    assert adapter.reconcile_count == 1

    due, boundary = reconcile_due(17999, 5000, 5000)
    assert due is True
    assert boundary == 15000


def test_filtered_mode_suppresses_repeated_idle_cycle_summaries_in_jsonl() -> None:
    adapter = MemoryAdapter()
    with tempfile.TemporaryDirectory() as td:
        event_path = Path(td) / "events.jsonl"
        sink = JsonlFileEventSink(event_path, max_bytes=1024 * 1024, backup_count=2)
        kernel = RuntimeKernel(
            TickerdConfig(reconcile_interval_ms=60000),
            mode_reader=adapter,
            work_source=adapter,
            processor=adapter,
            reconciler=adapter,
            event_sink=sink,
            trace_id="filtered",
        )
        start = datetime(2026, 1, 1, tzinfo=UTC)
        kernel.startup(start)
        kernel.run_cycle(start + timedelta(seconds=1), start + timedelta(seconds=1))
        baseline = read_jsonl(event_path)

        for second in (2, 3, 4):
            kernel.run_cycle(start + timedelta(seconds=second), start + timedelta(seconds=second))

        assert read_jsonl(event_path) == baseline
        assert all(record["event"] != "cycle_summary" or record["reconcile_ran"] for record in baseline)


def test_verbose_mode_still_emits_per_cycle_summaries() -> None:
    adapter = MemoryAdapter()
    events = ListEventSink()
    kernel = make_kernel(
        adapter,
        events,
        event_summary_mode=EventSummaryMode.VERBOSE,
        reconcile_interval_ms=60000,
    )
    start = datetime(2026, 1, 1, tzinfo=UTC)
    kernel.startup(start)

    for second in (1, 2, 3):
        kernel.run_cycle(start + timedelta(seconds=second), start + timedelta(seconds=second))

    summaries = [record for record in events.records if record.get("event") == "cycle_summary"]
    assert len(summaries) == 3
    assert summaries[-1]["items_scanned"] == 0
    assert summaries[-1]["reconcile_ran"] is False


def test_reconcile_cycle_retains_evidence_without_work() -> None:
    adapter = MemoryAdapter()
    events = ListEventSink()
    kernel = make_kernel(adapter, events, reconcile_interval_ms=5000)
    start = datetime(2026, 1, 1, tzinfo=UTC)

    summary = kernel.run_cycle(start + timedelta(seconds=17), start + timedelta(seconds=17))

    assert summary["reconcile_ran"] is True
    assert any(record.get("event") == "cycle_summary" and record.get("reconcile_ran") for record in events.records)


def test_work_and_failure_events_are_retained_in_filtered_mode() -> None:
    successful = MemoryAdapter(items=[WorkItem("item-ok")])
    success_events = ListEventSink()
    success_summary = make_kernel(successful, success_events).run_cycle(
        datetime(2026, 1, 1, tzinfo=UTC),
        datetime(2026, 1, 1, tzinfo=UTC),
    )
    assert success_summary["items_processed"] == 1
    assert any(
        record.get("event") == "cycle_summary" and record.get("items_processed") == 1
        for record in success_events.records
    )

    failing = MemoryAdapter(items=[WorkItem("item-fail")])
    failing.fail_processing = True
    failure_events = ListEventSink()
    failure_summary = make_kernel(failing, failure_events).run_cycle(
        datetime(2026, 1, 1, tzinfo=UTC),
        datetime(2026, 1, 1, tzinfo=UTC),
    )
    assert failure_summary["items_failed"] == 1
    assert any(record.get("event") == "work_item_failed" for record in failure_events.records)
    assert any(
        record.get("event") == "cycle_summary" and record.get("cycle_success") is False
        for record in failure_events.records
    )


def test_startup_shutdown_and_health_transitions_are_retained() -> None:
    adapter = MemoryAdapter()
    events = ListEventSink()
    kernel = make_kernel(adapter, events, reconcile_interval_ms=60000)
    start = datetime(2026, 1, 1, tzinfo=UTC)

    kernel.startup(start)
    kernel.run_cycle(start + timedelta(seconds=1), start + timedelta(seconds=1))
    kernel.shutdown(start + timedelta(seconds=2), "test_shutdown")

    event_names = [record["event"] for record in events.records]
    assert event_names.count("startup") == 2
    assert "health_transition" in event_names
    assert event_names[-1] == "shutdown"


def test_filtering_does_not_change_worker_calls_summary_or_health() -> None:
    start = datetime(2026, 1, 1, tzinfo=UTC)
    filtered_adapter = MemoryAdapter(items=[WorkItem("item-1")])
    verbose_adapter = MemoryAdapter(items=[WorkItem("item-1")])
    filtered_kernel = make_kernel(filtered_adapter, ListEventSink())
    verbose_kernel = make_kernel(
        verbose_adapter,
        ListEventSink(),
        event_summary_mode=EventSummaryMode.VERBOSE,
    )

    filtered_summary = filtered_kernel.run_cycle(start, start)
    verbose_summary = verbose_kernel.run_cycle(start, start)

    assert filtered_summary == verbose_summary
    assert filtered_adapter.list_calls == verbose_adapter.list_calls == 1
    assert filtered_adapter.process_calls == verbose_adapter.process_calls == 1
    assert filtered_adapter.side_effect_flags == verbose_adapter.side_effect_flags == [True]
    assert filtered_kernel.health_snapshot(start).state == verbose_kernel.health_snapshot(start).state


def test_event_store_rotation_has_explicit_bounded_policy() -> None:
    config = TickerdConfig()
    assert config.event_log_max_bytes > 0
    assert config.event_log_backup_count >= 1

    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "events.jsonl"
        sink = JsonlFileEventSink.bounded(path, max_bytes=120, backup_count=2)
        for index in range(12):
            sink.emit({"event": "test", "index": index, "payload": "x" * 30})

        retained_files = sorted(path.parent.glob("events.jsonl*"))
        assert {file.name for file in retained_files} <= {"events.jsonl", "events.jsonl.1", "events.jsonl.2"}
        assert len(retained_files) <= 3


def test_bounded_event_sink_rejects_invalid_or_oversized_records() -> None:
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "events.jsonl"
        for kwargs in ({"max_bytes": 0, "backup_count": 1}, {"max_bytes": 100, "backup_count": 0}):
            try:
                JsonlFileEventSink.bounded(path, **kwargs)
            except EventSinkConfigError:
                pass
            else:
                raise AssertionError("expected invalid bounded sink config to fail")

        sink = JsonlFileEventSink.bounded(path, max_bytes=40, backup_count=1)
        try:
            sink.emit({"event": "oversized", "payload": "x" * 100})
        except EventRecordTooLarge:
            pass
        else:
            raise AssertionError("expected oversized event to fail closed")
        assert not path.exists()


def test_event_sink_write_failures_propagate_under_filtering() -> None:
    adapter = MemoryAdapter(items=[WorkItem("item-1")])
    kernel = RuntimeKernel(
        TickerdConfig(),
        mode_reader=adapter,
        work_source=adapter,
        processor=adapter,
        reconciler=adapter,
        event_sink=FailingEventSink(),
        trace_id="sink-failure",
    )

    try:
        kernel.run_cycle(datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC))
    except OSError as exc:
        assert "event sink failed" in str(exc)
    else:
        raise AssertionError("expected event sink write failure to propagate")


def test_safety_gate_allow_preserves_normal_execution() -> None:
    adapter = MemoryAdapter(items=[WorkItem("item-1")])
    gate = SafetyGateStub(SafetyDecision.allow())
    events = ListEventSink()
    runner = ForegroundRunner(
        TickerdConfig(tick_interval_ms=1000),
        kernel=make_kernel(adapter, events),
        lock_backend=InMemoryLockBackend(),
        health_sink=MemoryHealthSink(),
        event_sink=events,
        clock=FakeClock(datetime(2026, 1, 1, tzinfo=UTC)),
        install_signal_handlers=False,
        safety_gate=gate,
    )

    result = runner.run(max_cycles=1)
    assert result.exit_code == 0
    assert len(gate.contexts) == 1
    assert adapter.list_calls == 1
    assert adapter.process_calls == 1
    assert adapter.side_effect_flags == [True]


def test_safety_gate_suspend_stops_before_work_discovery_and_reconciliation() -> None:
    adapter = MemoryAdapter(items=[WorkItem("item-1")])
    gate = SafetyGateStub(SafetyDecision.suspend("critical_pressure", {"bytes_free": 10}))
    events = ListEventSink()
    health = MemoryHealthSink()
    runner = ForegroundRunner(
        TickerdConfig(tick_interval_ms=1000),
        kernel=make_kernel(adapter, events),
        lock_backend=InMemoryLockBackend(),
        health_sink=health,
        event_sink=events,
        clock=FakeClock(datetime(2026, 1, 1, tzinfo=UTC)),
        install_signal_handlers=False,
        safety_gate=gate,
    )

    result = runner.run(max_cycles=1)
    assert result.exit_code == 0
    assert result.reason == "requested"
    assert adapter.list_calls == 0
    assert adapter.reconcile_count == 0
    assert adapter.process_calls == 0
    assert health.snapshots[-1].state == HealthState.DOWN
    assert health.snapshots[-1].is_ready is False
    assert [record.get("event") for record in events.records].count("safety_stop") == 1
    assert not any(record.get("event") == "cycle_summary" for record in events.records)


def test_safety_gate_terminate_nonzero_stops_before_work_and_releases_ownership() -> None:
    adapter = MemoryAdapter(items=[WorkItem("item-1")])
    gate = SafetyGateStub(SafetyDecision.terminate_nonzero("stop_now", {"source": "test"}))
    events = ListEventSink()
    health = MemoryHealthSink()
    lock = InMemoryLockBackend()
    runner = ForegroundRunner(
        TickerdConfig(tick_interval_ms=1000),
        kernel=make_kernel(adapter, events),
        lock_backend=lock,
        health_sink=health,
        event_sink=events,
        clock=FakeClock(datetime(2026, 1, 1, tzinfo=UTC)),
        install_signal_handlers=False,
        safety_gate=gate,
    )

    result = runner.run(max_cycles=5)
    assert result.exit_code == 3
    assert result.reason == "safety_terminate_nonzero"
    assert adapter.list_calls == 0
    assert adapter.reconcile_count == 0
    assert adapter.process_calls == 0
    assert lock.current_owner() is None
    assert events.records[-1]["event"] == "safety_stop"
    assert events.records[-1]["safety_outcome"] == SafetyAction.TERMINATE_NONZERO.value


def test_safety_gate_exception_fails_closed() -> None:
    adapter = MemoryAdapter(items=[WorkItem("item-1")])
    events = ListEventSink()
    runner = ForegroundRunner(
        TickerdConfig(tick_interval_ms=1000),
        kernel=make_kernel(adapter, events),
        lock_backend=InMemoryLockBackend(),
        health_sink=MemoryHealthSink(),
        event_sink=events,
        clock=FakeClock(datetime(2026, 1, 1, tzinfo=UTC)),
        install_signal_handlers=False,
        safety_gate=RaisingSafetyGate(),
    )

    result = runner.run(max_cycles=1)
    assert result.exit_code == 3
    assert adapter.list_calls == 0
    assert events.records[-1]["safety_outcome"] == SafetyAction.TERMINATE_NONZERO.value
    assert events.records[-1]["reason"] == "safety_gate_evaluation_failed"


def test_safety_stop_reporting_failures_use_single_stderr_fallback_without_recursion() -> None:
    adapter = MemoryAdapter(items=[WorkItem("item-1")])
    gate = SafetyGateStub(SafetyDecision.terminate_nonzero("stop_now", {"payload": "x" * 1000}))
    events = FailSafetyStopEventSink()
    health = FailTerminalHealthSink()
    stderr = io.StringIO()
    runner = ForegroundRunner(
        TickerdConfig(tick_interval_ms=1000, terminal_stderr_max_bytes=300, safety_reason_max_bytes=64),
        kernel=make_kernel(adapter, events),
        lock_backend=InMemoryLockBackend(),
        health_sink=health,
        event_sink=events,
        clock=FakeClock(datetime(2026, 1, 1, tzinfo=UTC)),
        install_signal_handlers=False,
        safety_gate=gate,
        stderr=stderr,
    )

    result = runner.run(max_cycles=1)
    stderr_lines = [line for line in stderr.getvalue().splitlines() if line]
    assert result.exit_code == 3
    assert health.failures == 1
    assert events.safety_stop_failures == 1
    assert len(stderr_lines) == 1
    fallback = json.loads(stderr_lines[0])
    assert fallback["event"] == "safety_stop"
    assert fallback["reporting_failures"] == ["health_sink_unavailable", "event_sink_unavailable"]
    assert adapter.list_calls == 0


def test_health_freshness_strict_and_non_strict() -> None:
    snap = HealthSnapshot(
        state=HealthState.UP,
        is_ready=True,
        snapshot_ts_utc=datetime(2026, 1, 1, tzinfo=UTC),
        max_health_age_ms=1000,
        health_fail_mode=HealthFailMode.STRICT,
    )
    age, state = compute_health_freshness(snap, snap.snapshot_ts_utc + timedelta(milliseconds=1500))
    assert age == 1500
    assert state == HealthState.DOWN

    snap2 = HealthSnapshot(**{**snap.__dict__, "health_fail_mode": HealthFailMode.NON_STRICT})
    _, state2 = compute_health_freshness(snap2, snap2.snapshot_ts_utc + timedelta(milliseconds=1500))
    assert state2 == HealthState.DEGRADED


def test_cycle_identity_root_causation_and_monotonic_ids() -> None:
    adapter = MemoryAdapter()
    kernel = make_kernel(adapter)
    start = datetime(2026, 1, 1, tzinfo=UTC)
    kernel.startup(start)

    one = kernel.run_cycle(start + timedelta(seconds=1), start + timedelta(seconds=1))
    two = kernel.run_cycle(start + timedelta(seconds=2), start + timedelta(seconds=2))

    assert one["trace_id"] == "trace-test"
    assert one["cycle_id"] == "trace-test:1"
    assert two["cycle_id"] == "trace-test:2"
    assert one["causation_id"] == "ROOT:trace-test:1"


def test_runtime_modes_block_side_effects() -> None:
    item = WorkItem("item-1")

    suspended = MemoryAdapter(mode=RuntimeMode.SUSPENDED, items=[item])
    suspended_summary = make_kernel(suspended).run_cycle(
        datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC)
    )
    assert suspended_summary["items_blocked"] == 1
    assert suspended.side_effect_flags == []

    observe = MemoryAdapter(mode=RuntimeMode.OBSERVE_ONLY, items=[item])
    observe_summary = make_kernel(observe).run_cycle(datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC))
    assert observe_summary["items_blocked"] == 1
    assert observe.side_effect_flags == [False]

    active = MemoryAdapter(mode=RuntimeMode.ACTIVE, items=[item])
    active_summary = make_kernel(active).run_cycle(datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC))
    assert active_summary["items_processed"] == 1
    assert active.side_effect_flags == [True]


def test_reconnect_delay_and_exhaustion() -> None:
    assert compute_reconnect_delay_ms(ReconnectStrategy.FIXED, 100, 3) == 100
    assert compute_reconnect_delay_ms(ReconnectStrategy.LINEAR, 100, 3) == 300
    assert compute_reconnect_delay_ms(ReconnectStrategy.EXPONENTIAL_CAPPED, 100, 4, 500) == 500

    state = ReconnectState()
    config = TickerdConfig(reconnect_max_attempts=2)
    assert state.register_failure(config) == 100
    assert state.register_failure(config) == 100
    try:
        state.register_failure(config)
    except ReconnectExhausted:
        pass
    else:
        raise AssertionError("expected reconnect exhaustion")


def test_singleton_ownership_behavior() -> None:
    backend = InMemoryLockBackend()
    owner1 = OwnerInfo("owner-1", 1, "host", datetime.now(UTC))
    owner2 = OwnerInfo("owner-2", 2, "host", datetime.now(UTC))
    lease = backend.acquire(owner1, timeout_ms=1, stale_after_ms=60000)
    assert backend.current_owner().owner_id == "owner-1"  # type: ignore[union-attr]
    try:
        backend.acquire(owner2, timeout_ms=1, stale_after_ms=60000)
    except OwnershipError:
        pass
    else:
        raise AssertionError("expected singleton acquisition failure")
    lease.release()
    backend.acquire(owner2, timeout_ms=1, stale_after_ms=60000).release()


def test_graceful_shutdown_releases_lock_and_emits_shutdown() -> None:
    adapter = MemoryAdapter()
    events = ListEventSink()
    health = MemoryHealthSink()
    lock = InMemoryLockBackend()
    kernel = make_kernel(adapter, events, tick_interval_ms=1000)
    clock = FakeClock(datetime(2026, 1, 1, tzinfo=UTC))
    runner = ForegroundRunner(
        TickerdConfig(tick_interval_ms=1000),
        kernel=kernel,
        lock_backend=lock,
        health_sink=health,
        event_sink=events,
        clock=clock,
        install_signal_handlers=False,
    )

    result = runner.run(max_cycles=1)
    assert result.exit_code == 0
    assert result.reason == "requested"
    assert lock.current_owner() is None
    assert events.records[-1]["event"] == "shutdown"
    assert health.snapshots[-1].is_ready is False


def test_fatal_threshold_behavior() -> None:
    adapter = MemoryAdapter(items=[WorkItem("item-1")])
    adapter.raise_processing = True
    events = ListEventSink()
    health = MemoryHealthSink()
    kernel = make_kernel(adapter, events, tick_interval_ms=1000, max_consecutive_fatal_cycles=2)
    runner = ForegroundRunner(
        TickerdConfig(tick_interval_ms=1000, max_consecutive_fatal_cycles=2),
        kernel=kernel,
        lock_backend=InMemoryLockBackend(),
        health_sink=health,
        event_sink=events,
        clock=FakeClock(datetime(2026, 1, 1, tzinfo=UTC)),
        install_signal_handlers=False,
    )

    result = runner.run(max_cycles=5)
    assert result.exit_code == 2
    assert result.reason == "fatal_threshold_exceeded"
    assert any(record["event"] == "fatal_threshold_exceeded" for record in events.records)
    assert health.snapshots[-1].last_failure_reason == "fatal_threshold_exceeded"


def test_conformance_entry_point_accepts_minimal_adapter() -> None:
    adapter = MemoryAdapter(items=[WorkItem("item-1")])
    assert_basic_adapter_conformance(
        AdapterComponents(
            mode_reader=adapter,
            work_source=adapter,
            processor=adapter,
            reconciler=adapter,
        )
    )


class TickerdRuntimeTests(unittest.TestCase):
    def test_capability_descriptor_public_api_exact_identity_and_ordering(self) -> None:
        test_capability_descriptor_public_api_exact_identity_and_ordering()

    def test_capability_descriptor_claims_match_contract_tokens(self) -> None:
        test_capability_descriptor_claims_match_contract_tokens()

    def test_root_capability_contract_matches_packaged_descriptor(self) -> None:
        test_root_capability_contract_matches_packaged_descriptor()

    def test_cadence_and_no_burst_overrun_helpers(self) -> None:
        test_cadence_and_no_burst_overrun_helpers()

    def test_runner_no_burst_after_cycle_overrun(self) -> None:
        test_runner_no_burst_after_cycle_overrun()

    def test_reconcile_cadence_collapses_missed_boundaries(self) -> None:
        test_reconcile_cadence_collapses_missed_boundaries()

    def test_filtered_mode_suppresses_repeated_idle_cycle_summaries_in_jsonl(self) -> None:
        test_filtered_mode_suppresses_repeated_idle_cycle_summaries_in_jsonl()

    def test_verbose_mode_still_emits_per_cycle_summaries(self) -> None:
        test_verbose_mode_still_emits_per_cycle_summaries()

    def test_reconcile_cycle_retains_evidence_without_work(self) -> None:
        test_reconcile_cycle_retains_evidence_without_work()

    def test_work_and_failure_events_are_retained_in_filtered_mode(self) -> None:
        test_work_and_failure_events_are_retained_in_filtered_mode()

    def test_startup_shutdown_and_health_transitions_are_retained(self) -> None:
        test_startup_shutdown_and_health_transitions_are_retained()

    def test_filtering_does_not_change_worker_calls_summary_or_health(self) -> None:
        test_filtering_does_not_change_worker_calls_summary_or_health()

    def test_event_store_rotation_has_explicit_bounded_policy(self) -> None:
        test_event_store_rotation_has_explicit_bounded_policy()

    def test_bounded_event_sink_rejects_invalid_or_oversized_records(self) -> None:
        test_bounded_event_sink_rejects_invalid_or_oversized_records()

    def test_event_sink_write_failures_propagate_under_filtering(self) -> None:
        test_event_sink_write_failures_propagate_under_filtering()

    def test_safety_gate_allow_preserves_normal_execution(self) -> None:
        test_safety_gate_allow_preserves_normal_execution()

    def test_safety_gate_suspend_stops_before_work_discovery_and_reconciliation(self) -> None:
        test_safety_gate_suspend_stops_before_work_discovery_and_reconciliation()

    def test_safety_gate_terminate_nonzero_stops_before_work_and_releases_ownership(self) -> None:
        test_safety_gate_terminate_nonzero_stops_before_work_and_releases_ownership()

    def test_safety_gate_exception_fails_closed(self) -> None:
        test_safety_gate_exception_fails_closed()

    def test_safety_stop_reporting_failures_use_single_stderr_fallback_without_recursion(self) -> None:
        test_safety_stop_reporting_failures_use_single_stderr_fallback_without_recursion()

    def test_health_freshness_strict_and_non_strict(self) -> None:
        test_health_freshness_strict_and_non_strict()

    def test_cycle_identity_root_causation_and_monotonic_ids(self) -> None:
        test_cycle_identity_root_causation_and_monotonic_ids()

    def test_runtime_modes_block_side_effects(self) -> None:
        test_runtime_modes_block_side_effects()

    def test_reconnect_delay_and_exhaustion(self) -> None:
        test_reconnect_delay_and_exhaustion()

    def test_singleton_ownership_behavior(self) -> None:
        test_singleton_ownership_behavior()

    def test_graceful_shutdown_releases_lock_and_emits_shutdown(self) -> None:
        test_graceful_shutdown_releases_lock_and_emits_shutdown()

    def test_fatal_threshold_behavior(self) -> None:
        test_fatal_threshold_behavior()

    def test_conformance_entry_point_accepts_minimal_adapter(self) -> None:
        test_conformance_entry_point_accepts_minimal_adapter()


if __name__ == "__main__":
    unittest.main()
