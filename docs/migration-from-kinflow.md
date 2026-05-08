# Migration From Kinflow

Kinflow should become a `tickerd` adapter, not the shape of the kernel.

## Move Into Kinflow Adapter

Kinflow should keep ownership of:

- reminder/domain models
- Kinflow environment variable names
- Kinflow persistence and migrations
- dispatch-specific reason codes
- provider/OpenClaw bindings
- WhatsApp or other channel behavior
- message rendering
- idempotency details
- Kinflow-specific health paths and deployment policy

## Move To tickerd

`tickerd` owns the reusable daemon ideas:

- tick cadence
- no burst catch-up
- collapsed reconcile cadence
- `trace_id`, `cycle_id`, `causation_id`
- health/readiness model
- JSONL event emission
- graceful shutdown
- fatal threshold handling
- singleton ownership protocol
- retry/backoff helpers
- runtime mode semantics
- conformance tests

## Suggested Kinflow Adapter Shape

Kinflow should provide:

- a `ModeReader` that maps Kinflow modes to `active`, `suspended`, or `observe_only`
- a `WorkItemSource` that selects due work items deterministically from Kinflow storage
- a `WorkItemProcessor` that performs Kinflow dispatch only when `side_effects_allowed=True`
- a `Reconciler` for Kinflow repair/read-only diagnostics
- service-specific event and health sinks if existing deployment contracts require them
- a lock backend matching Kinflow production ownership requirements

## Cutover

Run Kinflow as its own foreground daemon process using `tickerd`. Disable any legacy scheduler only after the Kinflow adapter passes its service tests and first successful full-cycle smoke.
