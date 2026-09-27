# Runtime Contract

This file is normative for `tickerd` runtime behavior.

The robustness requirements clarified on 2026-09-26 are accepted implementation
targets for the planned v2 capability, not a claim that version 0.2.0 or its v1
descriptor implements them. Existing explicit v1 guarantees remain the baseline;
the new configuration and lifecycle requirements apply to the planned revision.
See the acceptance checks below and `specs/compatibility.md` for release requirements.

For a v2 implementation, `contracts/tickerd.runtime-capabilities.v2.json` and its
matching packaged copy will be the machine-readable authority. They must carry
the inherited v1 guarantees listed in `specs/compatibility.md`, including the
exact governed-operation vocabulary. References to v1 below identify inherited
baseline guarantees, not permission to certify v2 behavior with a v1 descriptor.

## Clock

Runtime scheduling uses UTC wall-clock timestamps.

Elapsed-time maintenance intervals and shutdown grace use a monotonic clock so
wall-clock corrections cannot extend their deadlines. Published timestamps remain
UTC wall-clock values.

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

Every subsequent successful full cycle also restores `UP` and clears the last
failure reason. A failed cycle, including an exception from mode reading, work
discovery, processing, or reconciliation, transitions health to `DEGRADED` and
records the failure. Readiness remains true while recoverable failures are below
the fatal threshold. Success resets the consecutive-failure count.

Shutdown, fatal threshold, ownership failure, ordinary sink failure, and safety
stop transition health to `DOWN` and not ready. An interrupted, incomplete cycle
must not be recorded as a successful cycle. Actual state/readiness changes retain
event evidence, subject to the bounded reporting rules when a sink is unavailable.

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

Snapshots use their publication-attempt time, not the start time of a completed
cycle. Periodic publication repeats the latest established state; it must not
invent a successful cycle or clear a failure. `max_health_age_ms` measures snapshot
freshness, not time since the last successful cycle.

`health_emit_interval_ms` governs periodic publication in addition to immediate
publication at startup, cycle completion, failure, state/readiness transition, and
shutdown. Coincident triggers may share one write. Safety-stop suspension is an
exception: its terminal health snapshot is attempted once and is not republished.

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

Both v1 and the planned v2 require an oversized individual event record to fail
closed before writing a partial or unbounded record. That failure follows the
event-sink write failure path and must not recursively emit additional records
through the failed sink.

## Ordinary Sink Failures

Outside safety-stop reporting, an event- or health-sink exception is an immediate
terminal infrastructure failure, not a recoverable adapter failure counted toward
`max_consecutive_fatal_cycles`. This includes serialization, oversized-record,
startup, cycle, and shutdown write failures. No further adapter operation may start.

The runner marks its internal health `DOWN` and not ready and exits nonzero after
cleanup. It must not retry or emit another diagnostic through a sink that has
already failed during this termination path. It may attempt one terminal write to
each independent sink that has not failed, then at most one bounded stderr
diagnostic if terminal event evidence could not be written. The triggering failed
write counts as the attempt for that sink. A failure of an independent sink must
not prevent the remaining independent cleanup actions.

Terminal diagnostics identify the initiating failure and any reporting failures.
Stderr failure causes no further reporting. Publication is best effort: if the
health sink fails, its persisted snapshot may remain unchanged until consumers
reject it as stale. The runner must not claim that terminal health was persisted.

Safety-stop reporting retains the separate rules below, including retaining
ownership for `suspend` even when terminal reporting fails.

## Terminal Reporting Order

For requested shutdown, fatal-threshold termination, infrastructure termination,
and safety stops, use this sequence:

1. Set internal health to `DOWN` and not ready, and collect the initiating cause,
   completed-call result, pending shutdown, and any known failures.
2. Attempt the terminal health write first, unless that sink has already failed
   or its terminal attempt has already been consumed. Record any health-write
   failure before constructing the event diagnostic.
3. Construct and attempt the event diagnostic with the known health-write result,
   unless its sink has already failed or its terminal attempt has been consumed.
4. If terminal event evidence could not be written, attempt stderr at most once,
   including known health- and event-sink failure codes. End reporting if stderr
   fails. Do not retry any failed sink.

After each reporting failure, reapply shutdown precedence before constructing
subsequent evidence. An ordinary sink failure during timely requested shutdown
changes its outcome to nonzero termination. Therefore, ordinary shutdown that
reaches stderr uses `runtime_stop` / `terminate_nonzero`; successful ordinary
shutdown with written event evidence has no stderr fallback. Safety-stop reporting
retains its exception: reporting failures do not change the selected safety action
encoded by `safety_stop`. No additional compact outcome or larger byte budget is
required for requested shutdown.

The write that triggers termination consumes that sink's attempt; it is not
repeated by this sequence. For an initiating event failure, skip the event retry
but still attempt health before stderr. Reporting must describe failures known at
construction time, not predict later failures. Cleanup failures discovered after
reporting may change the final exit result; they do not reset reporting budgets
or require rewriting already-published evidence. Acquisition failure must still
respect the prohibition on overwriting another owner's health surface.

## Safety Gate

The safety gate is a service-agnostic pre-cycle boundary. Consumers provide the safety condition and reason facts; Tickerd owns the generic lifecycle mechanics.

If no safety gate is configured, the explicit default outcome is `allow`.

Each foreground cycle must evaluate the safety gate before any governed adapter
operation. V2 inherits v1's exhaustive governed adapter operation vocabulary:

- `list_work_items`
- `reconcile`
- `process_work_item`
- `processor_invocation`
- `external_side_effect_permission`

The descriptor for the implementation's advertised capability is the source of
truth for this token vocabulary; the future v2 descriptor must reproduce these
tokens and their exhaustiveness explicitly. Prose labels such as work discovery,
reconciliation, work processing, processor invocation, and side-effect permission
are aliases for those exact tokens. Consumers may perform their own safety
measurement before calling Tickerd; Tickerd does not inspect consumer storage,
ledger, provider, or domain state.

Safety-gate outcomes are:

- `allow` — continue the cycle normally
- `suspend` — transition health to `DOWN` and not ready, emit terminal evidence, perform no governed adapter operation, and wait for shutdown while retaining ownership; an already-pending shutdown follows the precedence rules below
- `terminate_nonzero` — transition health to `DOWN` and not ready, emit terminal evidence, release ownership, and exit nonzero

A safety-gate exception fails closed as `terminate_nonzero`.

Gate-result validation is part of guarded evaluation. A missing or malformed
decision or unsupported action also fails closed as `terminate_nonzero`, with a
runtime-owned diagnostic reason, before any governed adapter operation.

Safety stop is distinct from runtime mode `suspended`. Runtime mode `suspended`
remains an ordinary mode that blocks processing inside a running cycle. Safety-stop
`suspend` is terminal for cycle execution and must not busy-loop or emit per-tick
idle records. It does not prevent shutdown handling or ownership maintenance.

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
- Stderr failure ends reporting attempts only; it does not change the selected
  safety action. `suspend` continues ownership maintenance and interruptible
  shutdown waiting; `terminate_nonzero` continues cleanup and nonzero exit.
- Sink failures must not recursively emit more failures through the failed sink.

Consumer reason text and facts must be normalized before terminal record
construction. Circular, excessively deep, unsupported, or unserializable values
must be replaced by bounded omission markers; normalization must not invoke
arbitrary consumer string conversion. A facts-encoding failure must not change a
valid stop action, prevent cleanup, or suppress the terminal reporting attempt.

`safety_reason_max_bytes` bounds each of the JSON-encoded reason and facts values
in UTF-8, including quotes and escapes. Truncation or omission must be indicated
in the terminal diagnostic. Configuration must reject a budget too small to
encode the empty string or object (two bytes). Normalization must bound traversal
and retained output rather than serialize an unlimited consumer object before
measuring it.

`terminal_stderr_max_bytes` bounds the entire UTF-8 fallback record, including its
newline, identifiers, reasons, and reporting failures. If the detailed record does
not fit, use the mandatory compact encoding below. Identifiers and consumer
details are omitted in that fallback; this is an explicit exception to the full
terminal-evidence fields. Recheck the final byte count before writing; never slice
serialized JSON into invalid JSON or exceed the budget for optional fields.

The compact record has exactly these fields in the order shown, JSON-encoded
without separator whitespace, followed by one LF byte:

```json
{"event":"runtime_stop","outcome":"terminate_nonzero","state":"DOWN","readiness":false,"reporting_failures":["health_sink_unavailable","event_sink_unavailable"],"truncated":true}
```

`event` is `safety_stop` for safety outcomes and `runtime_stop` otherwise.
`outcome` is the selected safety action (`suspend` or `terminate_nonzero`), or
`terminate_nonzero` for other terminal failures. The failure list contains only
the applicable codes shown above, in health-then-event order; event failure is
always present when stderr is attempted. All compact values are runtime-owned
ASCII literals. The record shown is the longest legal combination: **179 UTF-8
bytes including LF**. Thus configuration must accept budgets of 179 bytes or more
and reject smaller values before startup. There is no additional 512-byte floor.
If shutdown overrides a pending suspension, the compact record retains its
selected safety outcome; it does not claim to encode the final process exit.

Ownership must be released on `terminate_nonzero`. Ownership remains held during safety-stop `suspend` until external termination or normal process cleanup releases it.

## Fatal Threshold

The foreground runner counts consecutive fatal cycles. When the count reaches `max_consecutive_fatal_cycles`, it emits `fatal_threshold_exceeded`, shuts the kernel down, releases ownership, and exits non-zero.

One failed cycle counts once, whether it returns an unsuccessful summary or raises
an adapter exception. A successful full cycle resets the count. Infrastructure
failures in sinks or ownership terminate immediately under their own rules. If
threshold reporting itself fails, bounded sink-failure cleanup takes precedence
over further reporting, and the outcome remains nonzero.

## Shutdown

Shutdown requests wake an idle tick or maintenance wait. The runner checks for
shutdown after waking, before starting a cycle, and between adapter calls. Once
the request is observed, it starts no further mode, safety-gate, discovery,
processing, or reconciliation call. An already-running synchronous call may
finish; remaining calls in that cycle are skipped. Partial work is not rolled
back, and the incomplete cycle is not counted as a successful full cycle.

`shutdown_grace_ms` is a cooperative drain budget measured from the first request;
repeated requests do not extend it. If an in-flight call returns after the budget,
grace is exceeded. The runner performs bounded terminal reporting and cleanup;
the precedence rules below select the reason and exit status. Without a
higher-priority failure, grace expiry exits nonzero with reason
`shutdown_grace_exceeded`, and timely requested shutdown exits zero.

### Completed Calls and Pending Shutdown

After an in-flight call returns, interpret its result before selecting shutdown
cleanup. No subsequent adapter call may start. Apply these rules even when the
shutdown request arrived during safety-gate evaluation:

| Completed-call result | Required treatment with shutdown pending |
| --- | --- |
| Gate returns `allow` | Start no cycle work; proceed to requested shutdown or grace-expired cleanup. |
| Gate returns `suspend` | Apply the safety decision and attempt its bounded terminal evidence first, then immediately handle the pending shutdown without entering a suspension wait. Release ownership in cleanup; exit zero if within grace and no higher-priority failure, otherwise nonzero. |
| Gate returns `terminate_nonzero`, raises, or returns an invalid decision | Apply the safety termination and attempt its bounded evidence before cleanup. Exit nonzero; the safety reason takes precedence over grace expiry or requested shutdown. |
| Adapter raises or returns a failed processing/reconcile result | Classify the interrupted cycle as failed, retain the previous successful-cycle identity, and increment its fatal count once. Preserve failure evidence. If the count reaches the threshold, select fatal-threshold termination; otherwise the failure remains recoverable and requested shutdown may exit zero within grace. |
| Adapter returns successfully but the cycle is interrupted | Classify the cycle as interrupted, not successful; neither increment nor reset the fatal count. Proceed to shutdown cleanup. |

Terminal health is `DOWN` and not ready, including when a recoverable adapter
failure overlaps shutdown; there is no required intermediate `DEGRADED`
publication. The terminal diagnostic includes the completed-call failure and
fatal count, when applicable. A safety diagnostic with shutdown already pending
also records that request, whether grace was exceeded, and the selected terminal
reason. That one diagnostic satisfies both safety and shutdown evidence; do not
emit an additional shutdown record or health snapshot through the same terminal
reporting path. Compact stderr fallback may omit these details as specified above.

Choose the primary terminal reason using the first applicable row, while retaining
other known causes in detailed evidence:

| Priority | Cause | Exit status |
| --- | --- | --- |
| 1 | Ownership/acquisition/renewal/release failure, ordinary sink failure, or cleanup failure; first observed if several apply | Nonzero |
| 2 | Safety `terminate_nonzero`, including failed gate evaluation/validation | Nonzero |
| 3 | Fatal cycle threshold reached | Nonzero |
| 4 | Shutdown grace exceeded | Nonzero |
| 5 | Requested shutdown, including shutdown of safety suspension | Zero |

Rows 1–4 define the independent terminal failures referenced by shutdown.
Recoverable adapter failure below threshold is not one. Sink and stderr failures
while reporting a safety stop are excluded from priority 1 and do not change its
action. A subsequent ownership or cleanup failure still applies. If shutdown is
requested after safety-stop evidence was attempted, handle it with the same
precedence rules and remaining reporting budget; do not repeat consumed attempts.

The synchronous API cannot forcibly cancel a blocked Python call. The grace
budget is not a guarantee that the process will exit by that deadline. Adapters
and operational backends must bound blocking calls; a process supervisor enforces
any hard termination deadline. Tickerd must not release ownership while detached
work can still produce effects. Ownership is retained until the in-flight call
returns and cleanup runs, or process termination releases the underlying lock.

## Maintenance Cadence

`owner_heartbeat_interval_ms` and `health_emit_interval_ms` are maintenance targets
independent of tick cadence. Idle waiting wakes for the earliest tick, maintenance
deadline, or shutdown request. Maintenance also runs when due at boundaries
between synchronous adapter calls. Missed maintenance intervals collapse into
one current update; they are not replayed as a burst. Maintenance alone does not
generate durable per-tick event records.

The runtime does not introduce concurrent calls to adapters, leases, or sinks to
meet these targets. A blocking callback can delay maintenance. Consumers must
bound callback durations and leave sufficient margin between maintenance
intervals and their health/lease expiry limits. Expiring-lease backends are only
supported when these bounds keep ownership valid throughout adapter execution;
they must reject renewal after ownership is lost. A future background-renewal
model requires an explicit concurrency and compatibility contract.

Safety-stop suspension continues ownership maintenance on the heartbeat interval
and waits interruptibly for shutdown, but does not run cycles, re-evaluate the
gate, or republish health. Lease-maintenance failure ends suspension nonzero.

## Singleton Ownership

A runner must acquire ownership before entering the loop. Ownership must include a heartbeat refreshed during operation. Lock backends define the storage mechanism; the core contract requires only singleton semantics and auditable owner metadata.

Acquisition succeeds only after both the underlying lock and initial owner
metadata publication succeed. Any failure before returning a lease must release
the acquired lock and close its resources, independently of garbage collection
or retained exception tracebacks. A caller must not need a returned lease to
clean up partial acquisition.

Renewal failure is terminal: no further adapter call may start, health becomes
`DOWN` and not ready, and cleanup exits nonzero using bounded terminal reporting.
Release must be idempotent. A release failure must not prevent restoration of
signal handlers or other independent cleanup and must result in a nonzero exit.
An acquisition failure must not overwrite the active owner's health surface.

## Robustness Acceptance Checks

Before these targets are described as implemented, executable checks must cover:

- Successful, failed, then successful cycles yield `UP`, `DEGRADED`, then `UP`,
  with transition evidence; adapter exceptions degrade health and preserve the
  prior successful-cycle identity.
- Shutdown during idle waiting starts no cycle; shutdown during an adapter call
  starts no subsequent adapter call. Grace expiry returns nonzero once the call
  finishes, and ownership is held throughout the drain.
- Shutdown during gate evaluation covers `allow`, `suspend`, `terminate_nonzero`,
  gate exception, and invalid result, both within and beyond grace. Verify safety
  evidence precedes cleanup, suspension is not entered with shutdown pending,
  terminal writes are not duplicated, and the precedence table selects the exit.
- Shutdown overlapping adapter exception or failed result counts a failed cycle
  once, retains failure evidence and prior success identity, and distinguishes
  below-threshold zero exit from threshold/grace/infrastructure nonzero exits.
  A successfully returned call in an interrupted cycle does not reset the count.
- Ordinary sink failures at startup, cycle execution, and shutdown exit nonzero,
  do not retry the failed sink, and still attempt independent cleanup. Secondary
  reporting failures remain bounded.
- Reporting attempts health before constructing the event. Inject health and
  event failures separately and together; check the event or stderr includes all
  already-known reporting failures, in order, without additional sink attempts.
- During timely requested shutdown, inject an event-write failure after a
  successful terminal health write. Verify the failure changes the exit to nonzero
  before fallback construction, stderr uses `runtime_stop` / `terminate_nonzero`,
  the event sink is not retried, and compact output fits 179 bytes including LF.
  With both writes successful, verify zero exit and no stderr fallback. Safety-stop
  reporting failures must continue to preserve their selected safety outcome.
- Invalid gate decisions fail closed; circular/deep facts and oversized reasons
  preserve valid stop outcomes and yield bounded evidence. Final stderr bytes,
  including multibyte text, escapes, and the newline, never exceed the budget.
- Enumerate every legal compact-record combination and verify the maximum is
  179 bytes including LF. Accept budgets of 179 and 300 bytes, reject 178 before
  startup, and keep both reason/facts JSON values within their own budget.
- Long tick waits still service configured maintenance targets. Slow synchronous
  calls exercise the documented delay behavior; completion snapshots use current
  publication time. Clock adjustments do not extend elapsed-time deadlines.
- Safety suspension without a test cycle limit retains ownership and refreshes
  its heartbeat without repeated health/event writes until shutdown; renewal
  failure terminates nonzero.
- Failure of health, event, and stderr during safety suspension ends reporting
  only; ownership remains held and heartbeats continue until requested shutdown
  or ownership failure. Repeat with safety termination and verify nonzero cleanup.
- Inject lease expiry during a slow active callback: after return, rejected
  renewal prevents every subsequent adapter call, terminal evidence stays bounded,
  cleanup runs, and exit is nonzero. This checks detection after a violated timing
  assumption; it does not promise safe side effects after expiry inside the call.
- Real file-lock contention preserves singleton ownership, and failure of initial
  owner publication releases the lock even while its exception traceback is held.
  Cleanup failures do not skip signal-handler restoration.

Use deterministic clocks and injected failures for state transitions, plus process
integration checks for signal handling and file ownership. Existing adapter and
capability conformance checks must continue to pass.
