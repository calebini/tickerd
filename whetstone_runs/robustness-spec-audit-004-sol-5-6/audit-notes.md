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

- Client: Codex; model explicitly pinned to `gpt-5.6-sol` (SOL 5.6), as requested by the user.
- Reasoning effort: `medium`, as set by the current Whetstone client implementation.
- Profile: `consistency`; one reviewer invocation; timeout: 360 seconds.
- Reviewer sandbox: read-only; web search disabled by Whetstone.
- Stop after the report or infrastructure failure; do not automatically rerun.

## Nested-Client Authorization Scope

The user has explicitly requested this bounded SOL 5.6 comparison audit using
the bundled Codex CLI. The permitted review payload is this audit-notes file
and the four input snapshots listed above, assembled into the audit brief with
Whetstone's standard reviewer instructions and output schema. No other Tickerd
files are in the review scope. Output belongs only in this isolated audit root.

When execution is requested, use the necessary execution escalation for nested
Codex session access, as required by Whetstone's operator quickstart. Retain the
reviewer's read-only sandbox; do not first attempt a known-restricted live run.

## Comparison Controls

Use one independent reviewer pass against the four frozen input snapshots and
the audit questions above. The profile, reasoning effort, timeout, and document
bytes match the SOL 6 comparison baseline. Do not inspect other audit runs or
prior reviewer findings; review only this packet. No findings from the baseline
are included in this brief. Stop after this pass or infrastructure failure.
