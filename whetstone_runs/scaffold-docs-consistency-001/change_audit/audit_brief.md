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

Path: audit-notes.md
Hash: a65b4c0ed369fae8154b355060848072e226b56ddc6818d306a4b193de2c32b4

# Change Intent

Review Tickerd's manual adoption of the Cortext component documentation
conventions for internal consistency. The release baseline is v0.3.0 at
5ea1e3d36bfedfc21f38f6ec58d742367a12c6f0. Audit the pending documentation
snapshots, not the historical release versions of those documents.

# Expected Boundary

README is navigation; AGENTS and repo-standard give working guidance; HLD
summarizes the design and links detailed authorities; work-tracking explains
the workflow; the implementation plan owns current delivery and records
evidence; the roadmap owns unselected future work; the decision record
describes the scope of manual adoption. Existing runtime and compatibility
specs remain normative. No runtime, public API, package layout, packaging,
test, or release changes are intended. Documentation adoption is not a new
runtime design approval, release qualification, or template regeneration.

Check contradictions across all eight candidate docs and their supporting
references, particularly responsibility and lifecycle descriptions, work
tracking and approval authority, what was implemented/released versus still
planned, and claims about the scope and outcome of past validation. Report
only actionable discrepancies. Cite both source locations for contradictions
and provide a narrow correction direction. Severity should reflect user
impact, not template file-count or style preferences.

# Specs To Check

Candidate docs (the first eight snapshots): README, AGENTS, HLD, repository
standard, scaffold adoption decision, work-tracking guide, implementation
plan, and roadmap. The five further snapshots (overview, runtime contract,
compatibility spec, conformance guide, and final focused spec assessment)
are reference-only. The README change added only Project Guide navigation.

Recorded evidence for interpreting links in the plan:
- The release tag peels to 5ea1e3d36bfedfc21f38f6ec58d742367a12c6f0.
- The initial v2 implementation was 782459d. Corrective commit 5ea1e3d
  records 100 tests and 77 subtests passing; Ruff and whitespace passed.
- The bounded independent corrective recheck, summarized in the v0.3.0
  release notes, reported no actionable in-scope findings, 72 unittest
  tests, 7 focused tests and 12 supplemental cases passing, on macOS.
  It excluded deployment-specific successor-health writes after ownership
  loss and shared rotating logs. The release notes list clean Linux
  validation as a follow-up. The categories of test runs can overlap.
- The earlier focused spec audit reviewed 1149d0ba and was limited to the
  terminal-reason change. It is not evidence that the final runtime or
  the new scaffold documentation was audited.
- The template reference is its committed Python profile plus common base
  at e90533340e07efa6d15713e7cd63eb2d72eb1a72. It uses README for orientation,
  AGENTS for working guidance, HLD for design navigation, a single plan for
  current delivery, roadmap for future work, and ADRs for decisions. It
  describes deliberate adoption by existing repositories and uses the
  generation manifest for newly generated snapshots.
- Local links in the eight candidate docs, including Markdown heading
  anchors, were verified before this audit. Links to files absent from
  this packet are not evidence of broken repo links.

# Out Of Scope

Runtime implementation or comprehensive spec re-audit, repository layout
redesign, remote link browsing, reopening settled compatibility decisions,
test or deployment execution, source edits, Editor or convergence runs.

## Specs To Check

### Spec 1: inputs/README.md

Hash: 4a660a68f32ef92956d66a4705e6c80646e7d0e1e46e4ce1ae7923503a23e636

```markdown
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
```

### Spec 2: inputs/AGENTS.md

Hash: a4c77ac8e0619dd3cb2c4a95c2767a068f5cc36d90d86b02ac4b2458b297eac2

```markdown
# Tickerd Repository Guidance

- Start with the [README](README.md) and [high-level design](specs/HLD.md). Follow the [component standard](specs/repo-standard.md) for repo boundaries.
- Put runtime promises in the [runtime contract](specs/runtime-contract.md), cross-repo adoption promises in the [compatibility spec](specs/compatibility.md), machine-readable agreements in [contracts](contracts/), and operator and adapter guidance in [docs](docs/).
- Keep service-specific work, persistence, dispatch, and provider logic in consumer adapters. The kernel depends on protocols and generic types. Keep orchestration and concrete I/O at the package boundaries.
- When changing public compatibility, review the spec, root and packaged descriptors, [contract tests](tests/contract/), migration guidance, and release notes together. Keep the two copies of a live descriptor byte-identical and preserve frozen historical descriptors.
- Record selected work and validation in the [implementation plan](docs/implementation-plan.md). Use the [roadmap](docs/roadmap.md) for future work and [decision records](specs/decisions/) for significant choices. Follow the [work-tracking guide](docs/work-tracking.md) for evidence and handoffs.

## Checks

For docs changes, check edited links and run `git diff --check`. For runtime or
contract changes, run `python -m pytest` or the dependency-free command below,
and `ruff check src tests` when Ruff is available. Use the
[conformance coverage map](docs/conformance.md#runtime-v2-acceptance-coverage) to
choose focused checks and record limitations.

```sh
PYTHONPATH=src python -m unittest discover -s tests -q
```
```

### Spec 3: inputs/specs/HLD.md

Hash: fa76da03f96226cedfa91c3cb8e02e86bb9322f2afffffe4ad6116960f4ca60b

```markdown
# Tickerd High-Level Design

Tickerd is a reusable Python daemon kernel for Cortext services such as Kinflow
and Foreman. Each consuming service runs its own process and supplies its adapter
and configuration. Tickerd owns cadence, cycle execution, health, event reporting,
ownership, and shutdown. Consumers own work eligibility and meaning, persistence,
provider calls, side effects, and service-specific safety policy. See the
[component overview](overview.md) for scope and non-goals.

## Architecture and state

| Boundary | Responsibility |
| --- | --- |
| [Consumer protocols](../src/tickerd/protocols/__init__.py) | Define mode, discovery, processing, reconciliation, safety gate, ownership, and reporting interfaces. |
| [Runtime kernel](../src/tickerd/kernel.py) | Runs a cycle through the consumer protocols and maintains cycle identity, health state, and the reconciliation checkpoint. It depends on abstractions and generic types. |
| [Foreground runner](../src/tickerd/runner.py) | Composes the kernel, clock, lease, and sinks. It schedules work and maintenance, evaluates the safety gate, handles signals, and coordinates terminal reporting and cleanup. |
| [Operations backends](../docs/operations.md) | Publish health and events and provide singleton ownership. Consumers can supply their own implementations. |

Cycle counters, the last successful cycle identity, and the reconciliation
checkpoint are run-local. Owner metadata, health snapshots, and events are
published through their respective backends. Consumer adapters own durable
business state and must account for repeated or partially completed work.

## Runtime flow

The runner acquires ownership and publishes startup health. At each eligible
tick, it evaluates the safety gate before calling the adapter. An allowed cycle
reads the runtime mode, discovers bounded work, handles items according to the
mode, and runs due reconciliation. Completion publication updates health and
provides cycle evidence. Health and heartbeat maintenance have their own
deadlines and run between synchronous calls and during waits.

Shutdown wakes waiting and stops new adapter calls after observation. A current
call can finish before terminal reporting and cleanup. The process supervisor
supplies any hard stop. The [runtime contract](runtime-contract.md) defines the
cadence, mode, lifecycle, precedence, reporting limits, and ownership guarantees.

## Compatibility and acceptance

- The [compatibility spec](compatibility.md) defines consumer promises and the [v2 capability descriptor](../contracts/tickerd.runtime-capabilities.v2.json) defines the machine-readable agreement. See the [migration guide](../docs/migration-v2.md) for upgrade instructions.
- The [runtime acceptance requirements](runtime-contract.md#robustness-acceptance-checks) and [compatibility tests](compatibility.md#compatibility-tests) define what to verify. The [conformance guide](../docs/conformance.md#runtime-v2-acceptance-coverage) maps requirements to tests.
- The [implementation plan](../docs/implementation-plan.md) records which revisions were reviewed and tested. The [scaffold adoption decision](decisions/0001-adopt-cortext-component-scaffold.md) records the scope of the repository changes.
```

### Spec 4: inputs/specs/repo-standard.md

Hash: 2351f43ec7a4bb761effd5a5436bdf274a17af11667e3a431e2a3ba7841d27c3

```markdown
# Tickerd Component Repository Standard

Tickerd adopts the Cortext Python component conventions incrementally. The
[adoption decision](decisions/0001-adopt-cortext-component-scaffold.md) records
the template baseline and scope.

| Location | Responsibility |
| --- | --- |
| [README](../README.md) and [agent guidance](../AGENTS.md) | Orient contributors and identify repository checks. |
| [HLD](HLD.md) and supporting specs | Define the design and link each detailed behavioral promise to its authority. |
| [Contracts](../contracts/) | Hold versioned, machine-readable interoperability agreements. |
| [Docs](../docs/) | Explain adoption, operation, and project workflow. |
| [Source](../src/tickerd/) and [protocols](../src/tickerd/protocols/) | Implement Tickerd and expose the typed adapter interfaces. |
| [Tests](../tests/), [contract tests](../tests/contract/), and [examples](../examples/) | Verify behavior and compatibility, and demonstrate consumer wiring. |
| [Audit records](../whetstone_runs/) | Preserve the inputs, reports, and limits of past reviews. |

## Dependency boundaries

Keep the kernel independent of concrete storage, filesystem, network, and provider
adapters. The foreground runner composes runtime components, while concrete
backends own I/O. Preserve existing public import paths. Use named modules for
real responsibilities and introduce new directories when they improve those
boundaries.

## Interoperability

Maintain public compatibility in the [compatibility spec](compatibility.md),
relevant [contracts](../contracts/), and [contract tests](../tests/contract/).
Update migration guidance and release notes when consumer behavior changes.
The [work-tracking guide](../docs/work-tracking.md) defines where design decisions,
execution status, and verification evidence belong.
```

### Spec 5: inputs/specs/decisions/0001-adopt-cortext-component-scaffold.md

Hash: 87bbe435e1427ddea2852c8e35cb81a5fe15aa8f4a1192b174d8df66519e8888

```markdown
# 0001 Adopt Cortext Component Documentation

Accepted on 2026-12-08 for the documentation scope requested by the maintainer.

## Context

Tickerd already separates runtime promises, capability descriptors, operational
guidance, and executable tests. The Cortext Python component scaffold adds a
common design entry point, repository guidance, and work-tracking conventions.

## Decision

Adopt those documentation conventions using the committed
[Cortext component profile](https://github.com/calebini/cortext-repo-templates/tree/e90533340e07efa6d15713e7cd63eb2d72eb1a72/profiles/component)
and [shared base](https://github.com/calebini/cortext-repo-templates/tree/e90533340e07efa6d15713e7cd63eb2d72eb1a72/base)
as references. Tickerd keeps its existing package and test layout, and the
[HLD](../HLD.md) links the established runtime and compatibility authorities.

## Consequences

Contributors can find design, tests, audit evidence, and delivery status through
the README. The [implementation plan](../../docs/implementation-plan.md) records
adoption and release evidence. This record identifies a manual adoption of the
conventions and leaves template generation provenance unspecified.
```

### Spec 6: inputs/docs/work-tracking.md

Hash: 5fcd0593d3fe91bc647ea08a32608ef7c4b4e18ceff8488b6e852f2936807834

```markdown
# Tickerd Work Tracking

The [README](../README.md) is the entry point for contributors. The
[HLD](../specs/HLD.md) explains the design and links to the specs and contracts
that own detailed promises. [AGENTS.md](../AGENTS.md) gives working instructions
and points to the [repository standard](../specs/repo-standard.md).

## Plan, roadmap, and decisions

- Use the [implementation plan](implementation-plan.md) for selected work, ordered steps, progress, blockers, and completion evidence. Record the outcome, scope, acceptance references, decisions that need input, and next action.
- Use the [roadmap](roadmap.md) for prospective work and its intended outcomes. When an item is selected, link it to the implementation plan and track delivery there.
- Use [decision records](../specs/decisions/) for meaningful choices, including the context, rationale, and consequences. Link them from the HLD or plan as appropriate.
- Keep any handoff in the plan or link a short companion while it is active. Move lasting decisions and evidence into their durable records before retiring the handoff. Keep retained audit evidence in [whetstone_runs](../whetstone_runs/).

## Review and validation

For design changes, record the exact revision reviewed, the review scope and
disposition, and any explicit approval before implementing the affected design.
Use a commit and paths or retained snapshots to identify the reviewed material.
Track design review, implementation authorization, and release authorization
separately where each applies.

Link the relevant spec requirement or contract claim to a check, the revision
tested, the outcome, and remaining limits. Distinguish planned checks from
completed results and runtime conformance from validation in a consumer's
deployment. The [conformance guide](conformance.md#runtime-v2-acceptance-coverage)
maps runtime requirements to executable checks. The implementation plan records
which checks were performed and where their results are available.
```

### Spec 7: inputs/docs/implementation-plan.md

Hash: 189c728514e5213cffde121f7e5ed6d8edf3e2a4d1d38f8e3fbb23c124648954

```markdown
# Tickerd Implementation Plan

The [HLD](../specs/HLD.md) links the design authorities. The
[work-tracking guide](work-tracking.md) describes how to maintain this plan.

## Scaffold adoption

The 2026-12-08 scaffold adoption adds repo guidance, an HLD, and delivery
tracking. The [adoption decision](../specs/decisions/0001-adopt-cortext-component-scaffold.md)
records the committed template reference and the scope requested by the
maintainer. Local links and heading anchors resolved, whitespace checks passed,
and the diff was confined to the requested documentation and README navigation.

The runtime baseline is the tagged v0.3.0 release below. The next qualification
item available for selection is [clean Linux validation](roadmap.md).

## Delivery history

On 2026-09-29, Tickerd v0.3.0 was tagged at
`5ea1e3d36bfedfc21f38f6ec58d742367a12c6f0` and published as a GitHub source
release. The [release notes](https://github.com/calebini/tickerd/releases/tag/v0.3.0)
record the runtime changes, migration requirements, and validation limits.

- Design review covered the runtime and compatibility spec snapshots at `1149d0ba400c35f698d06f368767405a2054a830`. The [diagnostic sweep assessment](../whetstone_runs/robustness-diagnostic-sweep-001/assessment.md) documents earlier findings and the [final focused assessment](../whetstone_runs/robustness-spec-audit-009-canonical-reasons-recheck/assessment.md) records zero findings within its canonical terminal-reason scope.
- [Implementation commit `782459d`](https://github.com/calebini/tickerd/commit/782459d2fda757938d92815d67ed43d3d2fbfee9) delivered v2. After independent code review, [corrective commit `5ea1e3d`](https://github.com/calebini/tickerd/commit/5ea1e3d36bfedfc21f38f6ec58d742367a12c6f0) addressed completion evidence, stderr fields, malformed identifiers, and mismatched sinks.

## Release validation

The [conformance coverage map](conformance.md#runtime-v2-acceptance-coverage)
links requirements to executable checks. The results below distinguish the
pre-implementation review from checks of the released code.

| Requirement or scope | Performed evidence | Limits |
| --- | --- | --- |
| [Terminal reason mapping](../specs/runtime-contract.md#health-and-readiness) and [reporting order](../specs/runtime-contract.md#terminal-reporting-order) at `1149d0ba` | [Focused spec assessment](../whetstone_runs/robustness-spec-audit-009-canonical-reasons-recheck/assessment.md) and [snapshot verification](../whetstone_runs/robustness-spec-audit-009-canonical-reasons-recheck/completion-verification.json). | Bounded review of the pre-implementation spec revision. |
| [Runtime acceptance checks](../specs/runtime-contract.md#robustness-acceptance-checks) and [capability compatibility](../specs/compatibility.md#compatibility-tests) at `5ea1e3d` | [Corrective commit](https://github.com/calebini/tickerd/commit/5ea1e3d36bfedfc21f38f6ec58d742367a12c6f0) records 100 pytest tests and 77 subtests passing, along with lint and whitespace checks. Coverage includes [runtime regressions](../tests/test_robustness.py) and [v2 contract tests](../tests/contract/test_capabilities_v2.py). | Local macOS validation. Clean Linux validation remains a roadmap item. |
| Four corrective changes at `5ea1e3d` | The [release notes](https://github.com/calebini/tickerd/releases/tag/v0.3.0) record a bounded independent recheck with zero actionable findings in scope, plus 72 unittest tests, 7 focused tests, and 12 supplemental cases passing. | The recheck excluded successor-health writes after ownership loss and shared-log rotation among competing processes. |

Consumer deployment evidence and outstanding qualification work belong in this
plan when selected from the [roadmap](roadmap.md).
```

### Spec 8: inputs/docs/roadmap.md

Hash: c126bfdcaf553d847adfdc0ced42b8520ff7707c6e6169ea1a236992c002453e

```markdown
# Tickerd Roadmap

These are deployment follow-ups recorded for v0.3.0. Use the
[implementation plan](implementation-plan.md) to track any item selected for work.

- **Clean Linux validation.** Build and install the wheel from the v0.3.0 source
  revision in a fresh environment. Check the declared minimum Python 3.11 and
  the target deployment version. Exercise real signal handling, file locks, and
  file-backed health and event sinks. Record the checked revision, environment,
  and results in the implementation plan.
- **Ownership and event retention in the deployment.** Check the target
  ownership backend and file paths for two observations from the independent
  review. A runner that loses its lease may still attempt terminal health
  publication, and a process that fails to acquire ownership may still emit a
  terminal event. Assess whether either path shares a health file or rotating
  event log with a live owner in the intended topology.
```

### Spec 9: inputs/specs/overview.md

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

### Spec 10: inputs/specs/runtime-contract.md

Hash: 7949883d7321fa5d764b30db17825774c67985c2f314339aa2084a8f55a29e82

```markdown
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
```

### Spec 11: inputs/specs/compatibility.md

Hash: 2705853d0cfaab939f532e4006370fe7e857d9fae9b42c74a637cb4d160eb975

```markdown
# Compatibility Contract

This file is normative for cross-repository Tickerd adoption promises.

## Capability Identity

Tickerd exposes runtime capabilities through stable, case-sensitive capability identifiers.

The installed capability identity for version 0.3.0 is:

```text
tickerd.runtime-capabilities.v2
```

Consumers must exact-match capability identifiers. A compatible implementation may expose additional metadata, but it must not reinterpret an existing capability identity. Any incompatible semantic change requires a new capability identity.

## Machine-Readable Authority

The machine-readable contract for `tickerd.runtime-capabilities.v2` is:

```text
contracts/tickerd.runtime-capabilities.v2.json
```

The public Python API must expose the same capability identity and descriptor content in deterministic order so consumers can compare the installed package against their required capability.

## Capability Scope

The v2 foreground runner and kernel must use the same event-sink instance.
Mismatched sinks are rejected before signal installation, ownership acquisition,
or sink writes; they must not be silently rerouted. This gives the shared event
stream one failure/attempt budget. Consumers requiring fan-out supply one shared
sink wrapper and own its downstream delivery semantics.

`tickerd.runtime-capabilities.v2` covers Tickerd-owned runtime behavior only:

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

## Robustness Revision (Implemented in 0.3.0)

The September 2026 additions to `specs/runtime-contract.md` define the v2 runtime
contract implemented in version 0.3.0. The frozen v1 descriptor describes the
0.2.0 baseline; it does not attest these revised guarantees. Implementation and
acceptance tests are present locally; publishing and consumer deployment are
separate release operations.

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
| Define cycle completion, reconciliation checkpoints, and maintenance anchors | Make the planned v2 state transitions and scheduling testable; do not add durable checkpoint storage or concurrent callbacks. |
| Report exit-changing cleanup failures through bounded process-local stderr | Add one cleanup-only diagnostic allowance without retrying failed sinks or writing shared health/event surfaces after release. |

The combined revision exposes only `tickerd.runtime-capabilities.v2` through the
Python API. V1 requests are rejected; the frozen root and packaged v1 descriptors
remain historical artifacts, not a supported v1 runtime path. Corrective subsets may be
released under v1 only if they preserve v1's accepted configurations and public
semantics. Do not relabel the existing v1 descriptor or silently add these new
requirements to its machine-readable claims.

V2 is the authority for its own implementation. Its root descriptor at
`contracts/tickerd.runtime-capabilities.v2.json` and matching packaged copy must
explicitly include these existing runtime guarantees:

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

Cycle identity is an existing normative prose guarantee in the runtime contract,
not a claim enumerated in the frozen v1 descriptor. Carry it forward and make it
explicit in v2; do not describe it as newly introduced behavior or retrospectively
add it to v1's machine-readable claims. The other existing claim families listed
above are enumerated by the frozen descriptor. A retained v1 path must still
preserve its existing prose identity rules as well as its advertised claims.

The v2 descriptor must additionally state the revised health recovery, reporting
order/encoding, shutdown precedence, ordinary infrastructure-failure policy, and
maintenance timing rules. It must not delegate its token authority or certification
to the frozen v1 descriptor. Inheritance of individual guarantees does not make
the complete capability identities interchangeable. The combined v2 decision
covers configuration validation, partial-cycle shutdown, and explicit failure and
maintenance semantics; it does not depend on the discarded 512-byte cutoff.

### V2 Descriptor Definition

Use the existing `tickerd.capability-descriptor.v1` document schema for the
v2 capability; a capability revision does not itself change the descriptor format.
Retain the frozen descriptor's top-level structure, public Python API metadata,
case-sensitive matching flag, incompatible-change flag, and lexicographic claim-ID
ordering. Change `capability_id` to `tickerd.runtime-capabilities.v2`. Each claim
has an `id` and a nonempty `summary` faithful to the normative section mapped below;
summary wording need not match the frozen v1 wording. Claim IDs must be unique.

Retain the `safety_gate` object's default, outcomes, exception behavior, operation
order, exhaustive vocabulary, and terminal-reporting attempt limits exactly from
v1. Those limits govern safety-stop reporting; v2's separate cleanup allowance is
specified by `cleanup_failure_evidence` and does not increase safety-stop attempts.
The required v2 claim inventory is:

| Claim ID | Normative runtime-contract sections |
| --- | --- |
| `bounded_durable_event_file_storage` | Durable File Event Storage |
| `cleanup_failure_evidence` | Cleanup Failure Evidence; Shutdown |
| `collapsed_reconciliation_cadence` | Reconcile Cadence, including checkpoint lifetime and advancement |
| `cooperative_shutdown` | Shutdown, including completed calls and precedence |
| `cycle_completion` | Cycle Completion; Fatal Threshold |
| `cycle_identity` | Cycle Identity (existing prose guarantee) |
| `failure_propagation_and_fatal_threshold` | Fatal Threshold; Ordinary Sink Failures |
| `generic_pre_cycle_safety_stop` | Safety Gate; Completed Calls and Pending Shutdown |
| `health_and_readiness_transitions` | Health and Readiness; Cycle Completion |
| `maintenance_cadence` | Maintenance Cadence |
| `meaningful_or_verbose_event_summaries` | Event Emission |
| `ordinary_sink_failure_termination` | Ordinary Sink Failures |
| `runtime_modes` | Runtime Modes; Cycle Completion |
| `singleton_ownership_heartbeat` | Singleton Ownership; Maintenance Cadence |
| `terminal_reporting_bounds` | Terminal Reporting Order; Safety Gate; Cleanup Failure Evidence |
| `tick_cadence_no_burst_catchup` | Tick Cadence |

The complete required inventory is these sixteen IDs, sorted lexicographically
in the artifact; adding another capability claim requires a corresponding
specification change.
This definition constrains descriptor authors and independent conformance tests. Root and packaged copies must be byte-identical, and
the public API must expose their parsed content with the declared ordering.
Conformance tests must check this fixed inventory, inherited safety metadata, and
the associated behavior; comparing two implementation-generated copies alone
does not establish conformance. Detailed diagnostic normalization is tested for
safe bounded behavior, not byte equality across implementations.

A conforming v2 build must:

- Add matching root and packaged v2 descriptors with the inherited guarantees
  and revised claims above; verify the inventory against this specification and
  their operation vocabulary against frozen v1.
- Update the public capability API and contract tests together. Exact matching
  must never treat v1 and v2 as interchangeable; exposing v1 alongside v2 requires
  a separately supported behavior path that still meets the v1 contract.
- Pass the robustness acceptance checks and adapter conformance tests, including
  configuration migration, partial-cycle handling, and callback latency limits.
- Document the minimum reporting budgets, cooperative grace semantics, changed
  maintenance write frequency, and immediate ordinary sink-failure termination.

The adapter protocols retain their call signatures. Custom clocks must implement
monotonic time and interruptible waiting in addition to wall time. See
[the migration guide](../docs/migration-v2.md) for adoption requirements.

## Compatibility Tests

V2 cycle-completion events are explicitly provisional; consumers must use the
confirmation rules in the runtime contract rather than count their candidate
success fields as committed outcomes. Detailed and compact terminal stderr share
the same event/outcome discriminators. Invalid discovered identifiers are adapter
failures and must not escape the runner's ordinary failure handling.

Compatibility requires executable tests proving:

- the exact capability identity and descriptor are public and deterministic
- the descriptor claims match implemented behavior
- unsupported or incompatible capability identities do not pass exact-match checks
- the no-gate default preserves existing adapter conformance
- a v2 release names its own root and packaged descriptor as authority, reproduces
  the inherited operation tokens and guarantees, and separately tests the revised
  claims; passing v2 checks must not silently satisfy a v1 exact-match request
```

### Spec 12: inputs/docs/conformance.md

Hash: e987cf442a2bed7c7143e21d132d7f1c6e111ee38c2e0d8a54e539322ad11134

```markdown
# Conformance

`tickerd` exposes a small helper suite for adapter smoke tests:

```python
from tickerd.conformance import AdapterComponents, assert_basic_adapter_conformance

def test_adapter_conforms():
    assert_basic_adapter_conformance(
        AdapterComponents(
            mode_reader=adapter,
            work_source=adapter,
            processor=adapter,
            reconciler=adapter,
        )
    )
```

The helper checks:

- startup produces a ready kernel snapshot
- one cycle can run
- cycle summaries include required identity and counter fields
- root causation semantics are present

Service repositories should add their own domain tests around ordering, persistence, idempotency, and side-effect blocking.

## Runtime v2 acceptance coverage

The reusable helper is an adapter smoke check, not certification of all runtime
behavior. The repository's runtime suite covers the v2 acceptance requirements:

| Contract area | Executable coverage |
| --- | --- |
| Mode-specific success, health recovery, exceptions, threshold reset | `tests/test_robustness.py` — adapter failures/recovery, mode matrix, failure-count tests |
| Shutdown boundaries, grace, gate result precedence, interrupted failures | `tests/test_robustness.py` — idle/call shutdown, gate matrix, repeated requests, real SIGTERM tests |
| Reconciliation checkpoint lifetime, retry, collapse, and partial batches | `tests/test_robustness.py` — checkpoint outcomes, restart/backward clock, post-reconciliation sink failure |
| Monotonic maintenance and publication timestamps | `tests/test_robustness.py` — idle cadence, completion anchors, immediate writes, clock jumps, health coalescing |
| Sink attempt budgets, safety exceptions, compact bytes, bounded normalization | `tests/test_robustness.py` — ordinary sink positions, all six compact encodings, hostile facts, suspension failures |
| Ownership, lease loss, and independent cleanup | `tests/test_robustness.py` — expiry, real contention, retained-traceback acquisition failure, release/handler failure |
| Public capability identity, fixed claim inventory, frozen v1, descriptor parity | `tests/contract/test_capabilities_v2.py` and existing capability tests |
| Provisional completion evidence and rollback, detailed stderr discriminators, malformed identifiers, shared sink validation | `tests/test_robustness.py` — corrective regression cases; `tests/contract/test_capabilities_v2.py` — prior-success preservation on failed publication |

Both `python -m pytest` and `PYTHONPATH=src python -m unittest discover -s tests -q`
run these checks. Pytest also discovers the legacy function tests wrapped by the
unittest class, so its test count includes those repeated executions. No live
reviewer or network service is required by the test suite.
```

### Spec 13: inputs/whetstone_runs/robustness-spec-audit-009-canonical-reasons-recheck/assessment.md

Hash: e22be484d17229fc56b4ae4ed040ddc80fe607c7848a8f41bc6f3f43664f0297

```markdown
# Canonical terminal-reason recheck assessment

The single bounded consistency pass returned `pass`, with zero findings and
`boundary_preserved=true`. The explicit reason mappings and their interaction
with precedence, reporting limits, and acceptance checks received no further
in-scope objections. The previous major finding is resolved for this focused
review; this is not a full diagnostic sweep or a convergence declaration.

The reviewed sources still match commit `1149d0ba400c35f698d06f368767405a2054a830`.
No editor, automatic retry, source edit, or runtime implementation was performed.

The invocation requested `gpt-5.6-sol` with medium reasoning. Generated feedback
again self-labels as `gpt-5`; the known Whetstone provenance-validation gap remains.
The raw label is preserved, and invocation metadata is recorded separately.
Neither that self-label nor the requested model independently proves backend
routing. This discrepancy is not an additional Tickerd spec finding.

- [Audit report](change_audit/change_audit_report.md)
- [Raw feedback](change_audit/change_audit_feedback.json)
- [Invocation manifest](change_audit/audit_manifest.json)
- [Snapshot verification](completion-verification.json)
```
