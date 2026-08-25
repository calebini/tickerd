from __future__ import annotations

import json
import os
import signal
import socket
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, TextIO

from .config import TickerdConfig
from .kernel import RuntimeKernel
from .protocols import EventSink, HealthSink, LockBackend, OwnershipLease, SafetyGate
from .time import Clock, SystemClock, datetime_to_ms, ms_to_datetime, next_tick_boundary_ms
from .types import HealthState, OwnerInfo, SafetyAction, SafetyContext, SafetyDecision


@dataclass(frozen=True)
class RunnerResult:
    exit_code: int
    reason: str
    cycles_completed: int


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
        self.config = config
        self.kernel = kernel
        self.lock_backend = lock_backend
        self.health_sink = health_sink
        self.event_sink = event_sink
        self.clock = clock or SystemClock()
        self.owner_id = owner_id or f"{socket.gethostname()}:{os.getpid()}:{kernel.trace_id}"
        self.install_signal_handlers = install_signal_handlers
        self.safety_gate = safety_gate
        self.stderr = stderr or sys.stderr
        self._shutdown_requested = False
        self._shutdown_reason = "requested"
        self._previous_handlers: dict[int, object] = {}

    def request_shutdown(self, reason: str = "requested") -> None:
        self._shutdown_requested = True
        self._shutdown_reason = reason

    def run(self, *, max_cycles: int | None = None) -> RunnerResult:
        owner = OwnerInfo(
            owner_id=self.owner_id,
            pid=os.getpid(),
            hostname=socket.gethostname(),
            started_at_utc=datetime.now(UTC),
        )
        lease: OwnershipLease | None = None
        fatal_count = 0
        cycles_completed = 0
        self._install_handlers()
        try:
            lease = self.lock_backend.acquire(
                owner,
                timeout_ms=self.config.lock_timeout_ms,
                stale_after_ms=self.config.owner_stale_after_ms,
            )
            started = self.clock.now()
            self.health_sink.write(self.kernel.startup(started))
            scheduled_ms = next_tick_boundary_ms(datetime_to_ms(started), self.config.tick_interval_ms)

            while not self._shutdown_requested:
                if max_cycles is not None and cycles_completed >= max_cycles:
                    self.request_shutdown("max_cycles_reached")
                    break

                scheduled = ms_to_datetime(scheduled_ms)
                now = self.clock.now()
                sleep_seconds = (scheduled - now).total_seconds()
                if sleep_seconds > 0:
                    self.clock.sleep(sleep_seconds)
                actual_start = self.clock.now()
                safety_context = SafetyContext(
                    trace_id=self.kernel.trace_id,
                    safety_check_id=f"{self.kernel.trace_id}:safety:{self.kernel.cycle_seq + 1}",
                    scheduled_tick_ts=scheduled,
                    actual_start_ts=actual_start,
                )
                safety_decision = self._evaluate_safety_gate(safety_context)
                if safety_decision.action != SafetyAction.ALLOW:
                    return self._handle_safety_stop(
                        safety_decision,
                        safety_context,
                        lease,
                        cycles_completed,
                        hold_suspend=max_cycles is None,
                    )

                try:
                    lease.refresh(actual_start)
                    summary = self.kernel.run_cycle(scheduled, actual_start)
                    cycles_completed += 1
                    self.health_sink.write(self.kernel.health_snapshot(actual_start))
                    if summary.get("cycle_success", False):
                        fatal_count = 0
                    else:
                        fatal_count += 1
                except Exception as exc:
                    fatal_count += 1
                    self.event_sink.emit(
                        {
                            "event": "fatal_cycle",
                            "trace_id": self.kernel.trace_id,
                            "fatal_count": fatal_count,
                            "max_consecutive_fatal_cycles": self.config.max_consecutive_fatal_cycles,
                            "error_type": exc.__class__.__name__,
                            "error": str(exc),
                        }
                    )
                    self.kernel.last_failure_reason = exc.__class__.__name__
                    self.health_sink.write(self.kernel.health_snapshot(self.clock.now()))

                if fatal_count >= self.config.max_consecutive_fatal_cycles:
                    self.event_sink.emit(
                        {
                            "event": "fatal_threshold_exceeded",
                            "trace_id": self.kernel.trace_id,
                            "fatal_count": fatal_count,
                        }
                    )
                    self.health_sink.write(self.kernel.shutdown(self.clock.now(), "fatal_threshold_exceeded"))
                    return RunnerResult(2, "fatal_threshold_exceeded", cycles_completed)

                scheduled_ms = next_tick_boundary_ms(datetime_to_ms(self.clock.now()), self.config.tick_interval_ms)

            self.health_sink.write(self.kernel.shutdown(self.clock.now(), self._shutdown_reason))
            return RunnerResult(0, self._shutdown_reason, cycles_completed)
        finally:
            if lease is not None:
                lease.release()
            self._restore_handlers()

    def _evaluate_safety_gate(self, context: SafetyContext) -> SafetyDecision:
        if self.safety_gate is None:
            return SafetyDecision.allow()
        try:
            decision = self.safety_gate.evaluate(context)
        except Exception as exc:
            return SafetyDecision.terminate_nonzero(
                "safety_gate_exception",
                {"error_type": exc.__class__.__name__, "error": str(exc)},
            )
        return SafetyDecision(SafetyAction(decision.action), decision.reason, decision.facts)

    def _handle_safety_stop(
        self,
        decision: SafetyDecision,
        context: SafetyContext,
        lease: OwnershipLease,
        cycles_completed: int,
        *,
        hold_suspend: bool,
    ) -> RunnerResult:
        reason = f"safety_{decision.action.value}:{decision.reason}"
        health_snapshot = self.kernel.mark_down(context.actual_start_ts, reason)
        reporting_failures: list[str] = []
        try:
            self.health_sink.write(health_snapshot)
        except Exception:
            reporting_failures.append("health_sink_unavailable")

        terminal_event = {
            "event": "safety_stop",
            "trace_id": context.trace_id,
            "safety_check_id": context.safety_check_id,
            "scheduled_tick_ts": context.scheduled_tick_ts.isoformat(),
            "actual_start_ts": context.actual_start_ts.isoformat(),
            "safety_outcome": decision.action.value,
            "reason": decision.reason,
            "reason_facts": self._bounded_reason_facts(decision.facts),
            "state": HealthState.DOWN.value,
            "readiness": False,
            "reporting_failures": reporting_failures,
        }
        try:
            self.event_sink.emit(terminal_event)
        except Exception:
            reporting_failures.append("event_sink_unavailable")
            terminal_event = {**terminal_event, "reporting_failures": reporting_failures}
            self._write_stderr_fallback(terminal_event)

        if decision.action == SafetyAction.TERMINATE_NONZERO:
            return RunnerResult(3, reason, cycles_completed)

        if hold_suspend:
            sleep_seconds = max(1.0, min(60.0, self.config.shutdown_grace_ms / 1000))
            while not self._shutdown_requested:
                lease.refresh(self.clock.now())
                self.clock.sleep(sleep_seconds)
        return RunnerResult(0, reason, cycles_completed)

    def _bounded_reason_facts(self, facts: Any) -> Any:
        encoded = json.dumps(facts, sort_keys=True, default=str)
        encoded_bytes = encoded.encode("utf-8")
        if len(encoded_bytes) <= self.config.safety_reason_max_bytes:
            return facts
        return {
            "truncated": True,
            "encoded_size_bytes": len(encoded_bytes),
            "max_bytes": self.config.safety_reason_max_bytes,
        }

    def _write_stderr_fallback(self, record: dict[str, Any]) -> None:
        try:
            line = json.dumps(record, sort_keys=True, default=str)
            encoded = line.encode("utf-8")
            if len(encoded) > self.config.terminal_stderr_max_bytes:
                fallback = {
                    "event": record.get("event"),
                    "trace_id": record.get("trace_id"),
                    "safety_check_id": record.get("safety_check_id"),
                    "safety_outcome": record.get("safety_outcome"),
                    "reason": record.get("reason"),
                    "state": record.get("state"),
                    "readiness": record.get("readiness"),
                    "reporting_failures": record.get("reporting_failures", []),
                    "truncated": True,
                }
                line = json.dumps(fallback, sort_keys=True, default=str)
            self.stderr.write(line + "\n")
            self.stderr.flush()
        except Exception:
            return

    def _install_handlers(self) -> None:
        if not self.install_signal_handlers:
            return

        def handler(signum: int, _frame: object) -> None:
            self.request_shutdown(f"signal:{signum}")

        for signum in (signal.SIGINT, signal.SIGTERM):
            self._previous_handlers[signum] = signal.getsignal(signum)
            signal.signal(signum, handler)

    def _restore_handlers(self) -> None:
        for signum, handler in self._previous_handlers.items():
            signal.signal(signum, handler)
        self._previous_handlers.clear()
