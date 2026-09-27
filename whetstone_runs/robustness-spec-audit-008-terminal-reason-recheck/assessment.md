# Terminal-reason recheck assessment

The single consistency pass completed with `needs_revision`: one major finding,
no blockers, minors, or nits. No source edits or additional reviewer calls were
performed. All snapshots still match commit `442278354f19ed2c604ecfa5be33a362975bb3d0`.

## Finding disposition

`fb_consistency_001` / `underspecified_terminal_reason_mapping`: agree. The patch
resolved preservation versus replacement of the earlier reason and specified
clean shutdown, grace expiry, threshold, and waiting suspension. It left safety
termination and infrastructure failures delegated to a precedence table that
orders categories without fixing their field values. This is a remaining part
of the original mapping gap, not a new architectural requirement.

Recommend replacing the remaining broad mapping row with runtime-owned literals
for explicit safety termination, gate evaluation failure, invalid gate result,
ownership acquisition/renewal/release failure, ordinary health/event sink failure,
and other cleanup failure. Use the existing priority and first-observed rules
to select the winning cause; keep consumer reason facts in detailed diagnostics.
Acceptance checks should enumerate those literals and their precedence, including
causes discovered after the health attempt. Preserve the existing one-shot
health publication, safety-reporting exception, and bounded cleanup diagnostics.

No patch has been applied. No other in-scope finding was returned; this does not
establish convergence or constitute another full diagnostic sweep.

## Model provenance discrepancy

The guarded launcher and runtime audit manifest specify `gpt-5.6-sol`. Whetstone's
Codex client passes that value explicitly using `--model` and fixes medium
reasoning. However, the generated feedback's reviewer object labels itself
`gpt-5`. That model-authored label is not authoritative invocation metadata and
does not establish that a different model was used. The client uses `--ephemeral`,
and no persisted matching session record was available to independently verify
backend routing. The discrepancy is recorded rather than silently correcting the
raw feedback or claiming independently verified model identity.

- [Raw report](change_audit/change_audit_report.md)
- [Raw feedback](change_audit/change_audit_feedback.json)
- [Runtime invocation manifest](change_audit/audit_manifest.json)
- [Snapshot verification and provenance note](completion-verification.json)
