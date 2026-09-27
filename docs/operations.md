# Operations

## Foreground Runner

Use `ForegroundRunner` for a foreground daemon process supervised by systemd, launchd, Docker, or a local terminal.

The runner wires:

- singleton ownership
- startup health
- tick loop
- owner heartbeat
- per-cycle health updates
- signal handling
- graceful shutdown
- fatal threshold exit

## Planned Robustness Revision

The accepted runtime changes in [the runtime contract](../specs/runtime-contract.md)
are pending implementation. Version 0.2.0 still has the reviewed shutdown, health,
sink-failure, and maintenance gaps; the installed v1 capability does not certify
the new behavior. The combined revision will use a new v2 capability as described
in [the compatibility contract](../specs/compatibility.md).

Plan adoption around these decisions:

- Successful recovery restores `UP`; recoverable adapter failures yield
  `DEGRADED` with readiness retained until terminal shutdown.
- Clean active, observe-only, and runtime-mode suspended cycles all count as
  successful, including no-work cycles. Suspended mode still discovers work and
  reconciles when due; it blocks processor calls. `UP` certifies completion of the
  allowed cycle, not completed side effects or an empty work backlog.
- Reconciliation checkpoints advance only after every required batch succeeds.
  Failed/partial reconciliation is eligible again at the next cycle's latest
  boundary. Checkpoints are run-local; restart may repeat a boundary. Adapters
  must tolerate repeated and partially completed reconciliation.
- Ordinary event or health sink failures terminate immediately with a nonzero
  result. The adapter fatal threshold does not provide sink retries.
- Shutdown wakes idle waiting and stops further adapter calls. The current
  synchronous call may finish; adapters must tolerate a partially completed cycle.
  `shutdown_grace_ms` is a cooperative budget, and the process supervisor supplies
  any hard stop. Give the supervisor sufficient time for bounded call completion
  and cleanup, and configure adapter I/O timeouts accordingly.
- A gate decision returned with shutdown pending is recorded before cleanup;
  a new suspension does not delay that shutdown. Safety termination, fatal
  threshold, grace expiry, and infrastructure failure cause nonzero exit under
  the runtime precedence table. A recoverable adapter failure below threshold
  is still recorded but permits timely requested shutdown to exit zero.
- Heartbeat and health intervals will be serviced independently of tick waiting,
  with no new concurrent callback requirement. Long synchronous calls can still
  delay maintenance. Choose callback timeouts and expiry margins together; a
  stalled call cannot be made safe for an expiring lease by a short heartbeat
  setting alone. In 0.2.0 these two interval settings are not honored.
- Maintenance deadlines start from successful initial publication and reset from
  successful write completion. Immediate health writes postpone the next periodic
  health write. Delays collapse to one current update; simultaneous deadlines
  service ownership before health, with shutdown taking priority.
- Completed-cycle health uses publication time. Snapshot freshness indicates
  recent reporting, not recent successful work; inspect the last successful cycle
  and failure state for work health.
- Terminal reporting attempts health first, then constructs the event with any
  health-write failure, and falls back to stderr only when event evidence cannot
  be written. Failed sinks are not retried. Stderr failure ends reporting only;
  safety suspension retains ownership and maintains its heartbeat until shutdown
  or ownership failure.
- Cleanup failures cause nonzero exit and one additional process-local stderr
  diagnostic after cleanup, unless stderr already failed. It names the first
  cleanup failure and never writes health/events after ownership release. Collect
  process stderr in the supervisor: earlier terminal evidence may precede this
  final failure. Including the terminal fallback, at most two stderr records are
  attempted, each within `terminal_stderr_max_bytes`; no failed stderr is retried.
- The mandatory compact stderr record requires at most 179 bytes including its
  newline, so the revision accepts budgets of 179 bytes or more, including 300.
  The earlier proposed 512-byte floor is removed. Oversized consumer details are
  omitted with a truncation indicator; the compact record identifies the safety
  action but may omit the final shutdown reason. See the runtime contract for the
  exact encoding and full evidence rules.

Do not enable dependencies on these guarantees until implementation, regression
checks, and the v2 capability descriptor are released together.

## Events

Use `JsonLineEventSink` for stdout JSONL or `JsonlFileEventSink` for a file. Event records include stable cycle identity where applicable.

`TickerdConfig.event_summary_mode` controls `cycle_summary` volume:

- `meaningful` is the production default and suppresses only successful, idle, non-reconcile summaries.
- `verbose` emits every cycle summary for test/debug runs.

For file-backed events, configure an upper bound:

```python
from tickerd.events import JsonlFileEventSink

events = JsonlFileEventSink(
    "/var/lib/example/worker/events.jsonl",
    max_bytes=config.event_log_max_bytes,
    backup_count=config.event_log_backup_count,
)
```

For capability-conforming durable file storage, prefer:

```python
events = JsonlFileEventSink.bounded(
    "/var/lib/example/worker/events.jsonl",
    max_bytes=config.event_log_max_bytes,
    backup_count=config.event_log_backup_count,
)
```

The default config values retain the active file plus five backups of 10 MiB each. Services may choose stricter limits, but production must not leave durable JSONL unbounded.

Oversized individual records fail closed before a partial or unbounded record is written.

## Safety Stops

Use a safety gate when a service needs to stop before discovery, reconciliation, processing, or side effects. Tickerd supports `allow`, `suspend`, and `terminate_nonzero`.

Safety-stop reporting is bounded: one health write, one event write, and at most one stderr fallback when the event sink is unavailable.

The planned v2 revision additionally permits the separate cleanup-failure stderr
record described above when termination cleanup fails; it adds no safety-stop
health or event attempt.

## Health

Use `JsonFileHealthSink` when operations need a simple file health surface.

Health readiness means the daemon passed startup validation and can run. It does not mean the service is fully healthy; the first successful full cycle moves health to `UP`.

## Singleton Lock

`FileLockBackend` is a local Unix file lock with owner metadata. Services with stronger persistence requirements can implement `LockBackend` using their own database or lease service.

## Systemd

See `examples/systemd/tickerd-minimal-worker.service`.

See `examples/systemd/tickerd-events.logrotate` for a deployable rotation template when a service keeps JSONL event files under `/var/lib`.

Each Cortext service should install its own service unit and environment file. Do not run multiple service adapters inside one shared `tickerd` process.

## Foreman

Foreman should consume `tickerd` as a separate Foreman-specific daemon process with Foreman-owned config, health, events, and singleton ownership. Use a service prefix such as `FOREMAN_` when loading environment-backed config.
