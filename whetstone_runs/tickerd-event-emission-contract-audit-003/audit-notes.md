# Tickerd Event Emission Contract Audit Recheck 003 Notes

## Change Intent

Tickerd adds `event_summary_mode=meaningful` as the production default to suppress only successful, idle, non-reconcile `cycle_summary` records. `event_summary_mode=verbose` remains available for per-tick test/debug evidence.

## Boundary

Filtering is Tickerd-owned and must not alter cycle execution, scheduling cadence, reconciliation decisions, work processing, retry behavior, health/readiness calculations, or failure propagation.

## Recheck Context

Whetstone audit 002 found that saying event-write failures are retained when "surfaced through event sinks" was inconsistent because event-sink write failures may be failures of that same sink.

The spec now separates the categories:

- configuration, preflight, and ownership failure records
- event-sink write failures, which must propagate through the sink failure path and must not be converted into suppressed or no-op events

## Audit Question

Does `specs/runtime-contract.md` now consistently govern meaningful-event filtering, mandatory retained evidence, and event-sink write failure handling inside the stated boundary?
