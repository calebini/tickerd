from __future__ import annotations

import os
import signal
import socket
from dataclasses import dataclass
from datetime import UTC, datetime

from .config import TickerdConfig
from .kernel import RuntimeKernel
from .protocols import EventSink, HealthSink, LockBackend, OwnershipLease
from .time import Clock, SystemClock, datetime_to_ms, ms_to_datetime, next_tick_boundary_ms
from .types import OwnerInfo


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
    ) -> None:
        self.config = config
        self.kernel = kernel
        self.lock_backend = lock_backend
        self.health_sink = health_sink
        self.event_sink = event_sink
        self.clock = clock or SystemClock()
        self.owner_id = owner_id or f"{socket.gethostname()}:{os.getpid()}:{kernel.trace_id}"
        self.install_signal_handlers = install_signal_handlers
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
