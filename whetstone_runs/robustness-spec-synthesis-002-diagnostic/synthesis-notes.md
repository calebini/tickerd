# Bounded diagnostic synthesis

The user authorized direct specification edits based on the primary assessment of
the SOL 5.6 diagnostic sweep. This is a manual synthesis, not a Whetstone Editor
run, independent recheck, or convergence declaration. No nested model was invoked.
Changes are limited to the runtime contract, compatibility contract, and related
operations guidance. All new requirements remain pending v2 implementation.

## Finding dispositions

| Finding | Disposition | Result |
| --- | --- | --- |
| `fb_structural_003` — successful-cycle classification | Adopt | Defined success in active, observe-only, and runtime suspended modes, including no-work and blocked items; separated failure, interruption, and terminal outcomes. Added acceptance coverage for identity, health, reason, and counter transitions. |
| `det-r2-001` — reconciliation checkpoint | Adopt | Defined a run-local, initially unset checkpoint selected from cycle start time. Advance after all configured reconciliation batches succeed, independently of processing success. Failed/partial work leaves it unchanged; future cycles retry the current or collapse to the newest boundary. Restart does not restore a cursor. |
| `det-r2-003` — maintenance timing | Adopt | Defined initial monotonic anchors, completion-plus-interval scheduling, immediate health-write resets, heartbeat-first ordering, shutdown priority, and failure behavior. Added deterministic-clock acceptance cases. |
| `fb_r3_operability_001` — cleanup failure evidence | Adopt with bounded mechanism | Preserve pre-release terminal health/event reporting. Add one post-cleanup, process-local stderr record identifying the first cleanup failure and nonzero exit. A previously failed stderr suppresses this attempt. No shared-sink write after release or failed-sink retry. |
| `fb_structural_001` — v2 descriptor | Narrow; do not accept absence alone as a blocker | Defined sixteen required claim IDs and normative mappings using the existing descriptor format and inherited metadata. Root/packaged parity and independent inventory/behavior checks are required. Did not create or expose a v2 descriptor. |
| `fb_structural_002` — cycle-identity lineage | Clarify provenance | Identified cycle identity as an existing prose guarantee, confirmed in committed runtime spec, absent from frozen v1 descriptor claims. Carry it forward explicitly in v2 without rewriting v1. |
| `det-r2-002` — canonical normalization | Reject universal byte equality; retain safety obligations | Require documented finite limits, supported types, omission markers, retention rules, and hostile-input checks. Detailed normalization remains implementation-defined; exact compact stderr contracts remain normative. |

## Decisions and limits

- Clean runtime suspended cycles remain successful when discovery and due
  reconciliation succeed. This preserves the current mode behavior rather than
  making `UP` depend on whether side effects occurred.
- Reconciliation completion and overall cycle success are separate. A final
  successful batch advances the checkpoint even if shutdown arrived during that
  call; shutdown can still make the overall cycle interrupted. Failed intermediate
  batches do not advance it. Consumer work cursors and effect idempotency remain
  outside Tickerd's ownership.
- Maintenance uses completion-based deadlines rather than a fixed phase. Callback
  and backend latency therefore remain part of consumers' expiry margins; this
  does not add concurrency or make synchronous calls cancellable.
- Cleanup reporting intentionally increases the maximum stderr attempts from one
  terminal fallback to that fallback plus one cleanup-only diagnostic. Each record
  is separately byte-bounded; the combined bound is twice the configured budget.
  Failed stderr is never retried. The additional record omits identifiers and
  exception text, and delivery remains best effort.
- V2 uses the existing descriptor document schema while changing capability
  identity and claims. Exact claim inventory is fixed, but summary prose is not
  required to be identical across independently authored implementations.
- No runtime code, executable tests, public protocols, installed capability,
  machine-readable descriptor, or previous audit artifact was changed. Runtime
  acceptance checks added here must be implemented and passed before release.

## Evidence

- [Diagnostic report](../robustness-diagnostic-sweep-001/rounds/profile_sweep_report.md)
- [Primary assessment](../robustness-diagnostic-sweep-001/assessment.md)
- [Synthesis-only diff](synthesis.diff)
- [Local validation receipt](validation.json)
- `before/` and `after/` contain exact snapshots of the three edited documents.

Local validation checks encoded JSON lengths, the claim inventory and inherited
IDs, reference targets, diff whitespace, unchanged protected files, and unchanged
out-of-scope document sections. It does not establish runtime correctness or an
independent reviewer pass. This synthesis has not yet been re-audited.
