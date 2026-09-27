# Diagnostic sweep assessment

The bounded sweep completed three reviewer-only passes using `gpt-5.6-sol` with medium reasoning: structural integrity, determinism, and operability. It used three client invocations with no retries. Whetstone reported three blockers and four majors and recommended bounded synthesis. All frozen inputs and their current source counterparts still match the staged hashes. No editor ran and no source specification or implementation changed.

This is a broader diagnostic than the preceding focused shutdown recheck. Its findings do not revoke that focused pass, and neither run establishes convergence or implementation correctness. The raw findings and reviewer severities are preserved in [the sweep report](rounds/profile_sweep_report.md).

## Recommended bounded synthesis

Four findings identify concrete behavior or observability gaps worth resolving before implementation:

| Finding | Reviewer severity | Proposed disposition |
| --- | --- | --- |
| `fb_structural_003` | Blocker | Define successful-cycle classification for active, observe-only, suspended, skipped, and no-work paths, including health recovery and failure-counter reset. |
| `det-r2-001` | Blocker | Define reconciliation checkpoint ownership, lifetime, and exact advancement rule after success, failure, skipping, and shutdown interruption. Make retry and elapsed-boundary collapse behavior testable. |
| `det-r2-003` | Major | Define monotonic maintenance anchors and deadline advancement after on-time, delayed, failed, and coincident publication attempts. |
| `fb_r3_operability_001` | Major | Ensure cleanup failures that change the final exit remain observable through a bounded mechanism. Evaluate ordering against ownership release and sink lifetime before choosing the mechanism; do not blindly move shared-state publication after ownership release. |

Three findings need narrower contract decisions to avoid expanding the robustness revision unnecessarily:

| Finding | Reviewer severity | Proposed disposition |
| --- | --- | --- |
| `fb_structural_001` | Blocker | Define the proposed v2 descriptor schema and required claims sufficiently for implementation and independent conformance tests. An unreleased descriptor's absence alone is expected before implementation; the actionable question is whether its normative content is adequately specified. |
| `fb_structural_002` | Major | Distinguish guarantees established by the existing human-readable runtime contract from capabilities actually enumerated in the frozen v1 descriptor. Preserve the frozen descriptor. |
| `det-r2-002` | Major | Decide which normalization properties are contractual. Bounded traversal, safe output, and predictable evidence retention are useful requirements; byte-identical detailed diagnostics across implementations should only be required if interoperability needs it. Preserve the existing exact compact-stderr contract. |

These are primary-agent triage recommendations, not applied fixes or revised reviewer severities. A synthesis should record the chosen disposition for all seven findings, add acceptance cases for adopted semantics, and retain the existing scope: specifications and operations documentation only, with implementation and publication of v2 still pending.

Execution and hash checks are recorded in [completion-verification.json](completion-verification.json). No further reviewer pass or synthesis was launched by this diagnostic.
