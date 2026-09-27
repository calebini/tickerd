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

Path: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-006-shutdown-recheck/audit-notes.md
Hash: 2c0a19c4dd5574f585483df9d976d0ae9877a09ec49e6b98ab9737e9201db2b6

# Tickerd Shutdown Fallback Clarification Re-Audit

## Change Intent

Run one bounded reviewer-only SOL 5.6 consistency pass on the current spec after
the latest shutdown-fallback clarification. The prior re-audit reported one major
finding: compact stderr had no truthful outcome for timely requested shutdown.
The latest patch states that an ordinary sink failure changes shutdown to nonzero
termination before fallback evidence is constructed, and adds an acceptance case.

Independently determine whether that clarification resolves the finding without
introducing a contradiction. Do not assume it succeeds or that a new enum value
is required. This is a spec audit, not a convergence run or implementation review.

## Expected Boundary

Review the current runtime and compatibility specs and their corresponding
operations guidance. The v1 capability descriptor is an unchanged baseline.
The v2 target remains pending implementation. Tickerd remains synchronous and
service-agnostic; adapter domain logic and callback timeouts remain consumer-owned.

The only source changes since re-audit 005 are in Runtime Contract / Terminal
Reporting Order and Robustness Acceptance Checks. The intended behavior is:

- Reapply failure precedence after each reporting failure and before subsequent
  evidence is constructed.
- An ordinary event-sink failure during requested shutdown causes nonzero exit,
  so fallback uses `runtime_stop` / `terminate_nonzero`.
- Successful ordinary shutdown with written event evidence has no stderr fallback.
- Safety-stop reporting preserves its selected action and existing special rules.
- No new compact outcome is added; the derived maximum remains 179 bytes with LF.

## Audit Questions

1. Is the reachable requested-shutdown fallback path now defined consistently
   across ordinary sink failures, terminal reporting order, and shutdown precedence?
2. Are health-success/event-failure, health-failure/event-success, both-failed, and
   both-successful shutdown cases coherent without retries or false zero outcomes?
3. Do safety-stop reporting failures, pending shutdown, and ownership cleanup
   retain their existing semantics without inheriting ordinary sink escalation?
4. Does the unchanged compact encoding cover all reachable fallback outcomes and
   still support the derived 179-byte bound?
5. Does the added acceptance case test the clarified behavior, with no conflict
   with the existing bounded-reporting and lifecycle acceptance checks?

Report only unresolved issues or new contradictions within this boundary, with
concrete citations and the smallest correction. Do not reopen unrelated settled
scope, add architecture, or report missing implementation of pending requirements.

## Specs To Check

- `inputs/specs/runtime-contract.md`: current patched normative runtime target.
- `inputs/specs/compatibility.md`: normative compatibility and future v2 authority.
- `inputs/docs/operations.md`: explanatory pending-revision guidance.
- `inputs/contracts/tickerd.runtime-capabilities.v1.json`: frozen baseline only.

These are fresh snapshots; `staging.json` binds the source paths and hashes.
Review only this packet, not other audit runs or repository files.

## Out Of Scope

Source edits, runtime fixes, executable tests, commits, releases, Editor runs,
automatic retries, source apply-back, full convergence, and unrelated polish.

## Execution and Payload Scope

The user requested this further SOL 5.6 re-audit after authorizing the clarification
patch. Prior turns explicitly approved transmission of the same named spec files
and audit notes to OpenAI Codex. This request uses the latest frozen versions and
this new notes file. These four snapshots and notes, assembled with Whetstone's
standard reviewer instructions and output schema, are the entire review payload.

- Model `gpt-5.6-sol`, medium reasoning, `consistency` profile.
- One `audit-change` reviewer pass; timeout 360 seconds.
- Bundled Codex CLI 0.158.0-alpha.2.1 at
  `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`.
- Read-only reviewer sandbox; web search disabled by Whetstone.
- Required execution escalation for nested-client session access.
- Stop after the report or infrastructure failure; no automatic editing or rerun.

## Specs To Check

### Spec 1: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-006-shutdown-recheck/inputs/specs/runtime-contract.md

Hash: 71237f29c70dcec8c567ff3354f16b98f82e9cf92e99027d8aca4b5967d37731

```markdown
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
```

### Spec 2: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-006-shutdown-recheck/inputs/specs/compatibility.md

Hash: 33a5805de259f186633a0fd50a213bd77435d93898de958d374450bdc844601e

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

## Robustness Revision (Accepted, Pending Implementation)

The 2026-09-26 additions to `specs/runtime-contract.md` define the next runtime
target. Version 0.2.0 and the installed v1 descriptor do not attest that these
additions are implemented. Documentation must preserve this distinction until
the acceptance checks pass.

The compatibility classification is:

| Change | Compatibility treatment |
| --- | --- |
| Restore health after recovery; degrade health on adapter exceptions | Correct existing health behavior; retain first-success and readiness semantics. |
| Avoid writing again through a failed event sink; clean up partial lock acquisition | Enforce existing failure-propagation and ownership guarantees. |
| Normalize terminal facts and enforce the final encoded stderr limit | Enforce bounded terminal evidence; do not change a valid safety-stop action. |
| Validate stderr budgets against the mandatory 179-byte compact record and reason budgets against a two-byte empty string/object | Reject only budgets unable to guarantee the specified JSON evidence; preserve viable sub-512-byte budgets. This still tightens previously accepted positive-only configuration. |
| Define ordinary sink failures as immediately terminal | Make infrastructure failure policy explicit; consumers must not rely on adapter retry thresholds for sink recovery. |
| Interrupt waiting, stop between adapter calls, and define cooperative shutdown grace | Establish observable partial-cycle and shutdown behavior that requires consumer migration checks. |
| Activate maintenance intervals and use publication-time health timestamps | Establish write frequency and freshness semantics; preserve serialized callbacks and document synchronous-call limits. |

Ship the combined revision under the new capability identity
`tickerd.runtime-capabilities.v2`. This identity is reserved by this specification;
it is not yet exposed or accepted by the Python API. Corrective subsets may be
released under v1 only if they preserve v1's accepted configurations and public
semantics. Do not relabel the existing v1 descriptor or silently add these new
requirements to its machine-readable claims.

V2 is the authority for its own implementation. Its future root descriptor at
`contracts/tickerd.runtime-capabilities.v2.json` and matching packaged copy must
explicitly include these inherited v1 guarantees:

- Event-summary filtering and bounded durable storage, including positive
  retention limits, deterministic rotation, and fail-closed oversized records.
- Runtime-mode semantics, cycle identity, tick cadence without burst catch-up,
  and collapsed reconciliation cadence.
- Startup/first-success readiness and health, consecutive adapter-failure
  thresholds, singleton acquisition, ownership maintenance, and cleanup.
- The default-allow safety gate, three safety outcomes, failed evaluation closing
  to nonzero termination, and the exact exhaustive governed-operation tokens:
  `list_work_items`, `reconcile`, `process_work_item`, `processor_invocation`,
  `external_side_effect_permission`.
- At most one health attempt, one event attempt, and one stderr fallback during
  safety reporting, with no recursive failure emission or per-tick idle evidence
  during safety suspension.

The v2 descriptor must additionally state the revised health recovery, reporting
order/encoding, shutdown precedence, ordinary infrastructure-failure policy, and
maintenance timing rules. It must not delegate its token authority or certification
to the frozen v1 descriptor. Inheritance of individual guarantees does not make
the complete capability identities interchangeable. The combined v2 decision
covers configuration validation, partial-cycle shutdown, and explicit failure and
maintenance semantics; it does not depend on the discarded 512-byte cutoff.

Before advertising v2, implementation work must:

- Add matching root and packaged v2 descriptors with the inherited guarantees
  and revised claims above; verify their operation vocabulary against frozen v1.
- Update the public capability API and contract tests together. Exact matching
  must never treat v1 and v2 as interchangeable; exposing v1 alongside v2 requires
  a separately supported behavior path that still meets the v1 contract.
- Pass the robustness acceptance checks and adapter conformance tests, including
  configuration migration, partial-cycle handling, and callback latency limits.
- Document the minimum reporting budgets, cooperative grace semantics, changed
  maintenance write frequency, and immediate ordinary sink-failure termination.

This specification-only revision leaves the installed capability identity,
machine-readable descriptors, Python protocols, and executable behavior unchanged.

## Compatibility Tests

Compatibility requires executable tests proving:

- the exact capability identity and descriptor are public and deterministic
- the descriptor claims match implemented behavior
- unsupported or incompatible capability identities do not pass exact-match checks
- the no-gate default preserves existing adapter conformance
- a v2 release names its own root and packaged descriptor as authority, reproduces
  the inherited operation tokens and guarantees, and separately tests the revised
  claims; passing v2 checks must not silently satisfy a v1 exact-match request
```

### Spec 3: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-006-shutdown-recheck/inputs/docs/operations.md

Hash: d1a33b41333fd18bdd1457651f63f57748874596f24d3be2cbe29f9e3b917b32

```markdown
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
- Completed-cycle health uses publication time. Snapshot freshness indicates
  recent reporting, not recent successful work; inspect the last successful cycle
  and failure state for work health.
- Terminal reporting attempts health first, then constructs the event with any
  health-write failure, and falls back to stderr only when event evidence cannot
  be written. Failed sinks are not retried. Stderr failure ends reporting only;
  safety suspension retains ownership and maintains its heartbeat until shutdown
  or ownership failure.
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
```

### Spec 4: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-006-shutdown-recheck/inputs/contracts/tickerd.runtime-capabilities.v1.json

Hash: 215f9aa6b54e6c0e6186796a55d78e1c5a270adc9b3ccefb433df5a3bb87b58b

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
      "summary": "A consumer-supplied safety gate is evaluated before list_work_items, reconcile, process_work_item, processor_invocation, or external_side_effect_permission; allow continues, suspend stops further cycles, terminate_nonzero exits nonzero, and gate exceptions fail closed."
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
