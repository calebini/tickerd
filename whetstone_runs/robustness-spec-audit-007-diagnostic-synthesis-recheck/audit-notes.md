# Tickerd Diagnostic Synthesis Re-Audit

## Change Intent

Perform one bounded reviewer-only SOL 5.6 consistency pass on the committed
post-diagnostic synthesis. Assess whether the chosen resolutions form a coherent,
implementable runtime contract, including their interactions with existing safety,
shutdown, compatibility, and bounded-reporting requirements. Do not presume that
the synthesis resolves its motivating findings.

The preceding diagnostic identified seven issues. The primary assessment adopted
four behavioral gaps, narrowed descriptor and lineage concerns, and rejected a
universal requirement for byte-identical detailed diagnostics. The synthesis:

1. Defines cycle completion across active, observe-only, and runtime suspended
   modes, no-work and blocked-item cases, failures, and shutdown interruptions.
2. Defines a run-local reconciliation checkpoint, initially unset; advances it
   only after all required batches succeed, independently of whole-cycle success;
   specifies retry, collapsed boundaries, restart, and backward-clock behavior.
3. Defines monotonic maintenance anchors, completion-based rescheduling, immediate
   health publication, coincident deadlines, shutdown priority, and write failures.
4. Adds one cleanup-only process-local stderr diagnostic after cleanup, unless
   stderr already failed. Terminal health/event reporting remains before release.
   There are at most two stderr attempts per termination path, each independently
   byte-bounded, with no retry after a stderr failure.
5. Fixes the proposed v2 claim inventory and normative mappings using the existing
   descriptor format, without publishing or activating a v2 descriptor.
6. Clarifies cycle identity as an existing prose guarantee absent from the frozen
   v1 descriptor's claim list, to be carried explicitly into v2.
7. Keeps detailed normalization implementation-defined within documented finite
   limits and safety requirements; compact stderr encodings remain exact.

## Expected Boundary

The runtime and compatibility specifications are normative. Operations guidance
must accurately describe them as pending implementation. The supplied v1 descriptor
is a frozen compatibility baseline, not evidence that the new requirements are
already implemented. The revision remains synchronous and service-agnostic.
Consumers own domain semantics, durable work cursors, effect idempotency, and
blocking-call limits. No background renewal, durable runtime checkpoint, hard
cancellation, or automatic v1/v2 equivalence is introduced.

## Audit Questions

1. Do all cycle-completion classifications unambiguously determine health,
   successful-cycle identity, failure reason, and consecutive-failure counts,
   including terminal failures while finishing a cycle?
2. Are reconciliation checkpoints coherent after partial batches, failure,
   shutdown during the final successful batch, later reporting failure, restart,
   and forward/backward wall-clock changes? Distinguish reconciliation success
   from successful completion of the containing cycle.
3. Do maintenance anchors and deadline rules handle startup, immediate writes,
   long callbacks, coincident triggers, failure, shutdown, and safety suspension
   without unintended retries or contradictory timing promises?
4. Is cleanup-failure evidence consistent with pre-release reporting, failure
   precedence, acquisition failures, safety suspension/termination, sink lifetime,
   and the prohibition on writing another owner's health? Are both stderr budgets
   and failed-stderr suppression clear and sufficient?
5. Does the v2 descriptor definition preserve inherited IDs and safety metadata,
   distinguish capability identity from document schema, and support independent
   conformance checks without changing the frozen v1 descriptor or overstating
   the provenance of cycle identity?
6. Are bounded normalization requirements sufficient for safe terminal behavior
   while allowing implementation-defined detailed encoding? Do not require byte
   equality solely for stylistic uniformity; identify a concrete contract need.
7. Do operations guidance and acceptance cases agree with the normative rules,
   including the two cleanup compact variants and unchanged 179-byte minimum?

Report only unresolved issues or new contradictions directly affecting this
boundary, with concrete citations, a reachable failure scenario, and the smallest
correction. Separate a contract defect from an implementation choice the contract
explicitly permits. Do not report missing implementation of pending requirements
or absence of an unreleased v2 artifact alone as a defect.

## Specs To Check

- `inputs/specs/runtime-contract.md`: committed normative runtime target.
- `inputs/specs/compatibility.md`: committed compatibility and proposed v2 rules.
- `inputs/docs/operations.md`: committed explanatory pending-revision guidance.
- `inputs/contracts/tickerd.runtime-capabilities.v1.json`: frozen baseline.

These exact committed snapshots and this notes file are the review payload.
`staging.json` records the source commit and hashes. Review only this packet;
do not inspect source code, other audit runs, or unrelated repository files.

## Out Of Scope

Source edits, runtime implementation, test execution, commits, releases, Editor
runs, automatic retries, apply-back, full convergence, and unrelated polish.
One clean change audit does not establish profile stability or convergence.

## Execution and Authorization Scope

The user requested committing the synthesis and staging this re-audit. This packet
is prepared only; staging does not invoke a client or send the files. On an
authorized launch, the named four snapshots and these notes may be assembled with
Whetstone's standard reviewer instructions and output schema for OpenAI Codex.
No other repository contents or prior reports are part of the intended payload.

- Model: `gpt-5.6-sol`, medium reasoning; profile: `consistency`.
- Workflow: `audit-change`; one reviewer pass, timeout 360 seconds; no retries.
- Client: bundled Codex CLI at
  `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`.
- Read-only reviewer sandbox; web search disabled by Whetstone.
- Live nested-client execution uses the required session-access escalation.
- Stop after the report or infrastructure failure; no automatic editing or rerun.
