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

Ship the combined revision under the new capability identity
`tickerd.runtime-capabilities.v2`. This identity is reserved by this specification;
it is not yet exposed or accepted by the Python API. Corrective subsets may be
released under v1 only if they preserve v1's accepted configurations and public
semantics. Do not relabel the existing v1 descriptor or silently add these new
requirements to its machine-readable claims.

V2 is the authority for its own implementation. Its future root descriptor at
`contracts/tickerd.runtime-capabilities.v2.json` and matching packaged copy must
explicitly include these inherited v1 guarantees:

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

The v2 descriptor must additionally state the revised health recovery, reporting
order/encoding, shutdown precedence, ordinary infrastructure-failure policy, and
maintenance timing rules. It must not delegate its token authority or certification
to the frozen v1 descriptor. Inheritance of individual guarantees does not make
the complete capability identities interchangeable. The combined v2 decision
covers configuration validation, partial-cycle shutdown, and explicit failure and
maintenance semantics; it does not depend on the discarded 512-byte cutoff.

Before advertising v2, implementation work must:

- Add matching root and packaged v2 descriptors with the inherited guarantees
  and revised claims above; verify their operation vocabulary against frozen v1.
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
