from __future__ import annotations

import unittest
from datetime import UTC, datetime, timedelta

from tickerd.backoff import ReconnectExhausted, ReconnectState, compute_reconnect_delay_ms
from tickerd.config import TickerdConfig
from tickerd.conformance import AdapterComponents, assert_basic_adapter_conformance
from tickerd.events import ListEventSink
from tickerd.health import compute_health_freshness
from tickerd.kernel import RuntimeKernel
from tickerd.locks import InMemoryLockBackend, OwnershipError
from tickerd.runner import ForegroundRunner
from tickerd.sinks import MemoryHealthSink
from tickerd.time import next_scheduled_tick_after_cycle_end, next_tick_boundary_ms, reconcile_due
from tickerd.types import (
    CycleEnvelope,
    HealthFailMode,
    HealthSnapshot,
    HealthState,
    OwnerInfo,
    ProcessResult,
    ReconcileResult,
    ReconnectStrategy,
    RuntimeMode,
    WorkItem,
)


class FakeClock:
    def __init__(self, start: datetime) -> None:
        self.current = start
        self.sleeps: list[float] = []

    def now(self) -> datetime:
        return self.current

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.current += timedelta(seconds=seconds)


class MemoryAdapter:
    def __init__(self, *, mode: RuntimeMode = RuntimeMode.ACTIVE, items: list[WorkItem] | None = None) -> None:
        self.mode = mode
        self.items = items or []
        self.side_effect_flags: list[bool] = []
        self.reconcile_count = 0
        self.fail_processing = False
        self.raise_processing = False

    def read_mode(self) -> RuntimeMode:
        return self.mode

    def list_work_items(self, envelope: CycleEnvelope, limit: int) -> list[WorkItem]:
        return self.items[:limit]

    def process_work_item(
        self,
        item: WorkItem,
        envelope: CycleEnvelope,
        *,
        side_effects_allowed: bool,
    ) -> ProcessResult:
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


def test_cadence_and_no_burst_overrun_helpers() -> None:
    assert next_tick_boundary_ms(1001, 1000) == 2000
    assert next_tick_boundary_ms(3000, 1000) == 4000
    assert next_scheduled_tick_after_cycle_end(3500, 1000) == 4000
    assert next_scheduled_tick_after_cycle_end(9100, 1000) == 10000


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

    second = kernel.run_cycle(start + timedelta(seconds=17, milliseconds=500), start + timedelta(seconds=17, milliseconds=500))
    assert second["reconcile_ran"] is False
    assert adapter.reconcile_count == 1

    due, boundary = reconcile_due(17999, 5000, 5000)
    assert due is True
    assert boundary == 15000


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
    suspended_summary = make_kernel(suspended).run_cycle(datetime(2026, 1, 1, tzinfo=UTC), datetime(2026, 1, 1, tzinfo=UTC))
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
    assert result.reason == "max_cycles_reached"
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
    def test_cadence_and_no_burst_overrun_helpers(self) -> None:
        test_cadence_and_no_burst_overrun_helpers()

    def test_runner_no_burst_after_cycle_overrun(self) -> None:
        test_runner_no_burst_after_cycle_overrun()

    def test_reconcile_cadence_collapses_missed_boundaries(self) -> None:
        test_reconcile_cadence_collapses_missed_boundaries()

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
