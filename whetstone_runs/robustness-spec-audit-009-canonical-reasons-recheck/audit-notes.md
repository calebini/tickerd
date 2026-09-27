# Tickerd Canonical Terminal Reasons Re-Audit

## Change Intent

Perform one bounded reviewer-only SOL 5.6 consistency pass on the explicit terminal
reason mappings. The preceding focused recheck found one major issue: safety and
infrastructure outcomes delegated to a precedence table that selected categories
without defining exact `last_failure_reason` values.

The new patch changes only Runtime Contract / Health and Readiness and Robustness
Acceptance Checks. It replaces the remaining broad row with runtime-owned literals
for explicit safety termination, gate-call exceptions, invalid returned decisions
(including validation exceptions), acquisition and initial metadata failure,
renewal/lost ownership, release, ordinary health/event sink failure, and other
cleanup failure. It states that existing precedence and first-observed ordering
select the cause before the literal is assigned. A single failure is classified
by its failed operation, and consumer text cannot replace or extend these values.

Independently determine whether the exact mappings resolve the finding without
introducing contradictions. Do not assume the patch is sufficient.

## Expected Boundary

The runtime and compatibility specifications are normative; operations guidance
must agree. The v1 descriptor is a frozen baseline. The entire robustness revision
remains pending v2 implementation. Preserve the existing shutdown precedence,
first-observed tie-break, safety-reporting exception, successful-cycle identity,
failure counters, one-shot health publication, bounded cleanup diagnostics, and
compact stderr encodings. No runtime code is part of this review.

## Audit Questions

1. Does every terminal condition in the mapping have an exact expected
   `last_failure_reason`, including explicit safety termination, gate evaluation
   versus validation failure, acquisition metadata failure, lost ownership,
   release, ordinary sink failures, and other cleanup?
2. Do operation classification and first-observed selection remain coherent for
   acquisition followed by cleanup failure, release versus generic cleanup,
   multiple infrastructure failures, and failure overlapping requested shutdown?
3. Are consumer safety reasons, custom shutdown text, and exception messages kept
   separate from canonical field values without losing required bounded evidence?
4. Do later causes update internal state under the existing rules without
   rewriting a consumed health snapshot, retrying a failed sink, or escalating
   safety-reporting failures as ordinary infrastructure failure?
5. Do acceptance checks provide exact expectations for these cases while leaving
   compact stderr record formats and their existing byte budgets unchanged?

Report only unresolved issues or newly introduced contradictions in this boundary,
with concrete citations, a reachable scenario, and the smallest correction.
Do not reopen unrelated settled design choices, add architecture, or report
missing implementation of expressly pending requirements.

## Specs To Check

- `inputs/specs/runtime-contract.md`: committed patched runtime target.
- `inputs/specs/compatibility.md`: unchanged compatibility and proposed v2 rules.
- `inputs/docs/operations.md`: unchanged explanatory pending-revision guidance.
- `inputs/contracts/tickerd.runtime-capabilities.v1.json`: frozen baseline.

Review only these exact snapshots and this notes file. The source commit and
hashes are in `staging.json`. Do not inspect code, prior runs, or unrelated files.

## Out Of Scope

Source edits, implementation, executable tests, commits, releases, Editor runs,
automatic retries, apply-back, full diagnostic sweeps, convergence, and polish.

## Execution and Payload Authorization

The user explicitly requested: "Let's commit and re-audit." This authorizes this
one focused follow-up pass on the newly committed patch, continuing the previously
approved SOL 5.6 reviewer-only workflow. The files permitted in the OpenAI Codex
payload are the four named snapshots above and this new audit-notes file, assembled
with Whetstone's standard reviewer instructions and output schema. No other
repository contents or prior reports are included in the intended payload.

- Workflow `audit-change`; profile `consistency`.
- Model `gpt-5.6-sol`, medium reasoning; one pass, 360-second timeout, no retries.
- Bundled client `/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex`.
- Read-only reviewer sandbox; web search disabled by Whetstone.
- Live nested-client invocation uses required session-access escalation.
- Stop after the report or infrastructure failure; no editing or further pass.

The configured model is recorded by the runner. Any generated reviewer identity
is self-reported metadata, not independent evidence of backend routing.
