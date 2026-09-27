# Change Audit Report

- verdict: audit_failed
- boundary_preserved: None
- failure_reason: '/opt/homebrew/bin/codex' exec exited 1: 2026-09-26T21:15:59.381847Z ERROR codex_models_manager::cache: failed to load models cache: missing field `base_instructions` at line 140 column 5
2026-09-26T21:16:00.186973Z  WARN codex_models_manager::model_info: Unknown model gpt-6-sol is used. This will use fallback model metadata.
2026-09-26T21:16:00.187025Z  WARN codex_protocol::openai_models: Model personality requested but model_messages is missing, falling back to base instructions. model=gpt-6-sol personality=pragmatic
2026-09-26T21:16:00.225642Z  WARN codex_core_skills::loader: ignoring interface.icon_small: icon path with '..' must resolve under plugin assets/
2026-09-26T21:16:00.225682Z  WARN codex_core_skills::loader: ignoring interface.icon_large: icon path with '..' must resolve under plugin assets/
2026-09-26T21:16:00.239790Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.244755Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.249825Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.254512Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.257416Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.262578Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.266029Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.269531Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.272336Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.274543Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.278026Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.281241Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.284957Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.288313Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.291274Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.294838Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.297645Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.301087Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.304659Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.308512Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.311705Z  WARN codex_rollout::list: state db discrepancy during find_thread_path_by_id_str_in_subdir: falling_back
2026-09-26T21:16:00.317543Z  WARN codex_models_manager::model_info: Unknown model gpt-6-sol is used. This will use fallback model metadata.
OpenAI Codex v0.142.0
--------
workdir: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-001
model: gpt-6-sol
provider: openai
approval: on-request
sandbox: read-only
reasoning effort: medium
reasoning summaries: none
session id: 01a0df93-2f3b-7e72-af11-f947ba0881cc
--------
user
You are the Whetstone reviewer.
Review profile: consistency
Phase: audit_change

Return only a single JSON object. Do not return markdown, explanation, or fenced code.
The top-level object MUST match reviewer_feedback.json and include:
- round_number: 1
- profile: consistency
- reviewer: object with concrete name, version, and model strings
- draft_hash: 117a7531eb2b4d16d1e9de400dfe0be40d06a4de719d76a02a4b5988fa4ffdaa
- feedback: array of feedback items, or [] if no issues are found

Each feedback item MUST represent exactly one issue and include all required schema fields.
Whetstone computes issue_id, issue_fingerprint, and normalized_severity from the feedback semantic fields before persistence.
The reviewer should return schema-shaped placeholder values for issue_id and issue_fingerprint if required by the client.
issue_id placeholders SHOULD match iss_[16 lowercase hex characters], for example iss_0123456789abcdef.
issue_fingerprint placeholders SHOULD be exactly 64 lowercase hex characters.
draft_hash MUST exactly equal the draft_hash value supplied above.
Severity fields MUST use only blocker, major, minor, nit, or null. Do not use high, medium, low, none, n/a, or similar aliases.
When naming an invariant_violated, prefer one controlled invariant_id from the baseline invariant vocabulary below. Use null when no invariant applies.
Each feedback item MUST include exactly these base fields:
- feedback_id
- issue_id
- issue_fingerprint
- issue_type
- affected_sections
- baseline_severity
- authority_impact
- determinism_impact
- rubric_impact
- normalized_severity
- invariant_violated
- claim
- evidence
- recommended_change
- in_scope
- severity_rationale
- oscillation_key

Profile-specific review lens:
Profile focus: terminology_consistency, command_option_consistency, artifact_reference_consistency
Profile guidance: Review internal consistency of terminology, option names, artifacts, section references, lifecycle terms, and source-of-truth statements. Prefer small alignment fixes over expanding the system contract.
Apply baseline invariants for every review, but use this profile lens to decide what to emphasize.

Controlled baseline invariant vocabulary:
- authority_boundary: ownership, precedence, and mutation authority are explicit where behavior can diverge
- deterministic_behavior: required behavior has deterministic inputs, ordering, decisions, and outputs
- state_legality: stateful behavior defines legal states, transitions, terminal states, and invalid-transition handling
- artifact_integrity: required artifacts have producer, consumer, identity, validation, mutation, and persistence semantics
- failure_handling: required failure paths define reject, retry, halt, continue, preserve, report, or escalate behavior
- replay_idempotency: replay, retry, deduplication, and idempotency behavior are explicit where required
- scope_control: review pressure stays inside the configured workflow, rubric, profile, and approved scope contract
- acceptance_testability: completion criteria are observable enough to test implementation readiness
- rubric_alignment: the draft satisfies the active rubric profile and target phase/mode without hidden gaps
- version_lineage: source, draft, dependency, and apply-back identity are hashable and auditable
For audit_change, set oscillation_key to null; this is a bounded reviewer-only audit, not Phase 1 or Phase 2.

Rubric:
(no rubric provided)

Draft:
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

Path: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-001/audit-notes.md
Hash: e98015b16d1330f12f90e3644eb6acea0709c8dcb61863e3933f522184dd458f

# Tickerd Robustness Specification Audit

## Change Intent

Review the accepted, pending-implementation robustness revision authored on
2026-09-26. Determine whether it is coherent, implementable, and appropriately
bounded before code changes begin. This is one reviewer-only `audit-change`
consistency pass, with no Editor, source apply-back, or convergence declaration.

The preceding code review identified six issues: incorrect health after failure
and recovery, work starting after shutdown requests during sleep, recursive writes
through failed sinks, unsafe/unbounded safety diagnostic encoding, unused
maintenance intervals, and lock leakage after failed initial owner publication.
These are context, not a request to audit implementation in this pass.

## Expected Boundary

Tickerd remains a small synchronous, service-agnostic runtime. Adapters retain
domain logic, side-effect policy, persistence, idempotency, and call timeouts.
Review the three changed documents together. The existing v1 descriptor is a
read-only compatibility baseline, not an artifact to rewrite. Current runtime
behavior is deliberately unchanged; do not report missing implementation of an
explicitly pending target as a finding.

Check these specific questions:

1. Are shutdown wakeups, between-call cancellation, cooperative grace, lock
   retention, and supervisor responsibilities jointly achievable and unambiguous?
2. Are maintenance targets, synchronous callback delays, snapshot timestamps, and
   expiring-lease assumptions consistent without implicit concurrent callbacks?
3. Is failure precedence defined when shutdown, adapter failure, ownership loss,
   and event/health/stderr failures overlap, including safety suspension?
4. Can bounded normalization and final-record limits preserve required terminal
   evidence? Are fallback field omissions and required evidence consistent?
5. Is v2 justified by necessary observable changes? Challenge the new 512-byte
   minimum and other scope additions rather than assuming them necessary. Separate
   corrections compatible with v1 from deliberate incompatible requirements.
6. Do the acceptance checks cover each new guarantee and its material failure
   cases, including cleanup, clock changes, real signals, and file contention?

Report concrete contradictions, implementation blockers, ambiguities that affect
behavior, and unnecessary scope. Cite the relevant documents and recommend the
smallest correction. Do not design a new scheduler or expand runtime ownership.

## Specs To Check

- `inputs/specs/runtime-contract.md`: normative target under review.
- `inputs/specs/compatibility.md`: normative compatibility and release treatment.
- `inputs/docs/operations.md`: explanatory adoption guidance; cannot override specs.
- `inputs/contracts/tickerd.runtime-capabilities.v1.json`: frozen reference only.

Each input is a snapshot of the corresponding repository path. `staging.json`
records source paths and hashes; `prepared/audit_brief.md` previews the assembled
audit input. Run against these snapshots, not subsequently edited source files.

## Out Of Scope

- Source edits, code fixes, executable test changes, commits, or capability release.
- Phase 1/2 convergence, automatic rechecks, Editor runs, or automatic apply-back.
- General code review, new domain features, distributed scheduling, or broad polish.
- Treating current v1 descriptors as certification of the pending requirements.

## Execution Boundary and Model

- Client: Codex; model explicitly pinned to `gpt-6-sol` (SOL 6), as requested by the user.
- Reasoning effort: `medium`, as set by the current Whetstone client implementation.
- Profile: `consistency`; one reviewer invocation; timeout: 360 seconds.
- Reviewer sandbox: read-only; web search disabled by Whetstone.
- Stop after the report or infrastructure failure; do not automatically rerun.

## Nested-Client Authorization Scope

The user's instruction authorizes staging this audit. No live client is invoked
by staging. On execution, the permitted review payload is this audit-notes file
and the four input snapshots listed above, assembled into the audit brief with
Whetstone's standard reviewer instructions and output schema. No other Tickerd
files are in the review scope. Output belongs only in this isolated audit root.

When execution is requested, use the necessary execution escalation for nested
Codex session access, as required by Whetstone's operator quickstart. Retain the
reviewer's read-only sandbox; do not first attempt a known-restricted live run.

## Specs To Check

### Spec 1: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-001/inputs/specs/runtime-contract.md

Hash: d6a10bef3934ba0502b9c042f21b3d2d051471101638dcec65fcb8d62efddcc1

```markdown
# Runtime Contract

This file is normative for `tickerd` runtime behavior.

The robustness requirements clarified on 2026-09-26 are accepted implementation
targets for the planned v2 capability, not a claim that version 0.2.0 or its v1
descriptor implements them. Existing explicit v1 guarantees remain the baseline;
the new configuration and lifecycle requirements apply to the planned revision.
See the acceptance checks below and `specs/compatibility.md` for release requirements.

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

For `tickerd.runtime-capabilities.v1`, an oversized individual event record must fail closed before writing a partial or unbounded record. That failure follows the event-sink write failure path and must not recursively emit additional records through the failed sink.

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

Gate-result validation is part of guarded evaluation. A missing or malformed
decision or unsupported action also fails closed as `terminate_nonzero`, with a
runtime-owned diagnostic reason, before any governed adapter operation.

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

Consumer reason text and facts must be normalized before terminal record
construction. Circular, excessively deep, unsupported, or unserializable values
must be replaced by bounded omission markers; normalization must not invoke
arbitrary consumer string conversion. A facts-encoding failure must not change a
valid stop action, prevent cleanup, or suppress the terminal reporting attempt.

`safety_reason_max_bytes` bounds each of the JSON-encoded reason and facts values
in UTF-8, including quotes and escapes. Truncation or omission must be indicated
in the terminal diagnostic. Configuration must reject a budget too small to
encode even an empty JSON value. Normalization must bound traversal and retained
output rather than serialize an unlimited consumer object before measuring it.

`terminal_stderr_max_bytes` bounds the entire UTF-8 fallback record, including its
newline, identifiers, reasons, and reporting failures. It must be at least 512
bytes. If the detailed record does not fit, emit a compact valid JSON record with
the event, outcome, `DOWN` state, false readiness, bounded reporting-failure codes,
and a truncation indicator. Identifiers and consumer details may be truncated or
omitted in this fallback. Recheck the final byte count before writing; never slice
serialized JSON into invalid JSON or exceed the budget to retain optional fields.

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
the runner performs bounded terminal reporting and cleanup and exits nonzero with
reason `shutdown_grace_exceeded`. Otherwise normal requested shutdown exits zero,
unless an independent terminal failure occurs.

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
- Ordinary sink failures at startup, cycle execution, and shutdown exit nonzero,
  do not retry the failed sink, and still attempt independent cleanup. Secondary
  reporting failures remain bounded.
- Invalid gate decisions fail closed; circular/deep facts and oversized reasons
  preserve valid stop outcomes and yield bounded evidence. Final stderr bytes,
  including multibyte text, escapes, and the newline, never exceed the budget.
- Long tick waits still service configured maintenance targets. Slow synchronous
  calls exercise the documented delay behavior; completion snapshots use current
  publication time. Clock adjustments do not extend elapsed-time deadlines.
- Safety suspension without a test cycle limit retains ownership and refreshes
  its heartbeat without repeated health/event writes until shutdown; renewal
  failure terminates nonzero.
- Real file-lock contention preserves singleton ownership, and failure of initial
  owner publication releases the lock even while its exception traceback is held.
  Cleanup failures do not skip signal-handler restoration.

Use deterministic clocks and injected failures for state transitions, plus process
integration checks for signal handling and file ownership. Existing adapter and
capability conformance checks must continue to pass.
```

### Spec 2: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-001/inputs/specs/compatibility.md

Hash: 6400c2c88950913334d4c676fb7241a0cc7a2278634e3a96d75233ccf4c8151e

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
| Reject stderr budgets below 512 bytes and reason budgets too small for JSON | Tighten previously accepted configuration; incompatible validation change. |
| Define ordinary sink failures as immediately terminal | Make infrastructure failure policy explicit; consumers must not rely on adapter retry thresholds for sink recovery. |
| Interrupt waiting, stop between adapter calls, and define cooperative shutdown grace | Establish observable partial-cycle and shutdown behavior that requires consumer migration checks. |
| Activate maintenance intervals and use publication-time health timestamps | Establish write frequency and freshness semantics; preserve serialized callbacks and document synchronous-call limits. |

Ship the combined revision under the new capability identity
`tickerd.runtime-capabilities.v2`. This identity is reserved by this specification;
it is not yet exposed or accepted by the Python API. Corrective subsets may be
released under v1 only if they preserve v1's accepted configurations and public
semantics. Do not relabel the existing v1 descriptor or silently add these new
requirements to its machine-readable claims.

Before advertising v2, implementation work must:

- Add matching root and packaged v2 descriptors with explicit shutdown,
  maintenance, sink-failure, and reporting-budget claims.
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
```

### Spec 3: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-001/inputs/docs/operations.md

Hash: 744576f2e5bc44375f1261d714dcedc1719f6d48c214a1c67040d51464355f47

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
- Heartbeat and health intervals will be serviced independently of tick waiting,
  with no new concurrent callback requirement. Long synchronous calls can still
  delay maintenance. Choose callback timeouts and expiry margins together; a
  stalled call cannot be made safe for an expiring lease by a short heartbeat
  setting alone. In 0.2.0 these two interval settings are not honored.
- Completed-cycle health uses publication time. Snapshot freshness indicates
  recent reporting, not recent successful work; inspect the last successful cycle
  and failure state for work health.
- Terminal stderr budgets must be at least 512 bytes in the revision. Oversized
  or invalid consumer details are omitted safely and the complete fallback stays
  within the configured limit. Safety suspension retains ownership and avoids
  repeated health/event writes even if its terminal reporting fails.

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

### Spec 4: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-001/inputs/contracts/tickerd.runtime-capabilities.v1.json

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

2026-09-26T21:16:00.326163Z  WARN codex_models_manager::model_info: Unknown model gpt-6-sol is used. This will use fallback model metadata.
warning: Model metadata for `gpt-6-sol` not found. Defaulting to fallback metadata; this can degrade performance and cause issues.
2026-09-26T21:16:00.466353Z  WARN codex_core_plugins::manifest: ignoring interface.defaultPrompt[0]: prompt must be at most 128 characters path=/Users/cwattles/.codex/.tmp/plugins/plugins/ngs-analysis/.codex-plugin/plugin.json
2026-09-26T21:16:00.468281Z  WARN codex_core_plugins::manifest: ignoring interface.defaultPrompt[0]: prompt must be at most 128 characters path=/Users/cwattles/.codex/.tmp/plugins/plugins/ngs-analysis/.codex-plugin/plugin.json
2026-09-26T21:16:00.723284Z  WARN codex_core_plugins::manifest: ignoring interface.defaultPrompt[0]: prompt must be at most 128 characters path=/Users/cwattles/.codex/.tmp/plugins/plugins/ngs-analysis/.codex-plugin/plugin.json
2026-09-26T21:16:01.466213Z  WARN codex_core::session_startup_prewarm: startup websocket prewarm setup failed: {"type":"error","status":400,"error":{"type":"invalid_request_error","message":"The 'gpt-6-sol' model is not supported when using Codex with a ChatGPT account."}}
2026-09-26T21:16:01.501341Z  WARN codex_core_plugins::manifest: ignoring interface.defaultPrompt[0]: prompt must be at most 128 characters path=/Users/cwattles/.codex/.tmp/plugins/plugins/ngs-analysis/.codex-plugin/plugin.json
ERROR: {"type":"error","status":400,"error":{"type":"invalid_request_error","message":"The 'gpt-6-sol' model is not supported when using Codex with a ChatGPT account."}}
ERROR: {"type":"error","status":400,"error":{"type":"invalid_request_error","message":"The 'gpt-6-sol' model is not supported when using Codex with a ChatGPT account."}}
- recommended_next_action: fix_audit_setup
- source_feedback_path: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-001/change_audit/change_audit_feedback.json

## In-Scope Feedback Counts

- blocker: 0
- major: 0
- minor: 0
- nit: 0

## In-Scope Findings

No in-scope findings.
