# Tickerd Pre-Implementation Diagnostic Sweep

## Purpose and Boundary

Assess implementation readiness of the complete revised runtime specification
with its compatibility contract and operations guidance. Run the standard
`stateful_system` profiles once each: `structural_integrity`, `determinism`, and
`operability`. This is a reviewer-only diagnostic sweep, not an Editor workflow,
Phase 1 stabilization loop, or convergence declaration.

The latest targeted consistency audit passed. That outcome does not establish
full readiness; inspect the current specification independently under each lens.
Do not read prior audit reports or other repository contents outside this packet.

## Authority and Review Inputs

- `spec.md` is an exact copy of `inputs/specs/runtime-contract.md`, the normative
  runtime target under review. It is not an editable working draft for this job.
- `inputs/specs/compatibility.md` is normative for capability identity, inherited
  guarantees, descriptor authority, and migration requirements.
- `inputs/docs/operations.md` is explanatory guidance; report contradictions with
  normative requirements, but do not treat the guide as overriding them.
- `inputs/contracts/tickerd.runtime-capabilities.v1.json` is the frozen current
  capability baseline. It does not certify the pending v2 implementation.
- This notes file sets review scope only and adds no runtime requirements.

All four source snapshots match the packet from the passing bounded re-audit.
Their source paths and hashes are recorded in `staging.json`. The references are
supplied through Whetstone's supported `reference_context` mechanism.

## Review Questions

For structural integrity, check whether ownership, normative authority, public
boundaries, capability inheritance, and acceptance criteria form one coherent
implementation target. Identify material omissions or conflicts that would force
implementers to invent public semantics.

For determinism, check state transitions, cycle classification, shutdown/failure
precedence, safety decisions, bounded terminal reporting, compact encoding, timing,
and cleanup. Follow reachable combinations through the existing rules rather than
assuming every imaginable combination is reachable.

For operability, check startup, health/freshness, singleton acquisition and renewal,
shutdown and grace, synchronous callback delays, sink/storage failures, safety
suspension, diagnostics, and supervision boundaries. Separate achievable runtime
guarantees from requirements delegated to adapters, backends, and supervisors.

Report concrete implementation blockers, material ambiguous behavior, and missing
acceptance cases within these surfaces. Cite the source section and recommend the
smallest correction. Cross-reference other supplied documents where relevant.
Mark unrelated suggestions out of scope rather than expanding the runtime.

## Explicit Limits

- The implementation remains version 0.2.0; v2 requirements are pending. Do not
  report their unimplemented status as a specification defect.
- Tickerd remains a small synchronous service-agnostic runtime. Domain behavior,
  storage schemas, provider policies, idempotency, and callback timeouts stay with
  adapters/backends. Do not introduce background concurrency or a new scheduler.
- No source edits, code changes, commits, releases, Editor calls, automatic
  follow-up sweeps, Phase 1/2 loops, or apply-back.
- Review all three profiles even if an earlier profile has semantic findings;
  allow Whetstone to halt if infrastructure/validation fails beyond its retry bound.
- Recommendations in the sweep report are advisory. They do not authorize another
  workflow or mean the spec is converged.

## Model, Time, and Invocation Bounds

- Reviewer: OpenAI Codex `gpt-5.6-sol`, medium reasoning as set by the current
  Whetstone Codex client, bundled CLI 0.158.0-alpha.2.1.
- Three profile passes, sequential, with a 360-second timeout per client invocation.
- Whetstone's built-in retry allows one extra attempt per profile after a
  non-timeout client or artifact-validation error. Thus there are normally three
  reviewer invocations and at most six. Timeouts stop the sweep rather than retry.
- Maximum configured client wait is 2,160 seconds across six attempts, excluding
  process startup and orchestration. No external retry is staged.
- Read-only reviewer sandbox and disabled web search are enforced by Whetstone.
- The Editor configuration is unused and points to `/usr/bin/false` so an
  accidental Editor invocation cannot perform an edit.

## Staging and Payload Authorization

The user's current instruction authorizes staging only. This packet has not been
sent to a live reviewer. When execution is requested, the payload is the exact
`spec.md` and four reference files listed in `orchestrator_config.yaml`, including
this notes file, plus Whetstone's built-in profile/invariant instructions and
output schema. The current implementation also supplies the built-in `standard-v1`
rubric as context even with convergence disabled; its staged preview is
`prepared/standard-v1-rubric.md`. This does not authorize Phase 2 or convergence
scoring. Per-round context copies contain the same material. Retry prompts may
include validation errors from the previous attempt.

The destination is OpenAI Codex. Do not send unlisted source files. Use the required
execution escalation for nested-client session access when authorized to launch.

## Expected Output

- `rounds/profile_sweep_report.md` and `.json`.
- Three `rounds/round-N/reviewer_feedback.json` files on successful completion.
- Per-profile severity counts, actionable findings, source references, and an
  advisory next-step recommendation. No convergence verdict or source mutation.

The launch script checks frozen hashes and refuses to reuse an existing rounds
directory. `preflight.json` records local-only configuration and packet checks.
