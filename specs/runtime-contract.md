# Runtime Contract

This file is normative for `tickerd` runtime behavior.

The robustness requirements reviewed in September 2026 define the v2 behavior
implemented by version 0.3.0. Version 0.2.0 and its frozen v1 descriptor do not
certify these changes. The implementation and its acceptance tests live in this
repository; this document does not imply that a package has been published or
that consumers have migrated.

`contracts/tickerd.runtime-capabilities.v2.json` and its matching packaged copy
are the machine-readable authority for v2. They carry the existing guarantees
listed in `specs/compatibility.md`, including the exact governed-operation
vocabulary. That document distinguishes frozen v1 descriptor claims from existing
prose guarantees such as cycle identity. V1 cannot certify v2 behavior.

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
reconcile_due = last_reconcile_boundary_ms is unset or reconcile_boundary_ms > last_reconcile_boundary_ms
```

At most one due reconcile cadence is represented per main loop iteration. Missed reconcile intervals collapse into the latest due boundary and must not be replayed as a burst.

The kernel owns `last_reconcile_boundary_ms` as in-memory state for one daemon
run, initially unset. Select the boundary once from `actual_start_ts` for that
cycle; a long cycle does not select a second boundary. On the first eligible
cycle of a new run, the current boundary is due. The checkpoint is not persisted
or restored across restarts and is not a consumer work-completion cursor.

When due, reconciliation requires `max_reconcile_batches_per_tick` successful
calls, each with `max_batches=1`. Stop the sequence on a failed result, exception,
or observed shutdown. Advance the checkpoint to the selected boundary immediately
after the final required successful return, before subsequent reporting, even if
earlier processing failed or shutdown arrived during that final call. Do not
advance it for a failed, skipped, or partially completed reconciliation sequence.
A later failure elsewhere in the cycle does not roll the checkpoint back.

After an unsuccessful sequence, the next eligible cycle selects the latest
boundary again: retry the same boundary if it is still current, or collapse to
the newer one if time advanced. A backward wall-clock adjustment does not lower
an established checkpoint. Restart may repeat a previously reconciled boundary;
consumer adapters own tolerance of repeated or partial reconciliation effects.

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

### Cycle Completion

A full cycle completes mode reading, discovery, handling of all discovered items,
and every due reconciliation batch without shutdown interruption or terminal
failure. A returned `BLOCKED` processing result is not a failure. Runtime-mode
`suspended` still performs discovery and due reconciliation, but marks discovered
items blocked without invoking the processor. It is distinct from safety-stop
suspension, which runs no cycles.

| Outcome | Successful-cycle identity and health | Consecutive-failure count |
| --- | --- | --- |
| Full `active` cycle with no failed processing or reconcile result | Record this cycle; set `UP` and clear the failure reason | Reset to zero |
| Full `observe_only` cycle with no failed result; processors receive `side_effects_allowed=False` | Same success treatment | Reset to zero |
| Full runtime-mode `suspended` cycle with successful discovery and any due reconciliation | Same success treatment, even when all items are blocked | Reset to zero |
| Any of these modes with no discovered work | Same success treatment if any due reconciliation succeeds | Reset to zero |
| Adapter exception or failed processing/reconcile result, including during interrupted shutdown | Retain prior successful identity; record failure; `DEGRADED` unless terminal handling requires `DOWN` | Increment once per cycle |
| Shutdown-interrupted cycle with no adapter failure | Retain prior successful identity; terminal health is `DOWN` | Preserve count |
| Safety stop or infrastructure termination | Retain prior successful identity; terminal health is `DOWN` | Does not itself increment or reset count |

Terminal handling overrides success when a sink or ownership failure occurs while
finishing a cycle; that cycle must not be committed as successful. Completing all
adapter work alone is insufficient. Mode-specific intentional blocking and empty
discovery are not interruptions. Failure classification takes precedence over
interruption; reaching the fatal threshold triggers the terminal rules below.
Health `UP` therefore means the allowed cycle completed successfully, not that
side effects occurred or that all discovered work was processed.

### Completion Publication

Cycle completion uses serial, non-transactional sinks: emit any required health
transition event, emit any selected cycle summary, then publish the candidate
health snapshot. Commit completion only after all these calls return successfully.
A failure rolls back the candidate successful identity and health before terminal
handling; it cannot retract already-written events.

Consequently, cycle-completion `health_transition` and `cycle_summary` events must
carry `provisional: true`. Their state and `cycle_success` fields describe the
candidate outcome, not a committed transition or success. A cycle summary starts
with `completion_committed: false`; the in-memory summary changes to `true` only
after completion publication succeeds. Emitted copies remain provisional.

Consumers must not count provisional records alone as committed successes. A
successfully published health snapshot naming that `last_successful_cycle_id`,
or terminal `completed_cycle` evidence with both `completion_committed: true` and
`cycle_success: true`, confirms success. Without confirmation the outcome remains
unconfirmed; a later snapshot naming another cycle does not confirm earlier ones.
Snapshot storage is not a historical success ledger. No additional per-tick
commit event or retry of failed sinks is required. A sink that writes and then
raises can leave ambiguous external evidence; this protocol does not promise
atomic publication across independent sinks.

For direct kernel use without a health publisher, completion commits after its
required event calls succeed, and the returned summary carries the confirmation.

Discovery includes validating every returned item's `item_id` as a plain string
and capturing it once for kernel event construction. Missing, invalid, or raising
identifiers are discovery adapter failures; no discovered item is processed until
validation of the whole snapshot succeeds. These failures use the ordinary
recoverable-cycle and fatal-threshold rules.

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

For every terminal cycle-completion class, `last_failure_reason` is replaced by
the current terminal reason; it neither preserves an earlier recoverable reason
nor becomes empty solely because shutdown is clean. Use the following mapping
when setting internal terminal health and constructing its snapshot:

| Terminal condition | `last_failure_reason` |
| --- | --- |
| Timely requested shutdown with no higher-priority terminal failure, including interruption after a recoverable adapter failure below threshold | `requested` |
| Shutdown grace expiry with no higher-priority failure | `shutdown_grace_exceeded` |
| Fatal cycle threshold with no higher-priority failure | `fatal_threshold_exceeded` |
| Gate returns a valid explicit `terminate_nonzero` decision | `safety_terminate_nonzero` |
| Gate evaluation raises before returning a decision | `safety_gate_evaluation_failed` |
| Returned gate decision is missing, malformed, unsupported, or fails validation, including a validation exception | `safety_gate_invalid_decision` |
| Ownership acquisition fails, including initial owner-metadata publication | `ownership_acquisition_failed` |
| Ownership renewal fails or loss of previously acquired ownership is detected | `ownership_renewal_failed` |
| Ownership release fails, including release during partial-acquisition cleanup | `ownership_release_failed` |
| Ordinary health-sink write fails, including encoding or serialization | `health_sink_failed` |
| Ordinary event-sink write fails, including encoding, serialization, or oversized-record rejection | `event_sink_failed` |
| Other cleanup action fails | `cleanup_failed` |
| Safety-stop suspension with no pending shutdown or independent terminal failure | `safety_suspend` |

Select the winning cause using the Shutdown precedence table and its first-observed
rule, then assign the exact literal above; row order here does not establish
priority. Classify each failure by the operation that failed: a release failure is
`ownership_release_failed`, not also a generic cleanup failure. If acquisition
and its cleanup both fail, preserve their observation order for primary-cause
selection. These are runtime-owned field values: consumer safety reasons, custom
shutdown text, and exception messages never replace or extend them. Retain such
details only in the applicable bounded detailed evidence. This mapping does not
change compact stderr fields or reporting-failure codes, and safety-reporting
sink failures remain excluded from ordinary infrastructure escalation.

A safety suspension with shutdown already pending uses the applicable shutdown
row, while its diagnostic retains the selected safety action. Recompute the
internal field when later causes change the primary terminal reason. The snapshot
contains the value selected from causes known at construction time: later shutdown,
reporting, or cleanup failures do not rewrite it or restore a consumed health
attempt. If health publication is skipped or fails, no persisted update is claimed.
Earlier adapter failures remain in the required event evidence; this field describes
the current terminal cause rather than the history of failures.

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

Both v1 and v2 require an oversized individual event record to fail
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

A later cleanup failure uses the separate Cleanup Failure Evidence allowance;
it does not permit another terminal event fallback or a retry of failed stderr.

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
2. Set `last_failure_reason` using Health and Readiness, then attempt the terminal
   health write first, unless that sink has already failed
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

Both detailed and compact stderr fallbacks use the same `event` and `outcome`
fields: `runtime_stop` / `terminate_nonzero` for ordinary termination, or
`safety_stop` / the selected safety action. Extra detailed fields do not replace
this discriminator pair.

The write that triggers termination consumes that sink's attempt; it is not
repeated by this sequence. For an initiating event failure, skip the event retry
but still attempt health before stderr. Reporting must describe failures known at
construction time, not predict later failures. Cleanup failures discovered after
reporting may change the final exit result. They use the separate bounded cleanup
diagnostic below; they do not reset terminal reporting budgets or require rewriting
already-published evidence. Acquisition failure must still respect the prohibition
on overwriting another owner's health surface.

### Cleanup Failure Evidence

Keep terminal health/event reporting before ownership release. Attempt each
independent cleanup action even if another fails. After all cleanup attempts, if
any failed, attempt one process-local stderr cleanup diagnostic, unless stderr
already failed earlier in this termination path. Never reopen, retry, or write
health/event sinks after release to report cleanup failure. This rule also applies
to cleanup after safety suspension ends and to partial-acquisition cleanup failures
reported by a lock backend; the backend must preserve that failure classification
when propagating the acquisition exception.

The diagnostic has exactly the following fields and order, no separator
whitespace, and one trailing LF:

```json
{"event":"cleanup_failure","reason":"ownership_release_failed","state":"DOWN","readiness":false,"exit_status":"nonzero"}
```

Use `ownership_release_failed` for lock/lease release failure and `cleanup_failed`
for other cleanup failures. Report the first observed cleanup failure if several
occur. The record identifies a cleanup failure and the final nonzero exit; it
does not replace an earlier, higher-precedence primary reason or the selected
safety action. It contains no consumer data, identifiers, or exception text.

This is one additional stderr attempt, separate from the at-most-one terminal
event fallback. A previous successful stderr fallback does not consume this
cleanup allowance; a previous stderr failure suppresses it. Failure of the cleanup
diagnostic is not retried and creates no additional reporting. With no cleanup
failure, no cleanup diagnostic is emitted. Thus there are at most two stderr
records per termination path, each bounded by `terminal_stderr_max_bytes`, for a
combined bound of twice that budget. Both cleanup variants fit the existing
179-byte minimum. Successful stderr delivery is best effort; if it fails, the
nonzero exit remains the available signal. No stronger persistence is promised.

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
truth for this token vocabulary; the v2 descriptor must reproduce these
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

These are safety and size requirements, not a canonical detailed-evidence format.
Implementations must document finite traversal limits, supported types, omission
markers, and retention rules, and verify them with cyclic, deep, unsupported,
multibyte, and over-budget inputs. Consumers must not depend on optional facts'
ordering, exact omission-marker text, or byte-identical detailed diagnostics
across implementations. The compact stderr encodings remain exact contracts.

`terminal_stderr_max_bytes` bounds each entire UTF-8 stderr record, including its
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
always present when this terminal fallback is attempted. The separate cleanup
diagnostic above does not require an event-sink failure. All compact values are
runtime-owned ASCII literals. The record shown is the longest legal combination:
**179 UTF-8 bytes including LF**. Thus configuration must accept budgets of 179 bytes or more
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

Each maintenance stream uses a monotonic deadline anchored to successful completion
of its operation. Successful return from ownership acquisition, which includes
initial owner-metadata publication, establishes the heartbeat anchor; completion
of the successful startup health write establishes the health anchor. The first
deadline is that anchor plus the stream's configured interval. Any successful
nonterminal immediate health publication also replaces the health anchor, so a
separate periodic write is unnecessary until a full interval passes without
publication. Terminal entry disables periodic health scheduling.

At a safe boundary, observe shutdown first. Otherwise, service a due heartbeat
before health, then check shutdown and maintenance again before starting an adapter
call. Combine a due health update with an immediate health trigger at that boundary
into one write. After a successful write, set that stream's next deadline to its
monotonic completion time plus its interval; do not advance from an old scheduled
deadline or replay missed periods. For example, with interval 10 and initial anchor
0, a delayed write completing at 35 sets the next deadline to 45. A failed write
does not establish a new anchor or schedule a retry: apply ownership or sink failure
handling. Coincident heartbeat failure prevents normal health publication and
starts terminal reporting instead. Safety suspension disables health scheduling
after its one terminal attempt but preserves heartbeat scheduling by these rules.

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
- Cover each cycle-completion table row after a recoverable failure, in all three
  runtime modes, with empty/nonempty discovery and due/not-due reconciliation.
  Blocked items alone do not fail a cycle. Verify identity, failure reason, health,
  and counter updates; safety suspension never creates a successful cycle.
- After a recoverable failure, check every terminal-reason mapping above. Clean
  shutdown replaces the prior reason with `requested`; grace, threshold, safety,
  and infrastructure cases use their specified reason and precedence. Cover
  safety suspension both with shutdown pending and with shutdown requested later.
  Verify that later ordinary event-write or cleanup failure reapplies precedence
  to the internal reason without rewriting the already-attempted health snapshot;
  safety-reporting failures retain their precedence exception. A previously failed
  health sink is not retried, and failed publication is not claimed as persisted.
- Assert the exact literal for every safety and infrastructure row, including
  gate-call versus decision-validation exceptions, initial metadata failure,
  renewal/lost ownership, release, both ordinary sinks, and other cleanup. Vary
  consumer reason text and exception messages without changing those literals.
  Inject multiple terminal causes to verify priority and first-observed selection,
  including acquisition followed by release failure and release versus other
  cleanup failure; do not classify a single release failure twice.
- With multiple reconciliation batches, check success, failed return, exception,
  skipping, and shutdown during both an intermediate and final batch. Only full
  reconciliation success advances its checkpoint, even if processing failed;
  later reporting failure does not undo it. Verify same-boundary retries,
  collapse to a newer boundary, backward clock movement, and unset state on restart.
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
  Exercise the implementation's documented traversal and retention limits without
  requiring canonical detailed JSON or shared omission-marker text.
- Enumerate every legal compact-record combination and verify the maximum is
  179 bytes including LF. Accept budgets of 179 and 300 bytes, reject 178 before
  startup, and keep both reason/facts JSON values within their own budget.
- Long tick waits still service configured maintenance targets. Slow synchronous
  calls exercise the documented delay behavior; completion snapshots use current
  publication time. Clock adjustments do not extend elapsed-time deadlines.
- Deterministic monotonic-clock checks cover initial acquisition/startup anchors,
  immediate health writes resetting only the health deadline, delayed completion
  scheduling from completion time, and coincident tick/heartbeat/health triggers.
  Verify heartbeat-first service, collapsed periods, shutdown priority, and no
  rescheduling after failed writes or terminal health publication.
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
- Inject ownership-release and other cleanup failures after terminal reporting,
  including requested shutdown and safety suspension/termination. Verify nonzero
  exit and one cleanup stderr record describing the first cleanup failure, with
  no health/event writes after release. Exercise a prior successful fallback,
  prior failed stderr, multiple cleanup failures, and failure of the cleanup
  record itself: at most two stderr attempts, no retry after stderr failure, each
  record within its byte budget. With successful cleanup, emit no cleanup record.

Use deterministic clocks and injected failures for state transitions, plus process
integration checks for signal handling and file ownership. Existing adapter and
capability conformance checks must continue to pass.
