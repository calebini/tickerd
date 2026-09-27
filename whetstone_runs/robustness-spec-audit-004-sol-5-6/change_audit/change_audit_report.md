# Change Audit Report

- verdict: needs_revision
- boundary_preserved: False
- failure_reason: None
- recommended_next_action: manual_patch
- source_feedback_path: /Users/Shared/Agent-Workspace/repos/personal/cortext1/tickerd/whetstone_runs/robustness-spec-audit-004-sol-5-6/change_audit/change_audit_feedback.json

## In-Scope Feedback Counts

- blocker: 0
- major: 4
- minor: 1
- nit: 0

## In-Scope Findings

### fb_consistency_001 - major

- claim: The contract does not determine the result when a shutdown request overlaps a recoverable adapter failure in the in-flight call.
- evidence: Shutdown says normal requested shutdown exits zero "unless an independent terminal failure occurs," but it neither defines "independent terminal failure" nor states whether an adapter exception returned after the request remains a failed cycle, affects the fatal counter, changes the exit status, or requires failure evidence. Adapter exceptions are otherwise recoverable cycle failures, while incomplete shutdown cycles are not successful cycles.
- recommended_change: Add one precedence rule for an in-flight call that fails after shutdown is requested: specify cycle classification, health/failure evidence, fatal-counter treatment, cleanup behavior, and exit status. Define whether such an adapter failure is or is not the "independent terminal failure" referenced by Shutdown.

### fb_consistency_002 - major

- claim: Safety-stop reporting requires evidence of reporting failures but does not define an attempt order that makes that evidence constructible.
- evidence: Safety terminal evidence must include "reporting failures, if any," while health and event sinks are each attempted at most once and stderr is allowed only if the event sink rejects its diagnostic. If the event diagnostic is written before the health attempt and the health attempt then fails, the successful event cannot contain that later failure and no stderr fallback is permitted. The ordinary sink-failure section likewise depends on bounded independent terminal writes without establishing their order.
- recommended_change: Specify a deterministic reporting sequence, such as attempting terminal health first, then constructing the event diagnostic with the health result, and using stderr only after an event-write failure. State that this sequence is the mechanism by which all known reporting failures are included without retrying a sink.

### fb_consistency_003 - major

- claim: The planned v2 contract continues to name the frozen v1 descriptor as the machine-readable source of truth for behavior that v2 must claim, leaving v2 authority and inheritance ambiguous.
- evidence: The runtime contract says the governed-operation vocabulary is exhaustive "for tickerd.runtime-capabilities.v1" and that "the machine-readable capability descriptor is the source of truth." It similarly states oversized-record behavior specifically for v1. Compatibility instead requires the combined revision to ship as v2 with matching v2 descriptors and forbids treating v1 and v2 as interchangeable.
- recommended_change: State explicitly which v1 guarantees v2 inherits unchanged, require those inherited claims and the governed-operation vocabulary to appear in the v2 descriptor, and identify the v2 descriptor as the machine-readable authority for a v2 implementation. Keep the v1 descriptor frozen as the compatibility baseline.

### fb_consistency_004 - major

- claim: The fixed 512-byte minimum is an incompatible configuration restriction without a stated derivation from the mandatory compact fallback record.
- evidence: The runtime contract requires `terminal_stderr_max_bytes` to be at least 512 bytes, compatibility classifies this as an incompatible validation change, and operations repeats it. The documents do not show that 512 bytes are necessary to encode the compact record's required fields; identifiers and consumer details may already be omitted.
- recommended_change: Replace the fixed minimum with validation against a precisely defined mandatory compact fallback record, or document and test the calculation that makes 512 bytes the smallest viable bound. If a smaller budget can encode all mandatory fields, preserve it rather than forcing this incompatible scope addition.

### fb_consistency_005 - minor

- claim: The acceptance checks do not cover ownership expiring during a slow synchronous callback in ordinary active operation.
- evidence: Maintenance Cadence permits callbacks to delay renewal, limits expiring-lease support to configurations that keep ownership valid throughout adapter execution, and requires renewal rejection after ownership loss. Singleton Ownership then forbids any further adapter call after renewal failure. The checks exercise slow-call delay and renewal failure during safety suspension, but not lease expiry or loss during an active callback followed by attempted renewal and next-call suppression.
- recommended_change: Add an executable check in which an expiring lease becomes invalid during a slow active callback, renewal is rejected when the callback returns, no subsequent adapter call starts, terminal evidence remains bounded, ownership cleanup runs, and the process exits nonzero.
