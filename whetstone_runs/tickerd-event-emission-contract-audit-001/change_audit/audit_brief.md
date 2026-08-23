# Whetstone Change Audit Brief

Workflow: audit_change
Profile: consistency

Reviewer instructions:
- Evaluate only the stated change intent and expected boundary.
- Do not perform a full convergence review.
- Treat unrelated polish, completeness, or future hardening concerns as out of scope.
- Report an issue only when it directly affects the change intent, expected boundary, or listed source specs.
- If a concern is outside the stated audit boundary, set in_scope=false.

## Audit Notes

Path: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/tickerd-event-emission-contract-audit-001/audit-notes.md
Hash: 96b4610dd8c132015237b600b230d12a0eecbd8118b5673e1af19f3740c7023d

# Tickerd Event Emission Contract Audit Notes

## Change Intent

Tickerd currently emits a durable `cycle_summary` event for every daemon cycle. A one-second idle worker can therefore grow JSONL event storage even when no work, reconciliation, health transition, failure, or other operator-significant activity occurred.

The proposed sustaining fix adds a semantic event-summary policy:

- production default: `event_summary_mode=meaningful`
- debug/test opt-in: `event_summary_mode=verbose`

In `meaningful` mode, Tickerd suppresses only successful, idle, non-reconcile `cycle_summary` records where no items were scanned, processed, blocked, or failed.

## Boundary

This is a Tickerd-owned observability and storage concern. Service adapters, including Spine, should not own idle cycle filtering.

The change must not alter:

- cycle execution
- scheduling cadence
- reconciliation decisions
- work processing
- retry behavior
- health/readiness calculations
- failure propagation

## Evidence That Must Remain Durable

The contract must retain:

- startup events
- shutdown events
- health/readiness transitions
- reconciliation evidence, even with no work items
- scanned, processed, blocked, or failed work summaries
- worker or adapter failure events
- fatal runner events
- configuration, preflight, ownership, and event-write failures

## Retention Control

Semantic filtering is not the only control. Durable file event sinks also need a bounded retention policy, with deployment examples such as logrotate.

## Audit Question

Is the updated `specs/runtime-contract.md` precise enough to govern the implementation and downstream service adoption without hiding meaningful operator evidence or changing daemon behavior?

## Specs To Check

### Spec 1: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/specs/runtime-contract.md

Hash: 3e7de8b1e557c12500b2822fda35325fafe0e29200763953ef6eea26980d4356

```markdown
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

## Event Emission

The durable event stream is for operator evidence, not a heartbeat counter.

The default `event_summary_mode` is `meaningful`. In this mode, the kernel suppresses only `cycle_summary` records for successful, non-reconcile cycles that scan no work and produce no processed, blocked, or failed item counts.

`event_summary_mode=verbose` preserves per-cycle `cycle_summary` emission for tests, debugging, and short-lived diagnostics.

The kernel must never suppress:

- startup events
- shutdown events
- health/readiness transitions
- reconcile cycle summaries
- summaries with scanned, processed, blocked, or failed work
- worker or adapter failure events
- fatal runner events
- configuration, preflight, or ownership failures surfaced through event sinks

Event filtering must not change cycle execution, scheduling cadence, reconciliation decisions, work processing, retry behavior, health/readiness calculations, or failure propagation.

Durable file event sinks must be configured with a bounded retention policy. Semantic filtering and operational rotation are complementary controls.

## Fatal Threshold

The foreground runner counts consecutive fatal cycles. When the count reaches `max_consecutive_fatal_cycles`, it emits `fatal_threshold_exceeded`, shuts the kernel down, releases ownership, and exits non-zero.

## Singleton Ownership

A runner must acquire ownership before entering the loop. Ownership must include a heartbeat refreshed during operation. Lock backends define the storage mechanism; the core contract requires only singleton semantics and auditable owner metadata.
```
