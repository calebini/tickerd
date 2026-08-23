# Tickerd Event Emission Contract Audit Notes

## Change Intent

Tickerd currently emits a durable `cycle_summary` event for every daemon cycle. A one-second idle worker can therefore grow JSONL event storage even when no work, reconciliation, health transition, failure, or other operator-significant activity occurred.

The proposed sustaining fix adds a semantic event-summary policy:

- production default: `event_summary_mode=meaningful`
- debug/test opt-in: `event_summary_mode=verbose`

In `meaningful` mode, Tickerd suppresses only successful, idle, non-reconcile `cycle_summary` records where no items were scanned, processed, blocked, or failed.

## Boundary

This is a Tickerd-owned observability and storage concern. Service adapters, including Spine, should not own idle cycle filtering.

The change must not alter:

- cycle execution
- scheduling cadence
- reconciliation decisions
- work processing
- retry behavior
- health/readiness calculations
- failure propagation

## Evidence That Must Remain Durable

The contract must retain:

- startup events
- shutdown events
- health/readiness transitions
- reconciliation evidence, even with no work items
- scanned, processed, blocked, or failed work summaries
- worker or adapter failure events
- fatal runner events
- configuration, preflight, ownership, and event-write failures

## Retention Control

Semantic filtering is not the only control. Durable file event sinks also need a bounded retention policy, with deployment examples such as logrotate.

## Audit Question

Is the updated `specs/runtime-contract.md` precise enough to govern the implementation and downstream service adoption without hiding meaningful operator evidence or changing daemon behavior?
