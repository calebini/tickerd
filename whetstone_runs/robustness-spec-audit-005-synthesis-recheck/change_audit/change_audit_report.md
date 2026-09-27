# Change Audit Report

- verdict: needs_revision
- boundary_preserved: False
- failure_reason: None
- recommended_next_action: manual_patch
- source_feedback_path: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-005-synthesis-recheck/change_audit/change_audit_feedback.json

## In-Scope Feedback Counts

- blocker: 0
- major: 1
- minor: 0
- nit: 0

## In-Scope Findings

### fb_01_graceful_shutdown_outcome - major

- claim: The compact stderr contract does not define a truthful `outcome` value for timely requested shutdown, even though requested shutdown is explicitly subject to terminal reporting and may require stderr fallback.
- evidence: Terminal Reporting Order applies its sequence to "requested shutdown" and requires stderr when terminal event evidence cannot be written. The compact-record rules define `outcome` only as a selected safety action or `terminate_nonzero` for "other terminal failures." A timely requested shutdown is neither a safety action nor a terminal failure and exits zero under the shutdown precedence table. Consequently, the required compact record for this path is undefined; using `terminate_nonzero` would contradict the selected zero exit. The acceptance check requiring enumeration of every legal compact-record combination cannot resolve this missing value.
- recommended_change: Define one runtime-owned ASCII `outcome` literal for timely requested shutdown, such as `requested_shutdown`, then recompute and state the longest legal compact-record length and update the 179-byte validation rule if necessary. Include that value in the compact-combination acceptance check. Alternatively, explicitly exempt successful requested shutdown from compact stderr fallback and align Terminal Reporting Order accordingly.
