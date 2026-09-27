from __future__ import annotations

import io
import json
import os
import select
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from test_runtime_kernel import MemoryAdapter
from tickerd.config import ConfigError, TickerdConfig
from tickerd.diagnostics import bounded_value
from tickerd.events import ListEventSink
from tickerd.kernel import RuntimeKernel
from tickerd.locks import FileLockBackend, FileLockLease, OwnershipError
from tickerd.runner import ForegroundRunner
from tickerd.sinks import MemoryHealthSink
from tickerd.types import HealthState, OwnerInfo, ProcessResult, ReconcileResult, RuntimeMode, SafetyDecision, WorkItem

START = datetime(2026, 1, 1, tzinfo=UTC)


class Clock:
    def __init__(self):
        self.elapsed = 0.0
        self.wall_offset = 0.0
        self.on_wait = None
        self.waits = []

    def now(self):
        return START + timedelta(seconds=self.elapsed + self.wall_offset)

    def monotonic(self):
        return self.elapsed

    def advance(self, seconds):
        self.elapsed += seconds

    def wait(self, seconds, wake):
        self.waits.append(seconds)
        if self.on_wait:
            self.on_wait(seconds, wake)
        elif not wake.is_set():
            self.advance(seconds)


class Events(ListEventSink):
    def __init__(self):
        super().__init__()
        self.attempts = []
        self.hook = None

    def emit(self, record):
        self.attempts.append(record)
        if self.hook:
            self.hook(record)
        super().emit(record)


class Health(MemoryHealthSink):
    def __init__(self):
        super().__init__()
        self.attempts = []
        self.hook = None

    def write(self, snapshot):
        self.attempts.append(snapshot)
        if self.hook:
            self.hook(snapshot)
        super().write(snapshot)


class Lease:
    def __init__(self, clock):
        self.clock = clock
        self.refreshes = []
        self.released = False
        self.renew_hook = None
        self.release_hook = None

    def refresh(self, now):
        self.refreshes.append((self.clock.monotonic(), now))
        if self.renew_hook:
            self.renew_hook()

    def release(self):
        self.released = True
        if self.release_hook:
            self.release_hook()


class Lock:
    def __init__(self, clock):
        self.lease = Lease(clock)
        self.acquire_hook = None

    def acquire(self, owner, **kwargs):
        if self.acquire_hook:
            self.acquire_hook()
        return self.lease


class Gate:
    def __init__(self, callback):
        self.callback = callback
        self.calls = 0

    def evaluate(self, context):
        self.calls += 1
        return self.callback()


def fail():
    raise OSError("injected")


def setup(adapter=None, gate=None, **kwargs):
    config = TickerdConfig(**kwargs)
    clock, events, health = Clock(), Events(), Health()
    adapter = adapter or MemoryAdapter(items=[WorkItem("one"), WorkItem("two")])
    kernel = RuntimeKernel(
        config,
        mode_reader=adapter,
        work_source=adapter,
        processor=adapter,
        reconciler=adapter,
        event_sink=events,
        trace_id="test",
    )
    lock = Lock(clock)
    runner = ForegroundRunner(
        config,
        kernel=kernel,
        lock_backend=lock,
        event_sink=events,
        health_sink=health,
        clock=clock,
        stderr=io.StringIO(),
        safety_gate=gate,
        install_signal_handlers=False,
    )
    return runner, adapter, clock, events, health, lock


class RobustnessTests(unittest.TestCase):
    def test_configuration_boundaries(self):
        for budget in (179, 300, 4096):
            self.assertEqual(TickerdConfig(terminal_stderr_max_bytes=budget).terminal_stderr_max_bytes, budget)
        for options in ({"terminal_stderr_max_bytes": 178}, {"safety_reason_max_bytes": 1}, {"tick_interval_ms": True}):
            with self.assertRaises(ConfigError):
                TickerdConfig(**options)
        TickerdConfig(safety_reason_max_bytes=2)

    def test_adapter_failures_and_recovery_all_modes(self):
        for mode in RuntimeMode:
            for empty in (False, True):
                for due in (False, True):
                    with self.subTest(mode=mode, empty=empty, due=due):
                        runner, adapter, clock, events, health, lock = setup(
                            MemoryAdapter(mode=mode, items=[] if empty else [WorkItem("x")])
                        )
                        k = runner.kernel
                        k.startup(clock.now())
                        first = k.run_cycle(clock.now(), clock.now())
                        self.assertTrue(first["cycle_success"])
                        previous = k.last_successful_cycle_id
                        original = adapter.list_work_items
                        adapter.list_work_items = lambda *args: fail()
                        failed = k.run_cycle(clock.now(), clock.now())
                        self.assertTrue(failed["cycle_failed"])
                        self.assertEqual(k.health_state, HealthState.DEGRADED)
                        self.assertEqual(k.last_successful_cycle_id, previous)
                        adapter.list_work_items = original
                        if due:
                            clock.advance(10)
                        final = k.run_cycle(clock.now(), clock.now())
                        self.assertTrue(final["cycle_success"])
                        self.assertEqual(k.health_state, HealthState.UP)
                        self.assertIsNone(k.last_failure_reason)
                        self.assertEqual(final["reconcile_ran"], due)
                        self.assertEqual(
                            [x["to_state"] for x in events.records if x["event"] == "health_transition"],
                            ["UP", "DEGRADED", "UP"],
                        )

    def test_adapter_exception_each_boundary_degrades(self):
        for method in ("read_mode", "list_work_items", "process_work_item", "reconcile"):
            with self.subTest(method=method):
                runner, adapter, clock, events, health, lock = setup()
                setattr(adapter, method, lambda *args, **kwargs: fail())
                summary = runner.kernel.run_cycle(clock.now(), clock.now())
                self.assertTrue(summary["cycle_failed"])
                self.assertEqual(runner.kernel.health_state, HealthState.DEGRADED)

    def test_success_resets_fatal_count_after_failure(self):
        runner, adapter, clock, events, health, lock = setup(
            max_consecutive_fatal_cycles=2, event_summary_mode="verbose"
        )
        calls = 0

        def discover(*args):
            nonlocal calls
            calls += 1
            if calls in (1, 3):
                fail()
            return []

        adapter.list_work_items = discover
        result = runner.run(max_cycles=4)
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(
            [x["cycle_success"] for x in events.records if x["event"] == "cycle_summary"], [False, True, False, True]
        )
        self.assertEqual(events.records[-1]["fatal_count"], 0)

    def test_shutdown_during_idle_starts_no_calls(self):
        runner, adapter, clock, events, health, lock = setup(tick_interval_ms=30000)
        clock.on_wait = lambda seconds, wake: runner.request_shutdown()
        result = runner.run()
        self.assertEqual(result.reason, "requested")
        self.assertEqual(adapter.list_calls, 0)
        self.assertEqual(runner.kernel.cycle_seq, 0)
        self.assertTrue(lock.lease.released)

    def test_shutdown_during_each_adapter_call_stops_next(self):
        for method in ("read_mode", "list_work_items", "process_work_item", "reconcile"):
            with self.subTest(method=method):
                runner, adapter, clock, events, health, lock = setup(max_reconcile_batches_per_tick=3)
                original = getattr(adapter, method)

                def callback(*args, **kwargs):
                    result = original(*args, **kwargs)
                    runner.request_shutdown()
                    self.assertFalse(lock.lease.released)
                    return result

                setattr(adapter, method, callback)
                result = runner.run()
                self.assertEqual(result.exit_code, 0)
                self.assertIsNone(runner.kernel.last_successful_cycle_id)
                if method == "read_mode":
                    self.assertEqual(adapter.list_calls, 0)
                if method == "list_work_items":
                    self.assertEqual(adapter.process_calls, 0)
                if method == "process_work_item":
                    self.assertEqual(adapter.process_calls, 1)
                if method == "reconcile":
                    self.assertEqual(adapter.reconcile_count, 1)
                self.assertIsNone(runner.kernel.last_reconcile_boundary_ms)

    def test_shutdown_failed_call_counts_once_and_grace_is_not_extended(self):
        for threshold, delay, reason in [
            (3, 0, "requested"),
            (1, 0, "fatal_threshold_exceeded"),
            (3, 4, "shutdown_grace_exceeded"),
        ]:
            with self.subTest(reason=reason):
                runner, adapter, clock, events, health, lock = setup(
                    max_consecutive_fatal_cycles=threshold, shutdown_grace_ms=3000
                )

                def process(*args, **kwargs):
                    runner.request_shutdown("first")
                    clock.advance(delay)
                    runner.request_shutdown("second")
                    return ProcessResult.failed("domain failure")

                adapter.process_work_item = process
                result = runner.run()
                self.assertEqual(result.reason, reason)
                self.assertEqual(events.records[-1]["fatal_count"], 1)
                self.assertTrue(events.records[-1]["completed_cycle"]["cycle_failed"])
                self.assertEqual(health.snapshots[-1].last_failure_reason, reason)

    def test_gate_shutdown_matrix(self):
        decisions = [
            (SafetyDecision.allow(), "requested"),
            (SafetyDecision.suspend("x"), "requested"),
            (SafetyDecision.terminate_nonzero("x"), "safety_terminate_nonzero"),
            (None, "safety_gate_invalid_decision"),
            ("raise", "safety_gate_evaluation_failed"),
        ]
        for decision, base_reason in decisions:
            for late in (False, True):
                with self.subTest(decision=decision, late=late):
                    runner, adapter, clock, events, health, lock = setup()

                    def evaluate():
                        runner.request_shutdown()
                        if late:
                            clock.advance(4)
                        if decision == "raise":
                            fail()
                        return decision

                    runner.safety_gate = Gate(evaluate)
                    result = runner.run()
                    expected = "shutdown_grace_exceeded" if late and base_reason == "requested" else base_reason
                    self.assertEqual(result.reason, expected)
                    self.assertEqual(adapter.list_calls, 0)
                    self.assertEqual(adapter.reconcile_count, 0)
                    self.assertEqual(len([x for x in health.attempts if x.state == HealthState.DOWN]), 1)
                    self.assertEqual(len([x for x in events.attempts if x.get("state") == "DOWN"]), 1)
                    self.assertEqual(health.snapshots[-1].last_failure_reason, expected)

    def test_invalid_gate_action_and_validation_exception(self):
        class BadDecision(SafetyDecision):
            def __getattribute__(self, name):
                if name == "action":
                    raise ValueError("invalid")
                return super().__getattribute__(name)

        for decision in (SafetyDecision("unknown"), BadDecision("allow")):
            runner, adapter, clock, events, health, lock = setup(gate=Gate(lambda: decision))
            self.assertEqual(runner.run().reason, "safety_gate_invalid_decision")
            self.assertEqual(adapter.list_calls, 0)

    def test_reconcile_checkpoint_outcomes(self):
        for outcome in ("ok", "failed", "exception", "intermediate_shutdown", "final_shutdown", "processing_failed"):
            with self.subTest(outcome=outcome):
                runner, adapter, clock, events, health, lock = setup(max_reconcile_batches_per_tick=2)
                count = 0

                def reconcile(*args, **kwargs):
                    nonlocal count
                    count += 1
                    if outcome == "intermediate_shutdown" and count == 1:
                        runner.request_shutdown()
                    if outcome == "final_shutdown" and count == 2:
                        runner.request_shutdown()
                    if outcome == "exception":
                        fail()
                    return ReconcileResult(ok=outcome != "failed")

                adapter.reconcile = reconcile
                if outcome == "processing_failed":
                    adapter.fail_processing = True
                result = runner.run(max_cycles=1) if "shutdown" not in outcome else runner.run()
                advanced = outcome in ("ok", "final_shutdown", "processing_failed")
                self.assertEqual(runner.kernel.last_reconcile_boundary_ms is not None, advanced)
                if outcome == "final_shutdown":
                    self.assertIsNone(runner.kernel.last_successful_cycle_id)
                self.assertEqual(result.exit_code, 0)

    def test_reconcile_retries_collapses_backward_and_restart(self):
        runner, adapter, clock, events, health, lock = setup()
        adapter.reconcile = lambda *args, **kwargs: ReconcileResult(ok=False)
        first = runner.kernel.run_cycle(clock.now(), clock.now())
        second = runner.kernel.run_cycle(clock.now(), clock.now())
        self.assertEqual(first["reconcile_boundary_ms"], second["reconcile_boundary_ms"])
        clock.advance(16)
        adapter.reconcile = lambda *args, **kwargs: ReconcileResult()
        runner.kernel.run_cycle(clock.now(), clock.now())
        checkpoint = runner.kernel.last_reconcile_boundary_ms
        self.assertGreater(checkpoint, first["reconcile_boundary_ms"])
        clock.wall_offset = -30
        self.assertFalse(runner.kernel.run_cycle(clock.now(), clock.now())["reconcile_ran"])
        self.assertEqual(runner.kernel.last_reconcile_boundary_ms, checkpoint)
        fresh, *_ = setup()
        self.assertIsNone(fresh.kernel.last_reconcile_boundary_ms)
        self.assertTrue(fresh.kernel.run_cycle(clock.now(), clock.now())["reconcile_ran"])

    def test_ordinary_sink_failure_positions_no_retries(self):
        for sink in ("event", "health"):
            for phase in ("startup", "cycle", "shutdown"):
                with self.subTest(sink=sink, phase=phase):
                    runner, adapter, clock, events, health, lock = setup(health_emit_interval_ms=60000)
                    target = events if sink == "event" else health
                    failures = []

                    def hook(value):
                        name = value.get("event") if sink == "event" else value.state.value
                        if (
                            name
                            in {
                                "startup": ["startup", "DEGRADED"],
                                "cycle": ["cycle_summary", "UP"],
                                "shutdown": ["shutdown", "DOWN"],
                            }[phase]
                        ):
                            failures.append(name)
                            fail()

                    target.hook = hook
                    result = runner.run(max_cycles=1)
                    self.assertEqual(result.reason, sink + "_sink_failed")
                    self.assertEqual(len(failures), 1)
                    self.assertTrue(lock.lease.released)
                    self.assertFalse(health.attempts[-1].is_ready if sink == "event" else runner.kernel.is_ready)
                    if phase in ("startup", "cycle"):
                        self.assertIsNone(runner.kernel.last_successful_cycle_id)

    def test_reconciliation_commit_survives_later_sink_failure(self):
        runner, adapter, clock, events, health, lock = setup()
        events.hook = lambda record: fail() if record["event"] == "cycle_summary" else None
        self.assertEqual(runner.run(max_cycles=1).reason, "event_sink_failed")
        self.assertIsNotNone(runner.kernel.last_reconcile_boundary_ms)
        self.assertIsNone(runner.kernel.last_successful_cycle_id)
        self.assertFalse(json.loads(runner.stderr.getvalue())["completed_cycle"]["cycle_success"])

    def test_completion_evidence_is_provisional_until_publication_succeeds(self):
        for failure in (None, "transition", "summary", "health"):
            with self.subTest(failure=failure):
                runner, adapter, clock, events, health, lock = setup()
                if failure == "health":
                    health.hook = lambda snapshot: fail() if snapshot.state == HealthState.UP else None
                elif failure is not None:
                    target = "health_transition" if failure == "transition" else "cycle_summary"
                    events.hook = lambda record: fail() if record["event"] == target else None
                result = runner.run(max_cycles=1)
                evidence = [x for x in events.records if x["event"] in ("health_transition", "cycle_summary")]
                self.assertTrue(all(x["provisional"] is True for x in evidence))
                for record in evidence:
                    if record["event"] == "cycle_summary":
                        self.assertTrue(record["cycle_success"])
                        self.assertFalse(record["completion_committed"])
                terminal = (
                    json.loads(runner.stderr.getvalue()) if failure in ("transition", "summary") else events.records[-1]
                )
                self.assertEqual(terminal["completed_cycle"]["completion_committed"], failure is None)
                self.assertEqual(terminal["completed_cycle"]["cycle_success"], failure is None)
                self.assertEqual(result.cycles_completed, 1 if failure is None else 0)
                self.assertEqual(result.exit_code, 0 if failure is None else 1)
                self.assertEqual(runner.kernel.last_successful_cycle_id, "test:1" if failure is None else None)
                self.assertEqual(any(x.state == HealthState.UP for x in health.snapshots), failure is None)

    def test_direct_kernel_completion_confirmation_and_failed_publication(self):
        for fails in (False, True):
            with self.subTest(fails=fails):
                runner, adapter, clock, events, health, lock = setup()
                if fails:
                    events.hook = lambda record: fail() if record["event"] == "cycle_summary" else None
                    with self.assertRaises(OSError):
                        runner.kernel.run_cycle(clock.now(), clock.now())
                    self.assertIsNone(runner.kernel.last_successful_cycle_id)
                    self.assertFalse(runner.kernel._cycle_summary["cycle_success"])
                    self.assertFalse(runner.kernel._cycle_summary["completion_committed"])
                else:
                    summary = runner.kernel.run_cycle(clock.now(), clock.now())
                    self.assertTrue(summary["completion_committed"])
                    self.assertTrue(summary["cycle_success"])
                self.assertTrue(all(x["provisional"] for x in events.records))

    def test_detailed_stderr_has_canonical_event_and_outcome(self):
        for cause in ("requested", "acquisition", "fatal", "suspend", "terminate_nonzero"):
            with self.subTest(cause=cause):
                runner, adapter, clock, events, health, lock = setup(max_consecutive_fatal_cycles=1)
                if cause == "acquisition":
                    lock.acquire_hook = fail
                elif cause == "fatal":
                    adapter.fail_processing = True
                elif cause in ("suspend", "terminate_nonzero"):
                    runner.safety_gate = Gate(lambda: SafetyDecision(cause, "unsafe"))
                events.hook = lambda record: fail() if record.get("state") == "DOWN" else None
                result = runner.run(max_cycles=1)
                record = json.loads(runner.stderr.getvalue())
                safety = cause in ("suspend", "terminate_nonzero")
                self.assertEqual(record["event"], "safety_stop" if safety else "runtime_stop")
                self.assertEqual(record["outcome"], cause if safety else "terminate_nonzero")
                self.assertFalse(record["truncated"])
                self.assertIn("terminal_reason", record)
                self.assertEqual(record["reporting_failures"], ["event_sink_unavailable"])
                self.assertEqual(result.exit_code == 0, cause == "suspend")

    def test_invalid_discovered_items_follow_adapter_failure_path(self):
        class RaisingItem:
            @property
            def item_id(self):
                raise RuntimeError("broken identifier")

        for mode in RuntimeMode:
            for item in (object(), WorkItem(123), RaisingItem()):
                with self.subTest(mode=mode, item=type(item).__name__):
                    adapter = MemoryAdapter(mode=mode, items=[WorkItem("valid"), item])
                    runner, adapter, clock, events, health, lock = setup(adapter, max_consecutive_fatal_cycles=2)
                    result = runner.run()
                    self.assertEqual(result.reason, "fatal_threshold_exceeded")
                    self.assertEqual(adapter.list_calls, 2)
                    self.assertEqual(adapter.process_calls, 0)
                    self.assertEqual(adapter.reconcile_count, 0)
                    self.assertTrue(lock.lease.released)
                    self.assertEqual(health.snapshots[-1].state, HealthState.DOWN)
                    self.assertFalse(health.snapshots[-1].is_ready)
                    self.assertIsNone(runner.kernel.last_successful_cycle_id)
                    failed = [x for x in events.records if x["event"] == "cycle_summary"]
                    self.assertEqual(len(failed), 1)
                    self.assertTrue(failed[0]["cycle_failed"])
                    self.assertFalse(failed[0]["cycle_success"])
                    self.assertTrue(any(x.last_failure_reason for x in health.snapshots if x.is_ready))

    def test_discovered_identifier_is_not_read_again_after_validation(self):
        class SingleReadItem:
            reads = 0

            @property
            def item_id(self):
                self.reads += 1
                if self.reads > 1:
                    raise RuntimeError("identifier read twice")
                return "one"

        for status in ("blocked", "failed", "suspended"):
            with self.subTest(status=status):
                item = SingleReadItem()
                adapter = MemoryAdapter(items=[item])
                if status == "suspended":
                    adapter.mode = RuntimeMode.SUSPENDED
                elif status == "failed":
                    adapter.fail_processing = True
                else:
                    adapter.mode = RuntimeMode.OBSERVE_ONLY
                runner, adapter, clock, events, health, lock = setup(adapter)
                self.assertEqual(runner.run(max_cycles=1).exit_code, 0)
                self.assertEqual(item.reads, 1)
                self.assertEqual([x["item_id"] for x in events.records if "item_id" in x], ["one"])

    def test_mismatched_event_sinks_rejected_before_side_effects(self):
        runner, adapter, clock, events, health, lock = setup()
        other = Events()
        with self.assertRaisesRegex(ValueError, "same event sink instance"):
            ForegroundRunner(
                runner.config, kernel=runner.kernel, lock_backend=lock, health_sink=health, event_sink=other
            )
        acquisitions = []
        lock.acquire_hook = lambda: acquisitions.append(True)
        runner.kernel.event_sink = other
        with patch("tickerd.runner.signal.signal") as signal_call:
            with self.assertRaisesRegex(ValueError, "same event sink instance"):
                runner.run(max_cycles=1)
            signal_call.assert_not_called()
        self.assertEqual(acquisitions, [])
        self.assertEqual(events.attempts, [])
        self.assertEqual(other.attempts, [])
        self.assertEqual(health.attempts, [])
        self.assertIs(runner.kernel.event_sink, other)
        runner.kernel.event_sink = events
        self.assertEqual(runner.run(max_cycles=1).exit_code, 0)
        self.assertIs(runner.kernel.event_sink, events)

    def test_terminal_reporting_order_and_all_compact_encodings(self):
        lengths = []
        for action in ("runtime", "suspend", "terminate_nonzero"):
            for fail_health in (False, True):
                with self.subTest(action=action, health=fail_health):
                    runner, adapter, clock, events, health, lock = setup(
                        terminal_stderr_max_bytes=179, health_emit_interval_ms=60000
                    )
                    if action != "runtime":
                        runner.safety_gate = Gate(lambda: SafetyDecision(action, "x" * 1000, {"x": "y" * 1000}))
                    order = []

                    def health_hook(snapshot):
                        if snapshot.state == HealthState.DOWN:
                            order.append("health")
                            if fail_health:
                                fail()

                    def event_hook(record):
                        if record.get("state") == "DOWN":
                            order.append("event")
                            self.assertEqual(
                                record["reporting_failures"], ["health_sink_unavailable"] if fail_health else []
                            )
                            fail()

                    health.hook, events.hook = health_hook, event_hook
                    result = runner.run(max_cycles=1)
                    lines = runner.stderr.getvalue().splitlines(True)
                    self.assertEqual(len(lines), 1)
                    self.assertEqual(order, ["health", "event"])
                    record = json.loads(lines[0])
                    self.assertEqual(
                        list(record), ["event", "outcome", "state", "readiness", "reporting_failures", "truncated"]
                    )
                    self.assertEqual(record["outcome"], "terminate_nonzero" if action == "runtime" else action)
                    self.assertLessEqual(len(lines[0].encode()), 179)
                    lengths.append(len(lines[0].encode()))
                    self.assertEqual(result.exit_code == 0, action == "suspend")
        self.assertEqual(max(lengths), 179)

    def test_health_snapshot_does_not_get_rewritten_on_later_event_failure(self):
        runner, adapter, clock, events, health, lock = setup()
        events.hook = lambda record: fail() if record["event"] == "shutdown" else None
        self.assertEqual(runner.run(max_cycles=1).reason, "event_sink_failed")
        self.assertEqual(health.snapshots[-1].last_failure_reason, "requested")
        self.assertEqual(runner.kernel.last_failure_reason, "event_sink_failed")
        self.assertEqual(len([x for x in health.attempts if x.state == HealthState.DOWN]), 1)

    def test_maintenance_idle_no_durable_heartbeat_records(self):
        runner, adapter, clock, events, health, lock = setup(
            tick_interval_ms=10000, owner_heartbeat_interval_ms=2000, health_emit_interval_ms=3000
        )
        result = runner.run(max_cycles=1)
        self.assertEqual(result.exit_code, 0)
        self.assertEqual([t for t, _ in lock.lease.refreshes], [2, 4, 6, 8, 10])
        periodic = [
            (s.snapshot_ts_utc - START).total_seconds() for s in health.snapshots if s.state == HealthState.DEGRADED
        ]
        self.assertEqual(periodic, [0, 3, 6, 9])
        self.assertEqual(len([x for x in events.records if x["event"] == "cycle_summary"]), 1)
        self.assertTrue(all(x["event"] not in ("heartbeat", "health_snapshot") for x in events.records))

    def test_maintenance_completion_anchor_and_publication_time(self):
        runner, adapter, clock, events, health, lock = setup(
            tick_interval_ms=10000, owner_heartbeat_interval_ms=2000, health_emit_interval_ms=3000
        )

        def renew():
            clock.advance(0.5)

        lock.lease.renew_hook = renew

        # Stop after three renewals so no cycle work is involved.
        def wait(seconds, wake):
            if len(lock.lease.refreshes) >= 3:
                runner.request_shutdown()
            else:
                clock.advance(seconds)

        clock.on_wait = wait
        runner.run()
        self.assertEqual([t for t, _ in lock.lease.refreshes], [2, 4.5, 7])
        runner, adapter, clock, events, health, lock = setup()
        original = adapter.process_work_item

        def process(*args, **kwargs):
            clock.advance(2.5)
            return original(*args, **kwargs)

        adapter.process_work_item = process
        runner.run(max_cycles=1)
        self.assertEqual(health.snapshots[-2].snapshot_ts_utc, clock.now())
        self.assertGreater((health.snapshots[-2].snapshot_ts_utc - START).total_seconds(), 1)

    def test_immediate_health_resets_deadline(self):
        runner, adapter, clock, events, health, lock = setup(tick_interval_ms=1000, health_emit_interval_ms=1500)
        runner.run(max_cycles=3)
        times = [(s.snapshot_ts_utc - START).total_seconds() for s in health.snapshots]
        self.assertEqual(times, [0, 1, 2, 3, 3])

    def test_monotonic_deadlines_survive_wall_jump(self):
        runner, adapter, clock, events, health, lock = setup(tick_interval_ms=10000, health_emit_interval_ms=1000)

        def wait(seconds, wake):
            clock.advance(seconds)
            if clock.elapsed == 1:
                clock.wall_offset = -3600
            if clock.elapsed >= 3:
                runner.request_shutdown()

        clock.on_wait = wait
        runner.run()
        self.assertEqual([t for t, _ in lock.lease.refreshes], [1, 2])
        self.assertEqual(adapter.list_calls, 0)

    def test_lease_expiry_after_callback_stops_later_calls(self):
        runner, adapter, clock, events, health, lock = setup()

        def process(*args, **kwargs):
            adapter.process_calls += 1
            clock.advance(10)
            return ProcessResult.processed()

        adapter.process_work_item = process
        lock.lease.renew_hook = lambda: fail() if clock.monotonic() > 5 else None
        result = runner.run(max_cycles=1)
        self.assertEqual(result.reason, "ownership_renewal_failed")
        self.assertEqual(adapter.process_calls, 1)
        self.assertEqual(adapter.reconcile_count, 0)
        self.assertTrue(lock.lease.released)

    def test_suspension_retains_ownership_even_all_reporting_fails(self):
        runner, adapter, clock, events, health, lock = setup(
            gate=Gate(lambda: SafetyDecision.suspend("unsafe")), health_emit_interval_ms=60000
        )
        health.hook = lambda snapshot: fail() if snapshot.state == HealthState.DOWN else None
        events.hook = lambda record: fail() if record["event"] == "safety_stop" else None

        class BrokenStderr:
            calls = 0

            def write(self, text):
                self.calls += 1
                fail()

        runner.stderr = BrokenStderr()

        def wait(seconds, wake):
            self.assertFalse(lock.lease.released)
            clock.advance(seconds)
            if clock.elapsed >= 4:
                runner.request_shutdown()

        clock.on_wait = wait
        result = runner.run()
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(runner.safety_gate.calls, 1)
        self.assertEqual(adapter.list_calls, 0)
        self.assertGreaterEqual(len(lock.lease.refreshes), 3)
        self.assertEqual(runner.stderr.calls, 1)
        self.assertEqual(len([x for x in health.attempts if x.state == HealthState.DOWN]), 1)

    def test_suspension_renewal_failure_exits_nonzero_without_new_health(self):
        runner, adapter, clock, events, health, lock = setup(gate=Gate(lambda: SafetyDecision.suspend("unsafe")))
        lock.lease.renew_hook = lambda: fail() if clock.elapsed >= 2 else None
        result = runner.run()
        self.assertEqual(result.reason, "ownership_renewal_failed")
        self.assertEqual(health.snapshots[-1].last_failure_reason, "safety_suspend")
        self.assertEqual(runner.kernel.last_failure_reason, "ownership_renewal_failed")
        self.assertEqual(len([x for x in health.attempts if x.state == HealthState.DOWN]), 1)

    def test_cleanup_failure_evidence_and_first_observed_precedence(self):
        for prior in ("none", "event_failed", "stderr_failed"):
            with self.subTest(prior=prior):
                runner, adapter, clock, events, health, lock = setup(terminal_stderr_max_bytes=179)
                lock.lease.release_hook = fail
                if prior != "none":
                    events.hook = lambda record: fail() if record["event"] == "shutdown" else None

                class Broken(io.StringIO):
                    calls = 0

                    def write(self, text):
                        self.calls += 1
                        fail()

                if prior == "stderr_failed":
                    runner.stderr = Broken()
                result = runner.run(max_cycles=1)
                self.assertEqual(result.reason, "ownership_release_failed" if prior == "none" else "event_sink_failed")
                self.assertEqual(health.snapshots[-1].last_failure_reason, "requested")
                if prior == "stderr_failed":
                    self.assertEqual(runner.stderr.calls, 1)
                else:
                    records = [json.loads(x) for x in runner.stderr.getvalue().splitlines()]
                    self.assertEqual(len(records), 1 if prior == "none" else 2)
                    self.assertEqual(records[-1]["reason"], "ownership_release_failed")
                    self.assertTrue(all(len(x.encode()) <= 179 for x in runner.stderr.getvalue().splitlines(True)))

    def test_cleanup_still_restores_each_signal_handler(self):
        runner, adapter, clock, events, health, lock = setup()
        lock.lease.release_hook = fail
        runner._previous_handlers = {signal.SIGINT: signal.SIG_DFL, signal.SIGTERM: signal.SIG_DFL}
        with patch("tickerd.runner.signal.signal", side_effect=[OSError("bad"), None]) as restore:
            result = runner.run(max_cycles=1)
        self.assertEqual(restore.call_count, 2)
        self.assertEqual(result.reason, "ownership_release_failed")
        self.assertEqual(len(runner.stderr.getvalue().splitlines()), 1)

    def test_acquisition_failure_does_not_write_health(self):
        runner, adapter, clock, events, health, lock = setup()
        lock.acquire_hook = fail
        result = runner.run()
        self.assertEqual(result.reason, "ownership_acquisition_failed")
        self.assertEqual(health.attempts, [])
        self.assertEqual(adapter.list_calls, 0)

    def test_normalization_is_bounded_and_never_calls_consumer_str(self):
        class Hostile:
            def __str__(self):
                raise AssertionError("consumer str invoked")

        cyclic = {}
        cyclic["self"] = cyclic
        deep = {}
        node = deep
        for _ in range(200):
            node["child"] = {}
            node = node["child"]
        for facts in (cyclic, deep, {"object": Hostile(), "nan": float("nan"), "big": 2**10000}, {"é": "界" * 10000}):
            for budget in (2, 64, 2048):
                normalized, omitted = bounded_value(facts, budget, facts=True)
                self.assertTrue(omitted)
                self.assertLessEqual(len(json.dumps(normalized, separators=(",", ":")).encode()), budget)
        for action in ("suspend", "terminate_nonzero"):
            runner, adapter, clock, events, health, lock = setup(
                gate=Gate(lambda: SafetyDecision(action, "é" * 10000, cyclic)), safety_reason_max_bytes=2
            )
            result = runner.run(max_cycles=1)
            terminal = next(x for x in events.records if x["event"] == "safety_stop")
            self.assertEqual(terminal["safety_outcome"], action)
            self.assertEqual(terminal["reason"], "")
            self.assertEqual(terminal["reason_facts"], {})
            self.assertTrue(terminal["truncated"])
            self.assertEqual(result.exit_code == 0, action == "suspend")

    def test_partial_file_acquisition_failure_releases_with_traceback_held(self):
        with tempfile.TemporaryDirectory() as td:
            backend = FileLockBackend(Path(td) / "lock", Path(td) / "owner.json")
            owner = OwnerInfo("x", os.getpid(), "host", START)
            retained = None
            with patch.object(FileLockLease, "refresh", side_effect=OSError("write failed")):
                try:
                    backend.acquire(owner, timeout_ms=1, stale_after_ms=1)
                except OSError as exc:
                    retained = exc
            self.assertIsNotNone(retained.__traceback__)
            lease = backend.acquire(owner, timeout_ms=1, stale_after_ms=1)
            lease.release()
            lease.release()

    def test_other_cleanup_failure_has_canonical_reason(self):
        runner, adapter, clock, events, health, lock = setup()
        runner._previous_handlers = {signal.SIGINT: signal.SIG_DFL}
        with patch("tickerd.runner.signal.signal", side_effect=OSError("restore")):
            result = runner.run(max_cycles=1)
        self.assertEqual(result.reason, "cleanup_failed")
        self.assertEqual(json.loads(runner.stderr.getvalue())["reason"], "cleanup_failed")
        self.assertEqual(health.snapshots[-1].last_failure_reason, "requested")

    def test_adapter_failure_retained_when_failure_event_sink_breaks(self):
        runner, adapter, clock, events, health, lock = setup()
        adapter.fail_processing = True
        events.hook = lambda record: fail() if record["event"] == "work_item_failed" else None
        result = runner.run(max_cycles=1)
        self.assertEqual(result.reason, "event_sink_failed")
        fallback = json.loads(runner.stderr.getvalue())
        self.assertEqual(fallback["fatal_count"], 1)
        self.assertTrue(fallback["completed_cycle"]["cycle_failed"])

    def test_partial_acquisition_cleanup_failure_is_observable(self):
        from tickerd.locks import AcquisitionCleanupError

        runner, adapter, clock, events, health, lock = setup()

        def acquire():
            raise AcquisitionCleanupError("release after acquire failed")

        lock.acquire_hook = acquire
        result = runner.run()
        self.assertEqual(result.reason, "ownership_acquisition_failed")
        self.assertEqual(health.attempts, [])
        self.assertEqual(json.loads(runner.stderr.getvalue())["reason"], "ownership_release_failed")

    def test_inmemory_lease_cannot_renew_after_expiry_or_replace_successor(self):
        from tickerd.locks import InMemoryLockBackend

        backend = InMemoryLockBackend()
        first = backend.acquire(OwnerInfo("one", 1, "host", START), timeout_ms=1, stale_after_ms=1)
        with self.assertRaises(OwnershipError):
            first.refresh(backend.current_owner().heartbeat_ts_utc + timedelta(seconds=1))
        # Same textual identity does not confer ownership of a successor's lease.
        backend._owner = None
        second = backend.acquire(OwnerInfo("one", 1, "host", START), timeout_ms=1, stale_after_ms=60000)
        with self.assertRaises(OwnershipError):
            first.refresh(datetime.now(UTC))
        first.release()
        self.assertIsNotNone(backend.current_owner())
        second.release()

    def test_metadata_blocking_error_is_not_retried_as_lock_contention(self):
        with tempfile.TemporaryDirectory() as td:
            backend = FileLockBackend(Path(td) / "lock", Path(td) / "owner")
            owner = OwnerInfo("x", os.getpid(), "host", START)
            with patch.object(FileLockLease, "refresh", side_effect=BlockingIOError("metadata")) as refresh:
                with self.assertRaises(BlockingIOError):
                    backend.acquire(owner, timeout_ms=1000, stale_after_ms=1000)
                self.assertEqual(refresh.call_count, 1)
            backend.acquire(owner, timeout_ms=1, stale_after_ms=1).release()

    def test_due_health_at_final_batch_coalesces_with_completion(self):
        runner, adapter, clock, events, health, lock = setup()

        def reconcile(*args, **kwargs):
            clock.advance(5)
            return ReconcileResult()

        adapter.reconcile = reconcile
        runner.run(max_cycles=1)
        at_completion = [
            snapshot for snapshot in health.snapshots if snapshot.snapshot_ts_utc == START + timedelta(seconds=6)
        ]
        self.assertEqual([snapshot.state for snapshot in at_completion], [HealthState.UP, HealthState.DOWN])


class ProcessIntegrationTests(unittest.TestCase):
    def start_child(self, source, *args):
        env = dict(
            os.environ,
            PYTHONPATH=os.pathsep.join([str(Path("src").resolve()), str(Path("tests").resolve())]),
            PYTHONDONTWRITEBYTECODE="1",
        )
        child = subprocess.Popen(
            [sys.executable, "-u", "-c", source, *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        self.addCleanup(self.stop_child, child)
        return child

    @staticmethod
    def stop_child(child):
        if child.poll() is None:
            child.kill()
        child.communicate(timeout=5)

    def ready(self, child):
        readable, _, _ = select.select([child.stdout], [], [], 5)
        self.assertTrue(readable, "child did not become ready")
        self.assertEqual(child.stdout.readline().strip(), "READY")

    def test_sigterm_wakes_long_idle_and_releases_real_lock(self):
        with tempfile.TemporaryDirectory() as td:
            child = self.start_child(
                """
import sys
from pathlib import Path
from tickerd import TickerdConfig, RuntimeKernel, ForegroundRunner
from tickerd.events import ListEventSink
from tickerd.locks import FileLockBackend
from tickerd.sinks import MemoryHealthSink
from test_runtime_kernel import MemoryAdapter
class Health(MemoryHealthSink):
    def write(self,snapshot):
        super().write(snapshot)
        if len(self.snapshots)==1: print('READY',flush=True)
config=TickerdConfig(tick_interval_ms=30000)
adapter=MemoryAdapter();events=ListEventSink();health=Health();p=Path(sys.argv[1])
k=RuntimeKernel(config,mode_reader=adapter,work_source=adapter,processor=adapter,reconciler=adapter,event_sink=events)
runner=ForegroundRunner(config,kernel=k,lock_backend=FileLockBackend(p/'lock',p/'owner'),health_sink=health,event_sink=events)
result=runner.run()
assert adapter.list_calls==0
assert health.snapshots[-1].last_failure_reason=='requested'
raise SystemExit(result.exit_code)
""",
                td,
            )
            self.ready(child)
            start = time.monotonic()
            child.send_signal(signal.SIGTERM)
            stdout, stderr = child.communicate(timeout=5)
            self.assertEqual(child.returncode, 0, stderr)
            self.assertLess(time.monotonic() - start, 5)
            backend = FileLockBackend(Path(td) / "lock", Path(td) / "owner")
            backend.acquire(OwnerInfo("next", os.getpid(), "host", START), timeout_ms=1, stale_after_ms=1).release()

    def test_sigterm_drains_only_inflight_call_under_real_lock(self):
        with tempfile.TemporaryDirectory() as td:
            child = self.start_child(
                """
import sys,time
from pathlib import Path
from tickerd import TickerdConfig, RuntimeKernel, ForegroundRunner, WorkItem
from tickerd.events import ListEventSink
from tickerd.locks import FileLockBackend
from tickerd.sinks import MemoryHealthSink
from test_runtime_kernel import MemoryAdapter
class Adapter(MemoryAdapter):
    def process_work_item(self,*args,**kwargs):
        print('READY',flush=True)
        time.sleep(0.4)
        return super().process_work_item(*args,**kwargs)
config=TickerdConfig(tick_interval_ms=10,shutdown_grace_ms=50)
adapter=Adapter(items=[WorkItem('one'),WorkItem('two')]);events=ListEventSink();health=MemoryHealthSink();p=Path(sys.argv[1])
k=RuntimeKernel(config,mode_reader=adapter,work_source=adapter,processor=adapter,reconciler=adapter,event_sink=events)
runner=ForegroundRunner(config,kernel=k,lock_backend=FileLockBackend(p/'lock',p/'owner'),health_sink=health,event_sink=events)
result=runner.run()
assert adapter.process_calls==1 and adapter.reconcile_count==0
assert result.reason=='shutdown_grace_exceeded'
raise SystemExit(result.exit_code)
""",
                td,
            )
            self.ready(child)
            child.send_signal(signal.SIGTERM)
            backend = FileLockBackend(Path(td) / "lock", Path(td) / "owner")
            owner = OwnerInfo("next", os.getpid(), "host", START)
            with self.assertRaises(OwnershipError):
                backend.acquire(owner, timeout_ms=10, stale_after_ms=1)
            stdout, stderr = child.communicate(timeout=5)
            self.assertEqual(child.returncode, 1, stderr)
            backend.acquire(owner, timeout_ms=1, stale_after_ms=1).release()

    def test_real_file_contention_preserves_owner_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            child = self.start_child(
                """
import sys,time,os
from pathlib import Path
from datetime import datetime,UTC
from tickerd.locks import FileLockBackend
from tickerd.types import OwnerInfo
p=Path(sys.argv[1]);b=FileLockBackend(p/'lock',p/'owner')
lock=b.acquire(OwnerInfo('first',os.getpid(),'host',datetime.now(UTC)),timeout_ms=1,stale_after_ms=1)
print('READY',flush=True)
time.sleep(30)
""",
                td,
            )
            self.ready(child)
            backend = FileLockBackend(Path(td) / "lock", Path(td) / "owner")
            original = (Path(td) / "owner").read_bytes()
            with self.assertRaises(OwnershipError):
                backend.acquire(OwnerInfo("second", os.getpid(), "host", START), timeout_ms=10, stale_after_ms=60000)
            self.assertEqual((Path(td) / "owner").read_bytes(), original)
