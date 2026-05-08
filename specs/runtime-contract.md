# Runtime Contract

This file is normative for `tickerd` runtime behavior.

## Clock

Runtime scheduling uses UTC wall-clock timestamps.

Each cycle records:

- `scheduled_tick_ts`
- `actual_start_ts`
- `tick_drift_ms`

## Tick Cadence

The next scheduled cycle is computed from the cycle end time:

```text
next_tick = floor(now_ms / tick_interval_ms) * tick_interval_ms + tick_interval_ms
```

If a cycle overruns its interval, the daemon skips sleep and schedules the next future boundary. It must not run burst catch-up cycles for missed boundaries.

## Reconcile Cadence

Reconciliation uses collapsed boundary semantics:

```text
reconcile_boundary_ms = floor(now_ms / reconcile_interval_ms) * reconcile_interval_ms
reconcile_due = reconcile_boundary_ms > last_reconcile_boundary_ms
```

At most one due reconcile cadence is represented per main loop iteration. Missed reconcile intervals collapse into the latest due boundary and must not be replayed as a burst.

## Cycle Identity

Each daemon run has one stable `trace_id`.

Each cycle has:

- `cycle_id = <trace_id>:<monotonic_sequence>`
- `causation_id = ROOT:<cycle_id>`

Startup events use:

```text
ROOT:STARTUP:<trace_id>
```

Shutdown events use:

```text
ROOT:SHUTDOWN:<trace_id>
```

## Runtime Modes

`active` permits normal processing. The kernel calls the processor with `side_effects_allowed=True`.

`observe_only` lets adapters inspect work without side effects. The kernel calls the processor with `side_effects_allowed=False`; adapters must honor that flag.

`suspended` blocks work in the kernel before invoking the processor.

## Health and Readiness

Startup begins as `DOWN` and not ready. After startup validation, the kernel is ready and `DEGRADED`. The first successful full cycle transitions health to `UP`.

A health snapshot contains:

- state
- readiness
- snapshot timestamp
- max health age
- health fail mode
- last successful cycle
- last failure reason

Freshness evaluation is strict or non-strict:

- strict stale snapshots become `DOWN`
- non-strict stale snapshots become `DEGRADED`

## Fatal Threshold

The foreground runner counts consecutive fatal cycles. When the count reaches `max_consecutive_fatal_cycles`, it emits `fatal_threshold_exceeded`, shuts the kernel down, releases ownership, and exits non-zero.

## Singleton Ownership

A runner must acquire ownership before entering the loop. Ownership must include a heartbeat refreshed during operation. Lock backends define the storage mechanism; the core contract requires only singleton semantics and auditable owner metadata.
