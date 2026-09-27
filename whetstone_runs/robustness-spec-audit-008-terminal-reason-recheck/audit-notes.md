# Tickerd Terminal Health Reason Recheck

## Change Intent

Run one bounded reviewer-only SOL 5.6 consistency pass on the terminal-health
reason clarification. The preceding post-synthesis re-audit returned one major
finding, `underspecified_terminal_failure_reason`: shutdown and terminal outcomes
did not say whether the required last-failure-reason field preserved a prior
adapter failure, cleared it, or recorded the terminal cause.

The patch changes only Runtime Contract / Health and Readiness, Terminal Reporting
Order, and Robustness Acceptance Checks. It adds these rules:

- Terminal health replaces the prior recoverable reason with the current terminal
  reason. Clean requested shutdown uses `requested`; grace expiry and fatal
  threshold use their specified runtime reasons.
- Safety termination and infrastructure failures use the selected primary reason
  under the existing shutdown precedence table. Safety suspension without pending
  shutdown or independent failure uses `safety_suspend`.
- Suspension with shutdown already pending uses the applicable shutdown mapping;
  safety diagnostics still retain the selected safety action.
- Internal terminal reason is recomputed as later causes change precedence.
  The health snapshot reflects causes known at construction time. No later cause
  resets a consumed health attempt or rewrites the already-attempted snapshot.
- Failed or skipped health publication does not imply persistence. Safety-reporting
  failures retain their existing exception to infrastructure escalation.

Independently determine whether this resolves the finding without introducing
contradictions. Do not assume the chosen mapping is sufficient because it is new.

## Expected Boundary

The runtime and compatibility specifications are normative. Operations guidance
must remain consistent with them. The v1 descriptor is an unchanged baseline;
v2 remains pending implementation. Preserve existing health/event/stderr attempt
budgets, cleanup diagnostics, terminal precedence, and the distinction between
persisted health, internal state, and final process exit. This is a focused spec
recheck, not implementation validation or a convergence run.

## Audit Questions

1. Does the new mapping determine `last_failure_reason` for clean interrupted
   shutdown, below-threshold adapter failure overlapping shutdown, grace expiry,
   fatal threshold, safety suspension/termination, gate evaluation/validation
   failure, and ownership/sink/cleanup failure?
2. Is it coherent with the completion table's successful-cycle identity and
   failure-count treatment, and with terminal reason precedence?
3. Are safety suspension with shutdown already pending, shutdown requested after
   suspension evidence, and subsequent ownership failure handled consistently
   without repeating terminal health publication?
4. Does a cause discovered during health writing, event reporting, or cleanup
   update only the appropriate internal state and remaining diagnostics, leaving
   the already-attempted health snapshot unchanged? Check ordinary versus safety
   reporting failure and acquisition failure's shared-health prohibition.
5. Do the acceptance cases cover the clarified field, persistence limits, and
   precedence exceptions without imposing additional reporting attempts?

Report only unresolved issues or new contradictions directly within this boundary,
with concrete citations, a reachable scenario, and the smallest correction. Do
not reopen unrelated design choices, require new architecture, or report missing
implementation of requirements expressly pending implementation.

## Specs To Check

- `inputs/specs/runtime-contract.md`: committed patched runtime specification.
- `inputs/specs/compatibility.md`: unchanged compatibility and proposed v2 rules.
- `inputs/docs/operations.md`: unchanged explanatory pending-revision guidance.
- `inputs/contracts/tickerd.runtime-capabilities.v1.json`: frozen baseline.

These exact snapshots and this notes file comprise the review packet.
`staging.json` binds them to their source commit and hashes. Review only this
packet; do not inspect source code, other audits, or unrelated repository files.

## Out Of Scope

Source edits, implementation, executable tests, commits, releases, Editor runs,
automatic retries, apply-back, full diagnostic sweeps, convergence, and polish.

## Execution and Authorization Scope

The user authorized committing the patch and staging a recheck. This packet is
prepared only: no client invocation or transmission occurs during staging. On an
authorized launch, the four named snapshots and these notes may be assembled with
Whetstone's standard reviewer instructions and output schema for OpenAI Codex.
No other repository contents or previous reports are part of the intended payload.

- Workflow: `audit-change`; profile: `consistency`.
- Model: `gpt-5.6-sol`, medium reasoning.
- One reviewer pass; 360-second timeout; no automatic retries or editing.
- Bundled client: `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`.
- Read-only reviewer sandbox; web search disabled by Whetstone.
- Live nested-client invocation uses required session-access escalation.
- Stop after the report or infrastructure failure; no automatic further pass.
