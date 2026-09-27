# SOL 6 and Astra Bounded Audit Comparison

Both audits completed with `needs_revision` and no blockers.

| Control | SOL 6 | Astra |
| --- | --- | --- |
| Model | `gpt-6-sol` | `gpt-6-astra` |
| Reasoning effort | medium | medium |
| Profile | consistency | consistency |
| Reviewer passes | 1 | 1 |
| Timeout | 360 seconds | 360 seconds |
| Codex CLI | 0.158.0-alpha.2.1, bundled | 0.158.0-alpha.2.1, bundled |
| Findings | 2 major | 1 major, 1 minor |

The four reviewed document snapshots have identical hashes. Audit questions are
the same; notes differ in execution authorization, model identity, and comparison
instructions. Astra was not supplied the SOL 6 findings and was instructed not to
inspect prior audit runs. This is a comparison of two single passes, not a model
benchmark or a convergence verdict.

## Findings

| Issue | SOL 6 | Astra | Recommended disposition |
| --- | --- | --- | --- |
| Shutdown arrives during safety-gate evaluation | `fb_001`, major; covers stop outcomes generally | `fb_001`, major; focuses on suspend | Define ordering, evidence, ownership cleanup, and grace-expiry precedence for all gate outcomes; add overlap acceptance checks. |
| Stderr failure called terminal during safety suspension | `fb_002`, major | Not raised | Clarify that reporting ends without changing the selected safety action; add failed-stderr suspension coverage. Absence from Astra's findings is not a clearance. |
| Fixed 512-byte stderr minimum lacks justification | Not raised | `fb_002`, minor | Specify the compact record encoding and derive its minimum byte budget, or justify the fixed limit with a concrete worst-case record. Align compatibility and operations guidance. |

The combined review identifies three distinct issues. The first has independent
agreement. The second is a small but consequential terminology correction. The
third challenges an unnecessary configuration restriction introduced in the
revision; settle the encoding before deciding the minimum. Reassess compatibility
against the final behavior rather than using the arbitrary cutoff alone to
justify a capability change.

No source specifications or runtime code were changed by either audit. These
recommendations are unapplied.

## Reports

- [SOL 6 report](../robustness-spec-audit-002/change_audit/change_audit_report.md)
- [Astra report](change_audit/change_audit_report.md)
