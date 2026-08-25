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
