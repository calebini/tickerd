# Tickerd Shutdown Fallback Clarification Re-Audit

## Change Intent

Run one bounded reviewer-only SOL 5.6 consistency pass on the current spec after
the latest shutdown-fallback clarification. The prior re-audit reported one major
finding: compact stderr had no truthful outcome for timely requested shutdown.
The latest patch states that an ordinary sink failure changes shutdown to nonzero
termination before fallback evidence is constructed, and adds an acceptance case.

Independently determine whether that clarification resolves the finding without
introducing a contradiction. Do not assume it succeeds or that a new enum value
is required. This is a spec audit, not a convergence run or implementation review.

## Expected Boundary

Review the current runtime and compatibility specs and their corresponding
operations guidance. The v1 capability descriptor is an unchanged baseline.
The v2 target remains pending implementation. Tickerd remains synchronous and
service-agnostic; adapter domain logic and callback timeouts remain consumer-owned.

The only source changes since re-audit 005 are in Runtime Contract / Terminal
Reporting Order and Robustness Acceptance Checks. The intended behavior is:

- Reapply failure precedence after each reporting failure and before subsequent
  evidence is constructed.
- An ordinary event-sink failure during requested shutdown causes nonzero exit,
  so fallback uses `runtime_stop` / `terminate_nonzero`.
- Successful ordinary shutdown with written event evidence has no stderr fallback.
- Safety-stop reporting preserves its selected action and existing special rules.
- No new compact outcome is added; the derived maximum remains 179 bytes with LF.

## Audit Questions

1. Is the reachable requested-shutdown fallback path now defined consistently
   across ordinary sink failures, terminal reporting order, and shutdown precedence?
2. Are health-success/event-failure, health-failure/event-success, both-failed, and
   both-successful shutdown cases coherent without retries or false zero outcomes?
3. Do safety-stop reporting failures, pending shutdown, and ownership cleanup
   retain their existing semantics without inheriting ordinary sink escalation?
4. Does the unchanged compact encoding cover all reachable fallback outcomes and
   still support the derived 179-byte bound?
5. Does the added acceptance case test the clarified behavior, with no conflict
   with the existing bounded-reporting and lifecycle acceptance checks?

Report only unresolved issues or new contradictions within this boundary, with
concrete citations and the smallest correction. Do not reopen unrelated settled
scope, add architecture, or report missing implementation of pending requirements.

## Specs To Check

- `inputs/specs/runtime-contract.md`: current patched normative runtime target.
- `inputs/specs/compatibility.md`: normative compatibility and future v2 authority.
- `inputs/docs/operations.md`: explanatory pending-revision guidance.
- `inputs/contracts/tickerd.runtime-capabilities.v1.json`: frozen baseline only.

These are fresh snapshots; `staging.json` binds the source paths and hashes.
Review only this packet, not other audit runs or repository files.

## Out Of Scope

Source edits, runtime fixes, executable tests, commits, releases, Editor runs,
automatic retries, source apply-back, full convergence, and unrelated polish.

## Execution and Payload Scope

The user requested this further SOL 5.6 re-audit after authorizing the clarification
patch. Prior turns explicitly approved transmission of the same named spec files
and audit notes to OpenAI Codex. This request uses the latest frozen versions and
this new notes file. These four snapshots and notes, assembled with Whetstone's
standard reviewer instructions and output schema, are the entire review payload.

- Model `gpt-5.6-sol`, medium reasoning, `consistency` profile.
- One `audit-change` reviewer pass; timeout 360 seconds.
- Bundled Codex CLI 0.158.0-alpha.2.1 at
  `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`.
- Read-only reviewer sandbox; web search disabled by Whetstone.
- Required execution escalation for nested-client session access.
- Stop after the report or infrastructure failure; no automatic editing or rerun.
