# Three-Model Bounded Audit Comparison

All three reviewer-only audits returned `needs_revision`, with no blockers.

| Model | Major | Minor | Report |
| --- | --- | --- | --- |
| `gpt-6-sol` | 2 | 0 | [SOL 6](../robustness-spec-audit-002/change_audit/change_audit_report.md) |
| `gpt-6-astra` | 1 | 1 | [Astra](../robustness-spec-audit-003-astra/change_audit/change_audit_report.md) |
| `gpt-5.6-sol` | 4 | 1 | [SOL 5.6](change_audit/change_audit_report.md) |

## Comparison Controls

Each run used the same four document snapshots, audit questions, `consistency`
profile, medium reasoning effort, a 360-second timeout, and bundled Codex CLI
0.158.0-alpha.2.1. Each performed one reviewer pass with no Editor. Model identity,
execution authorization, run paths, and comparison instructions differ in the
notes. Prior findings were not supplied to the comparison reviewers, which were
instructed not to inspect other runs.

These are single-pass observations, not a model benchmark. More findings do not
establish higher accuracy. A finding absent from another report is not cleared,
and severity differences need human triage.

## Findings Across Runs

“Not raised” means the reviewer did not report this specific issue.

| Distinct issue | SOL 6 | Astra | SOL 5.6 |
| --- | --- | --- | --- |
| Shutdown arrives during safety-gate evaluation | Major, `fb_001` | Major, `fb_001` | Not raised |
| Stderr failure ambiguously ends reporting versus suspension | Major, `fb_002` | Not raised | Not raised |
| Fixed 512-byte minimum lacks a derivation | Not raised | Minor, `fb_002` | Major, `fb_consistency_004` |
| Recoverable adapter failure overlaps shutdown | Not raised | Not raised | Major, `fb_consistency_001` |
| Terminal sink-attempt order is unspecified | Not raised | Not raised | Major, `fb_consistency_002` |
| v2 descriptor authority and inherited v1 guarantees are unclear | Not raised | Not raised | Major, `fb_consistency_003` |
| Active callback lease-expiry acceptance coverage is missing | Not raised | Not raised | Minor, `fb_consistency_005` |

SOL 5.6 adds four distinct findings and independently repeats Astra's reporting
budget concern at a higher severity. Across all runs there are seven distinct
findings to triage. The two shutdown findings share a lifecycle topic but concern
different completed-call results and should both be covered.

## Recommended Disposition

- Define one precedence table for pending shutdown, each safety-gate outcome,
  adapter failure, grace expiry, and infrastructure failure. Specify cycle
  classification, evidence, exit reason/status, and ownership cleanup.
- Specify health-first, event-second, stderr-fallback reporting order so a single
  event attempt can include already-known health-write failure. Clarify that
  failure of stderr ends reporting only and does not change a safety action.
- Define the compact fallback encoding and derive its minimum supported budget.
  Reassess capability compatibility against the final requirements rather than
  relying on an arbitrary numeric cutoff to justify v2.
- Make v2's inherited guarantees and machine-readable authority explicit while
  preserving the frozen v1 descriptor.
- Add acceptance checks for both shutdown overlaps, failed stderr during
  suspension, and lease loss during an active callback. Treat the latter as fault
  injection of a violated timing assumption, not as a promise to maintain safe
  ownership through arbitrarily long callbacks.

No source specs or runtime code were changed by these audits. Recommendations
remain unapplied; this report is not a convergence declaration.
