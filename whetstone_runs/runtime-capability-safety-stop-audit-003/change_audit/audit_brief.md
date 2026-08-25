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

Path: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/runtime-capability-safety-stop-audit-003/audit-notes.md
Hash: 904ec8557902b567741104bdd9a807d0bf958b124b6e626b77ac6a0856cd3ce5

# Tickerd Runtime Capability and Safety Stop Audit Recheck 003 Notes

## Change Intent

Tickerd is adding `tickerd.runtime-capabilities.v1`, a service-agnostic compatibility contract and generic pre-cycle safety-stop substrate.

## Recheck Context

Audit 002 preserved the boundary but found one remaining minor terminology issue: the governed adapter operation vocabulary used human prose labels in the specs while the machine-readable descriptor used exact tokens.

The specs now define the descriptor token vocabulary as the source of truth:

- `list_work_items`
- `reconcile`
- `process_work_item`
- `processor_invocation`
- `external_side_effect_permission`

Runtime prose labels are explicitly aliases for those exact tokens.

## Audit Question

Do the updated specs and machine-readable capability artifact now consistently define the exact governed adapter operation vocabulary and the `tickerd.runtime-capabilities.v1` boundary?

## Specs To Check

### Spec 1: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/specs/overview.md

Hash: 0e71683d80b1aa040405061275ebb084bc1b312b8417953322ed1b878618001e

```markdown
# tickerd Overview

## Purpose

`tickerd` provides a reusable daemon kernel for Cortext services that need deterministic ticking, bounded work execution, health/readiness reporting, singleton ownership, and structured event emission.

## Product Promise

Bring a small adapter and config; get a deterministic, durable ticker daemon.

## Scope

The package owns service-agnostic runtime behavior:

- tick cadence and overrun behavior
- reconcile cadence
- cycle identity
- runtime mode semantics
- side-effect permission handoff
- readiness and health snapshot model
- event shape
- graceful shutdown
- fatal threshold behavior
- generic retry/backoff helper utilities; consumers own service retry semantics
- singleton ownership interfaces and local implementations
- generic pre-cycle safety-stop mechanics
- versioned runtime capability disclosure

## Non-Goals

`tickerd` does not own:

- service domain models
- service persistence schemas
- provider integrations
- dispatch semantics
- service-specific failure reason catalogs
- a global scheduler for multiple services
- service-specific safety thresholds or unsafe-condition definitions

Kinflow, Foreman, and future Cortext services adopt `tickerd` by providing adapters.

## Vocabulary

The kernel uses generic vocabulary:

- work item
- item_id
- items_scanned
- items_processed
- items_blocked
- items_failed
- active
- suspended
- observe_only

Adapters may map these terms to service-specific concepts at their boundary.
```

### Spec 2: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/specs/runtime-contract.md

Hash: 1d3854eae52dfcd167e1db594a8dc55c058b1ad029e01ae322319f349be6213b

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
- configuration, preflight, and ownership failure records
- event-sink write failures, which must propagate through the sink failure path and must not be converted into suppressed or no-op events

Event filtering must not change cycle execution, scheduling cadence, reconciliation decisions, work processing, retry behavior, health/readiness calculations, or failure propagation.

Durable file event sinks must be configured with a bounded retention policy. Semantic filtering and operational rotation are complementary controls.

## Durable File Event Storage

The general `JsonlFileEventSink` construction may be used for short-lived development streams, including explicitly unbounded debug streams.

Any runtime capability that claims bounded durable file storage must provide a supported construction path that requires:

- positive maximum bytes
- positive backup count
- deterministic rotation order
- explicit behavior for a single event record larger than the configured byte budget

For `tickerd.runtime-capabilities.v1`, an oversized individual event record must fail closed before writing a partial or unbounded record. That failure follows the event-sink write failure path and must not recursively emit additional records through the failed sink.

## Safety Gate

The safety gate is a service-agnostic pre-cycle boundary. Consumers provide the safety condition and reason facts; Tickerd owns the generic lifecycle mechanics.

If no safety gate is configured, the explicit default outcome is `allow`.

Each foreground cycle must evaluate the safety gate before any governed adapter operation. For `tickerd.runtime-capabilities.v1`, the exhaustive governed adapter operation vocabulary is:

- `list_work_items`
- `reconcile`
- `process_work_item`
- `processor_invocation`
- `external_side_effect_permission`

The machine-readable capability descriptor is the source of truth for this token vocabulary. Prose labels such as work discovery, reconciliation, work processing, processor invocation, and side-effect permission are aliases for those exact tokens. Consumers may perform their own safety measurement before calling Tickerd; Tickerd does not inspect consumer storage, ledger, provider, or domain state.

Safety-gate outcomes are:

- `allow` — continue the cycle normally
- `suspend` — transition health to `DOWN` and not ready, emit terminal evidence, perform no governed adapter operation, and stop running further cycles until the process is externally terminated
- `terminate_nonzero` — transition health to `DOWN` and not ready, emit terminal evidence, release ownership, and exit nonzero

A safety-gate exception fails closed as `terminate_nonzero`.

Safety stop is distinct from runtime mode `suspended`. Runtime mode `suspended` remains an ordinary mode that blocks processing inside a running cycle. Safety-stop `suspend` is terminal for the foreground loop until external termination and must not busy-loop or emit per-tick idle records.

Safety terminal evidence must include:

- event name
- safety outcome
- trace id
- reason facts supplied by the consumer, encoded as bounded generic data
- state `DOWN`
- readiness `false`
- reporting failures, if any

Filtering must not suppress safety-stop, startup, shutdown, health-transition, ownership, or failure evidence.

Event and health sink failure behavior during a safety stop must be bounded:

- Tickerd attempts the not-ready health snapshot at most once.
- Tickerd attempts the configured event sink terminal diagnostic at most once.
- If the event sink rejects that diagnostic, Tickerd may write one bounded JSON diagnostic to stderr.
- Stderr failure is terminal and triggers no further reporting.
- Sink failures must not recursively emit more failures through the failed sink.

Ownership must be released on `terminate_nonzero`. Ownership remains held during safety-stop `suspend` until external termination or normal process cleanup releases it.

## Fatal Threshold

The foreground runner counts consecutive fatal cycles. When the count reaches `max_consecutive_fatal_cycles`, it emits `fatal_threshold_exceeded`, shuts the kernel down, releases ownership, and exits non-zero.

## Singleton Ownership

A runner must acquire ownership before entering the loop. Ownership must include a heartbeat refreshed during operation. Lock backends define the storage mechanism; the core contract requires only singleton semantics and auditable owner metadata.
```

### Spec 3: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/specs/compatibility.md

Hash: 5973135760c34c13fc19bbca43db00c8414611acd383392eb0a6908574aa3aa1

```markdown
# Compatibility Contract

This file is normative for cross-repository Tickerd adoption promises.

## Capability Identity

Tickerd exposes runtime capabilities through stable, case-sensitive capability identifiers.

The initial capability identity is:

```text
tickerd.runtime-capabilities.v1
```

Consumers must exact-match capability identifiers. A compatible implementation may expose additional metadata, but it must not reinterpret an existing capability identity. Any incompatible semantic change requires a new capability identity.

## Machine-Readable Authority

The machine-readable contract for `tickerd.runtime-capabilities.v1` is:

```text
contracts/tickerd.runtime-capabilities.v1.json
```

The public Python API must expose the same capability identity and descriptor content in deterministic order so consumers can compare the installed package against their required capability.

## Capability Scope

`tickerd.runtime-capabilities.v1` covers Tickerd-owned runtime behavior only:

- meaningful versus verbose event-summary emission
- bounded durable event-file storage
- active, observe-only, and suspended runtime modes
- tick cadence and no burst catch-up
- collapsed reconciliation cadence
- health and readiness transitions
- singleton ownership and heartbeat semantics
- failure propagation and fatal-threshold behavior
- generic pre-cycle safety-stop mechanics

The capability does not cover consumer domain behavior, service-specific storage measurement, domain reason codes, ledger state, work eligibility, retry semantics, reconciliation meaning, notification semantics, provider behavior, or external side-effect policy.

## Consumer Boundary

Consumers own their unsafe-condition definition and reason facts. Tickerd owns only the generic pre-cycle gate lifecycle:

- evaluate before any governed adapter operation in the descriptor token vocabulary: `list_work_items`, `reconcile`, `process_work_item`, `processor_invocation`, or `external_side_effect_permission`
- fail closed when gate evaluation raises
- transition health to `DOWN` and not ready for stop outcomes
- emit bounded terminal evidence
- release ownership on nonzero termination
- avoid per-tick durable idle output while suspended by a safety stop

Existing consumers that do not configure a safety gate use an explicit safe default equivalent to `allow`.

## Compatibility Tests

Compatibility requires executable tests proving:

- the exact capability identity and descriptor are public and deterministic
- the descriptor claims match implemented behavior
- unsupported or incompatible capability identities do not pass exact-match checks
- the no-gate default preserves existing adapter conformance
```

### Spec 4: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/contracts/tickerd.runtime-capabilities.v1.json

Hash: ce1fb2e347bbe182af779c39459f0e11545c56f53a1c8cfdd80b24da92c01c53

```markdown
{
  "capability_id": "tickerd.runtime-capabilities.v1",
  "schema_version": "tickerd.capability-descriptor.v1",
  "case_sensitive": true,
  "incompatible_change_requires_new_capability_id": true,
  "public_python_api": {
    "module": "tickerd.capabilities",
    "identity_name": "RUNTIME_CAPABILITY_ID",
    "descriptor_name": "RUNTIME_CAPABILITY_DESCRIPTOR",
    "required_identity_function": "require_runtime_capability"
  },
  "claims": [
    {
      "id": "bounded_durable_event_file_storage",
      "summary": "A supported durable JSONL file sink construction requires positive max_bytes, positive backup_count, deterministic rotation, and fail-closed oversized-record behavior."
    },
    {
      "id": "collapsed_reconciliation_cadence",
      "summary": "At most one due reconcile cadence is represented per main loop iteration; missed intervals collapse and are not replayed as a burst."
    },
    {
      "id": "failure_propagation_and_fatal_threshold",
      "summary": "Worker or adapter failures remain visible, event-sink write failures propagate through the sink failure path, and consecutive fatal cycles stop at the configured threshold."
    },
    {
      "id": "generic_pre_cycle_safety_stop",
      "summary": "A consumer-supplied safety gate is evaluated before work discovery, reconciliation, processing, processor invocation, or external side-effect permission; allow continues, suspend stops further cycles, terminate_nonzero exits nonzero, and gate exceptions fail closed."
    },
    {
      "id": "health_and_readiness_transitions",
      "summary": "Startup, first-success, shutdown, safety-stop, and fatal-threshold transitions deterministically update health/readiness snapshots and retain transition evidence."
    },
    {
      "id": "meaningful_or_verbose_event_summaries",
      "summary": "Meaningful mode suppresses only successful idle non-reconcile cycle summaries; verbose mode emits every cycle summary."
    },
    {
      "id": "runtime_modes",
      "summary": "active permits processing, observe_only calls processors with side_effects_allowed=false, and suspended blocks processing inside a running cycle."
    },
    {
      "id": "singleton_ownership_heartbeat",
      "summary": "Foreground runners acquire singleton ownership before the loop, refresh owner heartbeat during operation, and release ownership on cleanup or nonzero termination."
    },
    {
      "id": "tick_cadence_no_burst_catchup",
      "summary": "Tick scheduling uses the next future boundary after cycle end and does not execute burst catch-up loops after overrun."
    }
  ],
  "safety_gate": {
    "default": "allow",
    "outcomes": [
      "allow",
      "suspend",
      "terminate_nonzero"
    ],
    "exception_behavior": "terminate_nonzero",
    "precedes": [
      "list_work_items",
      "reconcile",
      "process_work_item",
      "processor_invocation",
      "external_side_effect_permission"
    ],
    "governed_adapter_operation_vocabulary": {
      "exhaustive": true,
      "operations": [
        "list_work_items",
        "reconcile",
        "process_work_item",
        "processor_invocation",
        "external_side_effect_permission"
      ]
    },
    "terminal_reporting": {
      "health_sink_attempts": 1,
      "event_sink_attempts": 1,
      "stderr_fallback_attempts": 1,
      "recursive_failure_emission": false
    }
  },
  "descriptor_ordering": "claims sorted lexicographically by id"
}
```
