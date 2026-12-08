# Tickerd Work Tracking

The [README](../README.md) is the entry point for contributors. The
[HLD](../specs/HLD.md) explains the design and links to the specs and contracts
that own detailed promises. [AGENTS.md](../AGENTS.md) gives working instructions
and points to the [repository standard](../specs/repo-standard.md).

## Plan, roadmap, and decisions

- Use the [implementation plan](implementation-plan.md) for selected work, ordered steps, progress, blockers, and completion evidence. Record the outcome, scope, acceptance references, decisions that need input, and next action.
- Use the [roadmap](roadmap.md) for prospective work and its intended outcomes. When an item is selected, link it to the implementation plan and track delivery there.
- Use [decision records](../specs/decisions/) for meaningful choices, including the context, rationale, and consequences. Link them from the HLD or plan as appropriate.
- Keep any handoff in the plan or link a short companion while it is active. Move lasting decisions and evidence into their durable records before retiring the handoff. Keep retained audit evidence in [whetstone_runs](../whetstone_runs/).

## Review and validation

For design changes, record the exact revision reviewed, the review scope and
disposition, and any explicit approval before implementing the affected design.
Use a commit and paths or retained snapshots to identify the reviewed material.
Track design review, implementation authorization, and release authorization
separately where each applies.

Link the relevant spec requirement or contract claim to a check, the revision
tested, the outcome, and remaining limits. Distinguish planned checks from
completed results and runtime conformance from validation in a consumer's
deployment. The [conformance guide](conformance.md#runtime-v2-acceptance-coverage)
maps runtime requirements to executable checks. The implementation plan records
which checks were performed and where their results are available.
