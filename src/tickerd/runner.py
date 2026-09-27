from __future__ import annotations

import os
import signal
import socket
import sys
from dataclasses import dataclass
from threading import Event
from typing import Any, TextIO

from .config import TickerdConfig
from .diagnostics import bounded_value, json_line
from .kernel import CycleInterrupted, RuntimeKernel
from .locks import AcquisitionCleanupError
from .protocols import EventSink, HealthSink, LockBackend, OwnershipLease, SafetyGate
from .time import Clock, SystemClock, datetime_to_ms, ms_to_datetime, next_tick_boundary_ms
from .types import OwnerInfo, SafetyAction, SafetyContext, SafetyDecision


@dataclass(frozen=True)
class RunnerResult:
    exit_code: int
    reason: str
    cycles_completed: int


class InfrastructureFailure(Exception):
    """A sink or ownership failure already recorded by the runner."""


class _GuardedEvents:
    def __init__(self, runner: ForegroundRunner) -> None:
        self.runner = runner

    def emit(self, record: dict[str, Any]) -> None:
        self.runner._emit_event(record)


class ForegroundRunner:
    def __init__(
        self,
        config: TickerdConfig,
        *,
        kernel: RuntimeKernel,
        lock_backend: LockBackend,
        health_sink: HealthSink,
        event_sink: EventSink,
        clock: Clock | None = None,
        owner_id: str | None = None,
        install_signal_handlers: bool = True,
        safety_gate: SafetyGate | None = None,
        stderr: TextIO | None = None,
    ) -> None:
        if kernel.event_sink is not event_sink:
            raise ValueError("runner and kernel must share the same event sink instance")
        self.config = config
        self.kernel = kernel
        self.lock_backend = lock_backend
        self.health_sink = health_sink
        self.event_sink = event_sink
        self.clock = clock or SystemClock()
        self.owner_id = owner_id or f"{socket.gethostname()}:{os.getpid()}:{kernel.trace_id}"
        self.install_signal_handlers = install_signal_handlers
        self.safety_gate = safety_gate
        self.stderr = stderr if stderr is not None else sys.stderr
        self._wake = Event()
        self._shutdown_at: float | None = None
        self._shutdown_text = "requested"
        self._drain_finished_at: float | None = None
        self._previous_handlers: dict[int, object] = {}
        self._lease: OwnershipLease | None = None
        self._heartbeat_due = float("inf")
        self._health_due = float("inf")
        self._infrastructure: list[str] = []
        self._cleanup_failures: list[str] = []
        self._failed_sinks: set[str] = set()
        self._terminal_attempts: set[str] = set()
        self._stderr_failed = False
        self._terminal = False
        self._safety: SafetyDecision | None = None
        self._safety_reason: str | None = None
        self._safety_context: SafetyContext | None = None
        self._fatal_count = 0
        self._cycles_completed = 0
        self._last_summary: dict[str, Any] | None = None
        self._has_run = False

    def request_shutdown(self, reason: str = "requested") -> None:
        if self._shutdown_at is None:
            self._shutdown_at = self.clock.monotonic()
            self._shutdown_text = reason
        self._wake.set()

    def _observe_shutdown(self) -> bool:
        if not self._wake.is_set():
            return False
        if self._drain_finished_at is None:
            self._drain_finished_at = self.clock.monotonic()
        return True

    def _grace_exceeded(self) -> bool:
        return (
            self._shutdown_at is not None
            and self._drain_finished_at is not None
            and (self._drain_finished_at - self._shutdown_at) * 1000 > self.config.shutdown_grace_ms
        )

    def _reason(self) -> str:
        if self._infrastructure:
            return self._infrastructure[0]
        if self._safety is not None and self._safety.action == SafetyAction.TERMINATE_NONZERO:
            return self._safety_reason or "safety_terminate_nonzero"
        if self._fatal_count >= self.config.max_consecutive_fatal_cycles:
            return "fatal_threshold_exceeded"
        if self._grace_exceeded():
            return "shutdown_grace_exceeded"
        if self._wake.is_set():
            return "requested"
        return "safety_suspend"

    def _fail(self, reason: str) -> None:
        self._infrastructure.append(reason)
        if self._terminal:
            self.kernel.mark_down(self.clock.now(), self._reason())

    def _emit_event(self, record: dict[str, Any]) -> None:
        try:
            self.event_sink.emit(record)
        except Exception as exc:
            self._failed_sinks.add("event")
            self._terminal_attempts.add("event")
            self._fail("event_sink_failed")
            raise InfrastructureFailure from exc

    def _publish_health(self) -> None:
        try:
            self.health_sink.write(self.kernel.health_snapshot(self.clock.now()))
        except Exception as exc:
            self._failed_sinks.add("health")
            self._terminal_attempts.add("health")
            self._fail("health_sink_failed")
            raise InfrastructureFailure from exc
        self._health_due = self.clock.monotonic() + self.config.health_emit_interval_ms / 1000

    def _maintenance(self, *, include_health: bool = True) -> None:
        if self._lease is not None and self.clock.monotonic() >= self._heartbeat_due:
            try:
                self._lease.refresh(self.clock.now())
            except Exception as exc:
                self._fail("ownership_renewal_failed")
                raise InfrastructureFailure from exc
            self._heartbeat_due = self.clock.monotonic() + self.config.owner_heartbeat_interval_ms / 1000
        if include_health and not self._terminal and self.clock.monotonic() >= self._health_due:
            self._publish_health()

    def _before_call(self, *, include_health: bool = True) -> None:
        if self._observe_shutdown():
            raise CycleInterrupted
        self._maintenance(include_health=include_health)
        if self._observe_shutdown():
            raise CycleInterrupted
        # A slow health write may have made the ownership heartbeat due again.
        self._maintenance(include_health=False)
        if self._observe_shutdown():
            raise CycleInterrupted

    def _wait_for_tick(self, scheduled_ms: int) -> bool:
        while not self._observe_shutdown():
            self._maintenance()
            remaining = (scheduled_ms - datetime_to_ms(self.clock.now())) / 1000
            if remaining <= 0:
                return True
            now = self.clock.monotonic()
            self.clock.wait(max(0, min(remaining, self._heartbeat_due - now, self._health_due - now)), self._wake)
        return False

    def _evaluate_safety_gate(self, context: SafetyContext) -> SafetyDecision:
        if self.safety_gate is None:
            return SafetyDecision.allow()
        try:
            decision = self.safety_gate.evaluate(context)
        except Exception:
            self._safety_reason = "safety_gate_evaluation_failed"
            return SafetyDecision.terminate_nonzero(self._safety_reason)
        try:
            if not isinstance(decision, SafetyDecision):
                raise ValueError("invalid decision")
            action = SafetyAction(decision.action)
            result = SafetyDecision(action, decision.reason, decision.facts)
        except Exception:
            self._safety_reason = "safety_gate_invalid_decision"
            return SafetyDecision.terminate_nonzero(self._safety_reason)
        if action == SafetyAction.TERMINATE_NONZERO:
            self._safety_reason = "safety_terminate_nonzero"
        return result

    def _run_cycles(self, max_cycles: int | None) -> None:
        self.kernel.startup(self.clock.now())
        self._publish_health()
        scheduled_ms = next_tick_boundary_ms(datetime_to_ms(self.clock.now()), self.config.tick_interval_ms)
        while not self._observe_shutdown():
            if max_cycles is not None and self._cycles_completed >= max_cycles:
                self.request_shutdown("max_cycles_reached")
                break
            if not self._wait_for_tick(scheduled_ms):
                break
            self._before_call()
            context = SafetyContext(
                self.kernel.trace_id,
                f"{self.kernel.trace_id}:safety:{self.kernel.cycle_seq + 1}",
                ms_to_datetime(scheduled_ms),
                self.clock.now(),
            )
            decision = self._evaluate_safety_gate(context)
            self._observe_shutdown()
            if decision.action != SafetyAction.ALLOW:
                self._safety = decision
                self._safety_context = context
                # max_cycles is a bounded test/development run; it also ends a new suspension.
                if max_cycles is not None and decision.action == SafetyAction.SUSPEND:
                    self.request_shutdown("max_cycles_reached")
                return
            if self._observe_shutdown():
                return
            try:
                summary = self.kernel.run_cycle(
                    context.scheduled_tick_ts,
                    context.actual_start_ts,
                    before_call=self._before_call,
                    before_completion=lambda: self._before_call(include_health=False),
                    defer_completion=True,
                )
            except InfrastructureFailure:
                # Keep an already-observed adapter failure even if its event write failed.
                self._last_summary = self.kernel._cycle_summary
                if self._last_summary is not None and self._last_summary["cycle_failed"]:
                    self._fatal_count += 1
                raise
            self._last_summary = summary
            if summary["cycle_failed"]:
                self._fatal_count += 1
            self._observe_shutdown()
            if self._wake.is_set() or self._fatal_count >= self.config.max_consecutive_fatal_cycles:
                if self._wake.is_set():
                    summary["interrupted"] = True
                    summary["cycle_success"] = False
                return
            # Coalesce due periodic health with this immediate completion publication.
            try:
                self._maintenance(include_health=False)
                if self._observe_shutdown():
                    summary["interrupted"] = True
                    summary["cycle_success"] = False
                    return
                self.kernel.finish_cycle(summary, self._publish_health)
            except InfrastructureFailure:
                summary["cycle_success"] = False
                summary["terminal_failure"] = self._reason()
                raise
            self._cycles_completed += 1
            if summary["cycle_success"]:
                self._fatal_count = 0
            scheduled_ms = next_tick_boundary_ms(datetime_to_ms(self.clock.now()), self.config.tick_interval_ms)

    def _reporting_failures(self) -> list[str]:
        return [f"{sink}_sink_unavailable" for sink in ("health", "event") if sink in self._failed_sinks]

    def _terminal_record(self) -> dict[str, Any]:
        reason = self._reason()
        event = (
            "safety_stop"
            if self._safety is not None
            else ("fatal_threshold_exceeded" if reason == "fatal_threshold_exceeded" else "shutdown")
        )
        record: dict[str, Any] = {
            "event": event,
            "trace_id": self.kernel.trace_id,
            "causation_id": f"ROOT:SHUTDOWN:{self.kernel.trace_id}",
            "reason": reason,
            "terminal_reason": reason,
            "state": "DOWN",
            "readiness": False,
            "shutdown_requested": self._wake.is_set(),
            "grace_exceeded": self._grace_exceeded(),
            "fatal_count": self._fatal_count,
            "reporting_failures": self._reporting_failures(),
        }
        shutdown_text, truncated = bounded_value(self._shutdown_text, self.config.safety_reason_max_bytes)
        record["shutdown_request"] = shutdown_text
        record["truncated"] = truncated
        if self._last_summary is not None:
            record["completed_cycle"] = self._last_summary
        if self._safety is not None:
            text, text_omitted = bounded_value(self._safety.reason, self.config.safety_reason_max_bytes)
            facts, facts_omitted = bounded_value(self._safety.facts, self.config.safety_reason_max_bytes, facts=True)
            record.update(
                reason=text,
                reason_facts=facts,
                safety_outcome=self._safety.action.value,
                truncated=truncated or text_omitted or facts_omitted,
            )
            if self._safety_context is not None:
                record["safety_check_id"] = self._safety_context.safety_check_id
        return record

    def _write_stderr(self, record: dict[str, Any]) -> None:
        if self._stderr_failed:
            return
        try:
            line = json_line(record)
            if len(line.encode("utf-8")) > self.config.terminal_stderr_max_bytes:
                raise ValueError("stderr record exceeds budget")
            self.stderr.write(line)
            self.stderr.flush()
        except Exception:
            self._stderr_failed = True

    def _terminal_reporting(self) -> None:
        self._observe_shutdown()
        self._terminal = True
        self._health_due = float("inf")
        self.kernel.mark_down(self.clock.now(), self._reason())
        safety_reporting = self._safety is not None
        if self._lease is not None and "health" not in self._terminal_attempts:
            self._terminal_attempts.add("health")
            try:
                self.health_sink.write(self.kernel.health_snapshot(self.clock.now()))
            except Exception:
                self._failed_sinks.add("health")
                if not safety_reporting:
                    self._fail("health_sink_failed")
        self._observe_shutdown()
        self.kernel.mark_down(self.clock.now(), self._reason())
        if "event" not in self._terminal_attempts:
            self._terminal_attempts.add("event")
            try:
                self.event_sink.emit(self._terminal_record())
            except Exception:
                self._failed_sinks.add("event")
                if not safety_reporting:
                    self._fail("event_sink_failed")
        self._observe_shutdown()
        self.kernel.mark_down(self.clock.now(), self._reason())
        if "event" in self._failed_sinks and "stderr" not in self._terminal_attempts:
            self._terminal_attempts.add("stderr")
            record = self._terminal_record()
            record["event"] = "safety_stop" if safety_reporting else "runtime_stop"
            record["outcome"] = self._safety.action.value if self._safety is not None else "terminate_nonzero"
            try:
                fits = len(json_line(record).encode("utf-8")) <= self.config.terminal_stderr_max_bytes
            except Exception:
                fits = False
            if not fits:
                record = {
                    "event": "safety_stop" if safety_reporting else "runtime_stop",
                    "outcome": self._safety.action.value if self._safety is not None else "terminate_nonzero",
                    "state": "DOWN",
                    "readiness": False,
                    "reporting_failures": self._reporting_failures(),
                    "truncated": True,
                }
            self._write_stderr(record)

    def _suspend(self) -> None:
        while not self._observe_shutdown():
            self._maintenance(include_health=False)
            self.clock.wait(max(0, self._heartbeat_due - self.clock.monotonic()), self._wake)
        self.kernel.mark_down(self.clock.now(), self._reason())

    def _cleanup(self) -> None:
        if self._lease is not None:
            try:
                self._lease.release()
            except Exception:
                self._cleanup_failures.append("ownership_release_failed")
                self._fail("ownership_release_failed")
        # Restore handlers independently, including if acquisition or release failed.
        for signum, handler in self._previous_handlers.items():
            try:
                signal.signal(signum, handler)
            except Exception:
                self._cleanup_failures.append("cleanup_failed")
                self._fail("cleanup_failed")
        self._previous_handlers.clear()
        if self._cleanup_failures:
            self._write_stderr(
                {
                    "event": "cleanup_failure",
                    "reason": self._cleanup_failures[0],
                    "state": "DOWN",
                    "readiness": False,
                    "exit_status": "nonzero",
                }
            )

    def run(self, *, max_cycles: int | None = None) -> RunnerResult:
        if self._has_run:
            raise RuntimeError("create a new runner and kernel for each daemon run")
        if self.kernel.event_sink is not self.event_sink:
            raise ValueError("runner and kernel must share the same event sink instance")
        self._has_run = True
        original_events = self.kernel.event_sink
        self.kernel.event_sink = _GuardedEvents(self)
        try:
            self._install_handlers()
            owner = OwnerInfo(self.owner_id, os.getpid(), socket.gethostname(), self.clock.now())
            try:
                self._lease = self.lock_backend.acquire(
                    owner, timeout_ms=self.config.lock_timeout_ms, stale_after_ms=self.config.owner_stale_after_ms
                )
            except Exception as exc:
                self._fail("ownership_acquisition_failed")
                if isinstance(exc, AcquisitionCleanupError):
                    self._cleanup_failures.append(exc.cleanup_reason)
                    self._fail(exc.cleanup_reason)
            else:
                self._heartbeat_due = self.clock.monotonic() + self.config.owner_heartbeat_interval_ms / 1000
                try:
                    self._run_cycles(max_cycles)
                except (InfrastructureFailure, CycleInterrupted):
                    pass
            self._terminal_reporting()
            if self._safety is not None and self._safety.action == SafetyAction.SUSPEND and not self._infrastructure:
                try:
                    self._suspend()
                except InfrastructureFailure:
                    self.kernel.mark_down(self.clock.now(), self._reason())
        finally:
            try:
                self._cleanup()
            finally:
                self.kernel.event_sink = original_events
        reason = self._reason()
        code = (
            0
            if reason == "requested"
            else (2 if reason == "fatal_threshold_exceeded" else (3 if reason.startswith("safety_") else 1))
        )
        return RunnerResult(code, reason, self._cycles_completed)

    def _install_handlers(self) -> None:
        if not self.install_signal_handlers:
            return

        def handler(signum: int, _frame: object) -> None:
            self.request_shutdown(f"signal:{signum}")

        for signum in (signal.SIGINT, signal.SIGTERM):
            self._previous_handlers[signum] = signal.getsignal(signum)
            signal.signal(signum, handler)
