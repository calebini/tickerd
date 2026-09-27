# Compatibility Contract

This file is normative for cross-repository Tickerd adoption promises.

## Capability Identity

Tickerd exposes runtime capabilities through stable, case-sensitive capability identifiers.

The initial capability identity is:

```text
tickerd.runtime-capabilities.v1
```

Consumers must exact-match capability identifiers. A compatible implementation may expose additional metadata, but it must not reinterpret an existing capability identity. Any incompatible semantic change requires a new capability identity.

## Machine-Readable Authority

The machine-readable contract for `tickerd.runtime-capabilities.v1` is:

```text
contracts/tickerd.runtime-capabilities.v1.json
```

The public Python API must expose the same capability identity and descriptor content in deterministic order so consumers can compare the installed package against their required capability.

## Capability Scope

`tickerd.runtime-capabilities.v1` covers Tickerd-owned runtime behavior only:

- meaningful versus verbose event-summary emission
- bounded durable event-file storage
- active, observe-only, and suspended runtime modes
- tick cadence and no burst catch-up
- collapsed reconciliation cadence
- health and readiness transitions
- singleton ownership and heartbeat semantics
- failure propagation and fatal-threshold behavior
- generic pre-cycle safety-stop mechanics

The capability does not cover consumer domain behavior, service-specific storage measurement, domain reason codes, ledger state, work eligibility, retry semantics, reconciliation meaning, notification semantics, provider behavior, or external side-effect policy.

## Consumer Boundary

Consumers own their unsafe-condition definition and reason facts. Tickerd owns only the generic pre-cycle gate lifecycle:

- evaluate before any governed adapter operation in the descriptor token vocabulary: `list_work_items`, `reconcile`, `process_work_item`, `processor_invocation`, or `external_side_effect_permission`
- fail closed when gate evaluation raises
- transition health to `DOWN` and not ready for stop outcomes
- emit bounded terminal evidence
- release ownership on nonzero termination
- avoid per-tick durable idle output while suspended by a safety stop

Existing consumers that do not configure a safety gate use an explicit safe default equivalent to `allow`.

## Robustness Revision (Accepted, Pending Implementation)

The 2026-09-26 additions to `specs/runtime-contract.md` define the next runtime
target. Version 0.2.0 and the installed v1 descriptor do not attest that these
additions are implemented. Documentation must preserve this distinction until
the acceptance checks pass.

The compatibility classification is:

| Change | Compatibility treatment |
| --- | --- |
| Restore health after recovery; degrade health on adapter exceptions | Correct existing health behavior; retain first-success and readiness semantics. |
| Avoid writing again through a failed event sink; clean up partial lock acquisition | Enforce existing failure-propagation and ownership guarantees. |
| Normalize terminal facts and enforce the final encoded stderr limit | Enforce bounded terminal evidence; do not change a valid safety-stop action. |
| Validate stderr budgets against the mandatory 179-byte compact record and reason budgets against a two-byte empty string/object | Reject only budgets unable to guarantee the specified JSON evidence; preserve viable sub-512-byte budgets. This still tightens previously accepted positive-only configuration. |
| Define ordinary sink failures as immediately terminal | Make infrastructure failure policy explicit; consumers must not rely on adapter retry thresholds for sink recovery. |
| Interrupt waiting, stop between adapter calls, and define cooperative shutdown grace | Establish observable partial-cycle and shutdown behavior that requires consumer migration checks. |
| Activate maintenance intervals and use publication-time health timestamps | Establish write frequency and freshness semantics; preserve serialized callbacks and document synchronous-call limits. |
| Define cycle completion, reconciliation checkpoints, and maintenance anchors | Make the planned v2 state transitions and scheduling testable; do not add durable checkpoint storage or concurrent callbacks. |
| Report exit-changing cleanup failures through bounded process-local stderr | Add one cleanup-only diagnostic allowance without retrying failed sinks or writing shared health/event surfaces after release. |

Ship the combined revision under the new capability identity
`tickerd.runtime-capabilities.v2`. This identity is reserved by this specification;
it is not yet exposed or accepted by the Python API. Corrective subsets may be
released under v1 only if they preserve v1's accepted configurations and public
semantics. Do not relabel the existing v1 descriptor or silently add these new
requirements to its machine-readable claims.

V2 is the authority for its own implementation. Its future root descriptor at
`contracts/tickerd.runtime-capabilities.v2.json` and matching packaged copy must
explicitly include these existing runtime guarantees:

- Event-summary filtering and bounded durable storage, including positive
  retention limits, deterministic rotation, and fail-closed oversized records.
- Runtime-mode semantics, cycle identity, tick cadence without burst catch-up,
  and collapsed reconciliation cadence.
- Startup/first-success readiness and health, consecutive adapter-failure
  thresholds, singleton acquisition, ownership maintenance, and cleanup.
- The default-allow safety gate, three safety outcomes, failed evaluation closing
  to nonzero termination, and the exact exhaustive governed-operation tokens:
  `list_work_items`, `reconcile`, `process_work_item`, `processor_invocation`,
  `external_side_effect_permission`.
- At most one health attempt, one event attempt, and one stderr fallback during
  safety reporting, with no recursive failure emission or per-tick idle evidence
  during safety suspension.

Cycle identity is an existing normative prose guarantee in the runtime contract,
not a claim enumerated in the frozen v1 descriptor. Carry it forward and make it
explicit in v2; do not describe it as newly introduced behavior or retrospectively
add it to v1's machine-readable claims. The other existing claim families listed
above are enumerated by the frozen descriptor. A retained v1 path must still
preserve its existing prose identity rules as well as its advertised claims.

The v2 descriptor must additionally state the revised health recovery, reporting
order/encoding, shutdown precedence, ordinary infrastructure-failure policy, and
maintenance timing rules. It must not delegate its token authority or certification
to the frozen v1 descriptor. Inheritance of individual guarantees does not make
the complete capability identities interchangeable. The combined v2 decision
covers configuration validation, partial-cycle shutdown, and explicit failure and
maintenance semantics; it does not depend on the discarded 512-byte cutoff.

### V2 Descriptor Definition

Use the existing `tickerd.capability-descriptor.v1` document schema for the proposed
v2 capability; a capability revision does not itself change the descriptor format.
Retain the frozen descriptor's top-level structure, public Python API metadata,
case-sensitive matching flag, incompatible-change flag, and lexicographic claim-ID
ordering. Change `capability_id` to `tickerd.runtime-capabilities.v2`. Each claim
has an `id` and a nonempty `summary` faithful to the normative section mapped below;
summary wording need not match the frozen v1 wording. Claim IDs must be unique.

Retain the `safety_gate` object's default, outcomes, exception behavior, operation
order, exhaustive vocabulary, and terminal-reporting attempt limits exactly from
v1. Those limits govern safety-stop reporting; v2's separate cleanup allowance is
specified by `cleanup_failure_evidence` and does not increase safety-stop attempts.
The required v2 claim inventory is:

| Claim ID | Normative runtime-contract sections |
| --- | --- |
| `bounded_durable_event_file_storage` | Durable File Event Storage |
| `cleanup_failure_evidence` | Cleanup Failure Evidence; Shutdown |
| `collapsed_reconciliation_cadence` | Reconcile Cadence, including checkpoint lifetime and advancement |
| `cooperative_shutdown` | Shutdown, including completed calls and precedence |
| `cycle_completion` | Cycle Completion; Fatal Threshold |
| `cycle_identity` | Cycle Identity (existing prose guarantee) |
| `failure_propagation_and_fatal_threshold` | Fatal Threshold; Ordinary Sink Failures |
| `generic_pre_cycle_safety_stop` | Safety Gate; Completed Calls and Pending Shutdown |
| `health_and_readiness_transitions` | Health and Readiness; Cycle Completion |
| `maintenance_cadence` | Maintenance Cadence |
| `meaningful_or_verbose_event_summaries` | Event Emission |
| `ordinary_sink_failure_termination` | Ordinary Sink Failures |
| `runtime_modes` | Runtime Modes; Cycle Completion |
| `singleton_ownership_heartbeat` | Singleton Ownership; Maintenance Cadence |
| `terminal_reporting_bounds` | Terminal Reporting Order; Safety Gate; Cleanup Failure Evidence |
| `tick_cadence_no_burst_catchup` | Tick Cadence |

The complete required inventory is these sixteen IDs, sorted lexicographically
in the artifact; adding another capability claim requires a corresponding
specification change.
This definition constrains implementation authors without publishing or activating
an unreleased descriptor. Root and packaged copies must be byte-identical, and
the public API must expose their parsed content with the declared ordering.
Conformance tests must check this fixed inventory, inherited safety metadata, and
the associated behavior; comparing two implementation-generated copies alone
does not establish conformance. Detailed diagnostic normalization is tested for
safe bounded behavior, not byte equality across implementations.

Before advertising v2, implementation work must:

- Add matching root and packaged v2 descriptors with the inherited guarantees
  and revised claims above; verify the inventory against this specification and
  their operation vocabulary against frozen v1.
- Update the public capability API and contract tests together. Exact matching
  must never treat v1 and v2 as interchangeable; exposing v1 alongside v2 requires
  a separately supported behavior path that still meets the v1 contract.
- Pass the robustness acceptance checks and adapter conformance tests, including
  configuration migration, partial-cycle handling, and callback latency limits.
- Document the minimum reporting budgets, cooperative grace semantics, changed
  maintenance write frequency, and immediate ordinary sink-failure termination.

This specification-only revision leaves the installed capability identity,
machine-readable descriptors, Python protocols, and executable behavior unchanged.

## Compatibility Tests

Compatibility requires executable tests proving:

- the exact capability identity and descriptor are public and deterministic
- the descriptor claims match implemented behavior
- unsupported or incompatible capability identities do not pass exact-match checks
- the no-gate default preserves existing adapter conformance
- a v2 release names its own root and packaged descriptor as authority, reproduces
  the inherited operation tokens and guarantees, and separately tests the revised
  claims; passing v2 checks must not silently satisfy a v1 exact-match request
