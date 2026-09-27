# Change Audit Report

- verdict: needs_revision
- boundary_preserved: False
- failure_reason: None
- recommended_next_action: manual_patch
- source_feedback_path: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-008-terminal-reason-recheck/change_audit/change_audit_feedback.json

## In-Scope Feedback Counts

- blocker: 0
- major: 1
- minor: 0
- nit: 0

## In-Scope Findings

### fb_consistency_001 - major

- claim: The new mapping still does not determine the exact `last_failure_reason` value for safety termination or infrastructure failures because it delegates those cases to a precedence table that selects only a cause category, not a canonical reason value.
- evidence: Health and Readiness maps “Safety termination, ownership failure, ordinary sink failure, or cleanup failure” to “The selected primary terminal reason under the Shutdown precedence table.” The precedence table orders broad causes—such as ownership/acquisition/renewal/release failure, ordinary sink failure, cleanup failure, and safety `terminate_nonzero`—but does not assign exact `last_failure_reason` literals to those causes. For example, a malformed gate result deterministically selects priority row 2, yet the specification does not say whether the field is a validation-specific runtime reason, `terminate_nonzero`, or another value. Likewise, an ordinary event-sink failure selects row 1 without defining the field value. The acceptance check’s instruction to verify infrastructure cases use their “specified reason” therefore has no exact expected value to assert.
- recommended_change: Extend the terminal-reason mapping with canonical `last_failure_reason` values, or normative references to already-defined canonical values, for explicit safety termination, gate evaluation failure, gate validation failure, each ownership failure class, ordinary health/event sink failure, and cleanup failure. Keep the existing precedence ordering and first-observed rule unchanged.
