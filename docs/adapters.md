# Adapter Guide

Adapters keep service behavior outside `tickerd`.

A small adapter usually implements four protocols:

- `ModeReader`
- `WorkItemSource`
- `WorkItemProcessor`
- `Reconciler`

Operational wiring supplies:

- `EventSink`
- `HealthSink`
- `LockBackend`

## Work Items

Return deterministic, bounded snapshots from `list_work_items`.

Use `WorkItem.item_id` as the stable public identifier passed through event records. Put service-specific data in `payload`.

## Processing

`process_work_item` receives `side_effects_allowed`.

Adapters must not perform external or lifecycle-advancing side effects when the flag is false. In `observe_only`, useful adapters often validate, render, audit, or dry-run the item and then return `ProcessResult.blocked("SIDE_EFFECTS_BLOCKED")`.

## Modes

Map service modes to:

- `active`
- `suspended`
- `observe_only`

Do not leak service-specific mode names into the kernel.

## Conformance

Future services can import:

```python
from tickerd.conformance import AdapterComponents, assert_basic_adapter_conformance
```

and call it from their own test suite with real adapter components.
