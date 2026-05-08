from __future__ import annotations

from pathlib import Path

from tickerd.config import TickerdConfig, load_config_from_env
from tickerd.events import JsonLineEventSink
from tickerd.kernel import RuntimeKernel
from tickerd.locks import FileLockBackend
from tickerd.runner import ForegroundRunner
from tickerd.sinks import JsonFileHealthSink
from tickerd.types import WorkItem

from .adapter import MinimalWorkerAdapter


def main() -> int:
    config = load_config_from_env(prefix="TICKERD_", defaults=TickerdConfig())
    adapter = MinimalWorkerAdapter(
        items=[
            WorkItem("example-1", {"message": "hello"}),
            WorkItem("example-2", {"message": "tick"}),
        ]
    )
    events = JsonLineEventSink()
    kernel = RuntimeKernel(
        config,
        mode_reader=adapter,
        work_source=adapter,
        processor=adapter,
        reconciler=adapter,
        event_sink=events,
    )
    state_root = Path(".tickerd")
    runner = ForegroundRunner(
        config,
        kernel=kernel,
        lock_backend=FileLockBackend(state_root / "daemon.lock", state_root / "owner.json"),
        health_sink=JsonFileHealthSink(state_root / "health.json"),
        event_sink=events,
    )
    return runner.run().exit_code


if __name__ == "__main__":
    raise SystemExit(main())
