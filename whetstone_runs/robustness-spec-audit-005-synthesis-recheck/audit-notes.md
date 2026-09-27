# Tickerd Robustness Synthesis Re-Audit

## Change Intent

Perform one bounded reviewer-only consistency audit of the revised robustness
specifications after a direct synthesis of seven findings from earlier SOL 6,
Astra, and SOL 5.6 audits. Verify whether the revised contract resolves those
issues without creating contradictions within the same lifecycle, reporting,
capability, and acceptance boundaries. This is not a convergence run.

The implementation and installed v1 descriptor have not changed. The documents
explicitly describe a pending v2 target; missing implementation of these pending
requirements is not itself a finding in this spec audit.

## Expected Boundary

Tickerd remains a synchronous, service-agnostic runtime. Consumer adapters retain
domain behavior, side-effect policy, persistence, idempotency, and callback timeouts.
No concurrent callback or new scheduling architecture should be introduced.
Runtime and compatibility specifications are normative; operations guidance is
explanatory. The frozen v1 descriptor is a compatibility reference, not v2 authority.

## Findings to Recheck

1. Pending shutdown when an in-flight gate returns allow, suspend, terminate,
   an exception, or a malformed decision: verify result handling, terminal
   evidence, grace-expiry precedence, exit result, and ownership cleanup.
2. Stderr failure during safety reporting: verify it ends reporting only and
   preserves the selected safety action, including suspension maintenance.
3. Reporting-budget justification: independently check the exact compact JSON
   encoding, allowed values, worst-case UTF-8 length including LF, supported
   179/300-byte budgets, and rejection below the derived minimum. Check that
   fallback field omissions are explicit and consistent with evidence promises.
4. Adapter failure overlapping shutdown: check cycle classification, fatal count,
   retained successful-cycle identity, failure evidence, and reason/exit precedence.
5. Terminal reporting order: health before event construction, then stderr only
   when event evidence cannot be written. Check skipped failed/consumed attempts,
   later failures, merged safety/shutdown evidence, and bounded cleanup behavior.
6. V2 descriptor authority and inherited v1 guarantees: check explicit vocabulary,
   frozen v1 baseline, revised claims, and compatibility guidance. Do not assume
   the removed 512-byte proposal is a necessary reason for v2.
7. Acceptance checks for ownership loss during an active callback: verify rejected
   renewal suppresses subsequent calls, reporting and cleanup remain bounded, and
   the contract does not promise safe effects after expiry within a blocked call.

The synthesis added precedence tables, explicit reporting order, a concrete
compact encoding, v2 inheritance rules, and acceptance checks. Treat these as
claims to examine, not proof of resolution. Report unresolved issues or newly
introduced contradictions in these areas with concrete citations and the smallest
correction. Do not repeat a prior concern if the current text resolves it.

## Specs To Check

- `inputs/specs/runtime-contract.md`: revised normative runtime target.
- `inputs/specs/compatibility.md`: revised normative compatibility treatment.
- `inputs/docs/operations.md`: corresponding pending-revision operations guidance.
- `inputs/contracts/tickerd.runtime-capabilities.v1.json`: unchanged reference.

These are fresh frozen snapshots of the source files. `staging.json` records the
source paths and hashes. Review this packet only; do not inspect other audit runs
or source files outside the listed scope.

## Out Of Scope

- Spec edits, implementation, executable test changes, commits, or releases.
- Editor runs, automatic follow-up passes, source apply-back, or convergence claims.
- General code review, unrelated completeness/polish, or expansion of ownership.

## Execution and Nested-Client Authorization

The user explicitly approved sending the four named specification/document files
and audit notes to OpenAI Codex for review, and has now requested a re-audit after
the synthesis. This pass sends their revised frozen snapshots and this notes file,
assembled with Whetstone's standard reviewer instructions and output schema. No
additional repository contents are part of the payload.

- Model: `gpt-5.6-sol`; reasoning effort: medium.
- Client: bundled Codex CLI 0.158.0-alpha.2.1 at
  `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`.
- One `audit-change` reviewer pass, `consistency` profile, 360-second timeout.
- Read-only reviewer sandbox; web search disabled by Whetstone.
- Use the required execution escalation for nested CLI session access.
- Output is confined to this run root. Stop after the report or infrastructure
  failure; no automatic retry or Editor invocation.
