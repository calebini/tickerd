# tickerd

<p align="center">
  <img src="docs/assets/tickerd-banner.png" alt="Tickerd: small tasks, big progress" width="720">
</p>

`tickerd` is a small daemon kernel for Cortext services.

Bring a small adapter and config; get a deterministic, durable ticker daemon.

The package owns the boring runtime parts that should be shared by Kinflow, Foreman, and future services:

- deterministic tick loop
- no burst catch-up after overrun
- collapsed reconcile cadence
- cycle identity with `trace_id`, `cycle_id`, and `causation_id`
- health/readiness snapshots
- structured JSONL events
- graceful shutdown
- fatal threshold handling
- singleton lock and owner heartbeat
- retry/backoff helpers
- `active`, `suspended`, and `observe_only` modes
- adapter-controlled side-effect blocking
- conformance helpers for adapters
- meaningful event emission that suppresses idle no-op summaries by default
- versioned runtime capability disclosure
- generic pre-cycle safety stops

The core intentionally does not contain Kinflow concepts, names, environment variables, dispatch behavior, persistence details, or provider bindings. Kinflow is expected to consume `tickerd` as an adapter.

## Project Guide

- [High-level design](specs/HLD.md) links the runtime and compatibility specs and explains how the pieces fit together.
- [Repository guidance](AGENTS.md) covers contribution boundaries and checks.
- [Implementation plan](docs/implementation-plan.md) records delivery status and validation evidence.
- [Roadmap](docs/roadmap.md) tracks possible future work.
- [Adapter guide](docs/adapters.md), [operations](docs/operations.md), and [conformance](docs/conformance.md) support adoption and testing.

## Smallest Adoption Shape

Implement these protocols from `tickerd.protocols`:

- `ModeReader`
- `WorkItemSource`
- `WorkItemProcessor`
- `Reconciler`
- `EventSink`
- `HealthSink`
- `LockBackend`

Then wire them into `RuntimeKernel` and `ForegroundRunner`.

```python
from pathlib import Path

from tickerd import TickerdConfig, RuntimeKernel, ForegroundRunner
from tickerd.events import JsonLineEventSink
from tickerd.locks import FileLockBackend
from tickerd.sinks import JsonFileHealthSink

config = TickerdConfig()
events = JsonLineEventSink()

kernel = RuntimeKernel(
    config,
    mode_reader=adapter,
    work_source=adapter,
    processor=adapter,
    reconciler=adapter,
    event_sink=events,
)

runner = ForegroundRunner(
    config,
    kernel=kernel,
    lock_backend=FileLockBackend(Path(".tickerd/daemon.lock"), Path(".tickerd/owner.json")),
    health_sink=JsonFileHealthSink(Path(".tickerd/health.json")),
    event_sink=events,
)

raise SystemExit(runner.run().exit_code)
```

See `examples/minimal_worker/` for a complete tiny adapter.

## Service Model

Each service runs its own process:

- Kinflow runs one Kinflow-specific `tickerd` process.
- Foreman runs one Foreman-specific `tickerd` process.
- Future services do the same.

`tickerd` is not a global multi-lane scheduler.

## Tests

```bash
python -m pytest
# Or, without optional dependencies:
PYTHONPATH=src python -m unittest discover -s tests -q
```

The reusable adapter smoke entry point is `tickerd.conformance.assert_basic_adapter_conformance`.

## Runtime Capability

Consumers can exact-match the installed runtime capability:

```python
from tickerd import RUNTIME_CAPABILITY_ID, require_runtime_capability

descriptor = require_runtime_capability("tickerd.runtime-capabilities.v2")
assert descriptor["capability_id"] == RUNTIME_CAPABILITY_ID
```

Version 0.3.0 advertises v2 only; a v1 exact-match request is rejected.
See [v2 migration](docs/migration-v2.md) before upgrading a consumer.

The machine-readable descriptor is `contracts/tickerd.runtime-capabilities.v2.json`.

## Safety Gate

`ForegroundRunner` accepts an optional safety gate. It is evaluated before work discovery, reconciliation, processing, processor invocation, or side-effect permission. If omitted, Tickerd uses the explicit safe default: `allow`.

```python
from tickerd import SafetyDecision

class StoragePressureGate:
    def evaluate(self, context):
        if critical_pressure():
            return SafetyDecision.terminate_nonzero("critical_pressure", {"source": "storage"})
        return SafetyDecision.allow()
```

## Event Volume

`event_summary_mode="meaningful"` is the default. It suppresses successful idle non-reconcile `cycle_summary` records while retaining startup, shutdown, reconciliation, work, failure, and health-transition evidence.

Use `event_summary_mode="verbose"` for short-lived test/debug runs that need every tick summary.
