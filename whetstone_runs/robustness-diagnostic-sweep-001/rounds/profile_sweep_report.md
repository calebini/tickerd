# Profile Sweep Report

- phase: `phase_1`
- review_profile_set: `stateful_system`
- draft_hash: `71237f29c70dcec8c567ff3354f16b98f82e9cf92e99027d8aca4b5967d37731`
- editor_invoked: `false`
- spec_mutated: `false`
- recommendation: `run_bounded_synthesis`

Serious findings span multiple profiles, sections, or issue families; a bounded synthesis pass should precede normal Phase 1 loops.

## Profiles

- `structural_integrity` round `1`: 2 blockers, 1 majors, 0 minors, 0 nits
- `determinism` round `2`: 1 blockers, 2 majors, 0 minors, 0 nits
- `operability` round `3`: 0 blockers, 1 majors, 0 minors, 0 nits

## Largest Serious Clusters

### By Profile
- `determinism`: 1 blockers, 2 majors (3 feedback IDs)
- `structural_integrity`: 2 blockers, 1 majors (3 feedback IDs)
- `operability`: 0 blockers, 1 majors (1 feedback IDs)

### By Issue Type
- `artifact_contract_gap`: 1 blockers, 0 majors (1 feedback IDs)
- `cross_spec_authority_conflict`: 0 blockers, 1 majors (1 feedback IDs)
- `noncanonical_terminal_fact_normalization`: 0 blockers, 1 majors (1 feedback IDs)
- `state_transition_ambiguity`: 1 blockers, 0 majors (1 feedback IDs)
- `terminal_cleanup_failure_observability_gap`: 0 blockers, 1 majors (1 feedback IDs)
- `undefined_maintenance_deadline_phase`: 0 blockers, 1 majors (1 feedback IDs)
- `undefined_reconcile_checkpoint_semantics`: 1 blockers, 0 majors (1 feedback IDs)

### By Section
- `Robustness Acceptance Checks`: 1 blockers, 3 majors (4 feedback IDs)
- `Compatibility Contract: Robustness Revision (Accepted, Pending Implementation)`: 1 blockers, 1 majors (2 feedback IDs)
- `Runtime Contract introduction`: 1 blockers, 1 majors (2 feedback IDs)
- `Shutdown`: 1 blockers, 1 majors (2 feedback IDs)
- `Singleton Ownership`: 0 blockers, 2 majors (2 feedback IDs)
- `Terminal Reporting Order`: 0 blockers, 2 majors (2 feedback IDs)
- `Compatibility Contract: Compatibility Tests`: 1 blockers, 0 majors (1 feedback IDs)
- `Compatibility Contract: Machine-Readable Authority`: 1 blockers, 0 majors (1 feedback IDs)
