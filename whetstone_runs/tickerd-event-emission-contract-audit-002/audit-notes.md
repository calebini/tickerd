# Tickerd Event Emission Contract Audit Recheck Notes

## Change Intent

Tickerd adds a semantic event-summary policy for durable event streams:

- production default: `event_summary_mode=meaningful`
- debug/test opt-in: `event_summary_mode=verbose`

In `meaningful` mode, Tickerd suppresses only successful, idle, non-reconcile `cycle_summary` records where no items were scanned, processed, blocked, or failed.

## Boundary

This is a Tickerd-owned observability and storage concern. Service adapters, including Spine, should not own idle cycle filtering.

The change must not alter cycle execution, scheduling cadence, reconciliation decisions, work processing, retry behavior, health/readiness calculations, or failure propagation.

## Recheck Context

The first Whetstone audit found one major consistency issue:

> The runtime contract's never-suppress list omitted event-write failures even though the audit notes required configuration, preflight, ownership, and event-write failures to remain durable.

The spec was patched to say:

> configuration, preflight, ownership, and event-write failures surfaced through event sinks

## Audit Question

Does the updated `specs/runtime-contract.md` now consistently govern meaningful-event filtering and retained failure evidence within the stated boundary?
