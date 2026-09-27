# Bounded Robustness Spec Synthesis

## Scope and Status

The user authorized a bounded synthesis update based on the SOL 6, Astra, and
SOL 5.6 findings. This is a direct, manual source-spec edit, not a Whetstone Editor
run, preservation-enforced proposal, or convergence declaration. Source updates
are limited to `specs/runtime-contract.md`, `specs/compatibility.md`, and the
corresponding pending-revision guidance in `docs/operations.md`.

The audited four-file snapshots and all prior reports remain unchanged. Runtime
code, executable tests, v1 descriptors, and installed capabilities are unchanged.
The new guarantees remain pending implementation. This synthesis has not yet had
an independent reviewer recheck.

## Finding Disposition

| Finding and source | Source update |
| --- | --- |
| Shutdown during safety-gate evaluation: SOL 6 `fb_001`, Astra `fb_001` | Added a completed-call table covering allow, suspend, terminate, exceptions, and malformed decisions. A pending shutdown is handled after recording a stop result; it never enters a new suspension wait. Safety termination outranks grace expiry. |
| Stderr failure versus suspension: SOL 6 `fb_002` | Stderr failure ends reporting only. Suspension continues ownership maintenance; requested shutdown and ownership failure still end it under explicit precedence. Added failed-stderr acceptance coverage. |
| Unjustified 512-byte floor: Astra `fb_002`, SOL 5.6 `fb_consistency_004` | Defined a finite compact JSON encoding and derived its maximum of 179 UTF-8 bytes including LF. Removed the arbitrary 512-byte requirement and retained viable budgets such as 300. Added boundary checks at 178/179 bytes. |
| Shutdown overlapping recoverable adapter failure: SOL 5.6 `fb_consistency_001` | A failed interrupted cycle counts once, retains failure evidence and prior success identity, and exits zero on timely requested shutdown only when below the fatal threshold and free of higher-priority failures. Successful interrupted calls do not reset the count. |
| Reporting attempt order: SOL 5.6 `fb_consistency_002` | Defined health-first, event-second, stderr-fallback order, including skipped failed/consumed attempts. Reporting contains failures known at construction; later cleanup does not reset budgets. |
| v2 authority and inheritance: SOL 5.6 `fb_consistency_003` | Named the future v2 descriptor as v2 authority, enumerated inherited guarantees and exact operation tokens, and required separate revised claims and conformance checks. The existing v1 descriptor remains frozen. |
| Active callback lease-expiry coverage: SOL 5.6 `fb_consistency_005` | Added fault-injection acceptance coverage for expiry during a slow callback, rejected renewal, subsequent-call suppression, bounded evidence, and nonzero cleanup. Explicitly avoids promising safe effects after expiry inside that callback. |

## Design Decisions

- Primary reason priority is infrastructure/cleanup failure, safety termination,
  fatal threshold, grace expiry, then requested shutdown. Same-priority
  infrastructure failures use first observed order. Safety-reporting failures are
  excluded from infrastructure escalation and preserve the selected safety action.
- A safety stop with shutdown already pending uses one combined terminal
  diagnostic, avoiding duplicate health/event writes. Detailed evidence includes
  pending shutdown, grace outcome, and primary reason; compact fallback may omit
  these fields and retains the selected safety action.
- The reporting budget supports every permitted compact record. It is not derived
  from arbitrary identifiers or consumer data, which are omitted when compacted.
- V2 remains the planned combined revision because of its configuration,
  partial-cycle shutdown, infrastructure-failure, and maintenance semantics. Its
  justification no longer relies on an arbitrary 512-byte threshold.

## Validation

Local checks verify the compact JSON example and all six legal event/action/
health-failure combinations; their maximum is 179 bytes including LF. Scope
checks compare the updated documents with the audited snapshots and preserve
unrelated sections. Markdown links, v1 descriptor parity, unchanged source code,
and diff whitespace are also checked. The receipt and exact synthesis-only diff
are in this directory. These checks do not substitute for a reviewer recheck or
future executable runtime acceptance tests.

## Audit Sources

- [SOL 6](../robustness-spec-audit-002/change_audit/change_audit_report.md)
- [Astra](../robustness-spec-audit-003-astra/change_audit/change_audit_report.md)
- [SOL 5.6](../robustness-spec-audit-004-sol-5-6/change_audit/change_audit_report.md)
