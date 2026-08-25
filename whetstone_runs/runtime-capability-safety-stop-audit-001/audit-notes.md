# Tickerd Runtime Capability and Safety Stop Audit Notes

## Change Intent

Tickerd is adding a narrow, service-agnostic compatibility contract for downstream consumers that need exact-match runtime capability disclosure and a generic pre-cycle safety-stop substrate.

The capability identity under audit is:

```text
tickerd.runtime-capabilities.v1
```

## Boundary

Tickerd owns:

- runtime cadence
- event mechanics
- health/readiness transitions
- singleton ownership and heartbeat
- failure propagation and fatal-threshold behavior
- bounded durable event-file storage construction
- generic pre-cycle safety-stop lifecycle mechanics
- public capability identity and descriptor exposure

Consumers own:

- unsafe-condition definitions
- service-specific thresholds
- storage measurements
- domain reason codes
- ledger state
- work eligibility
- retries and domain reconciliation
- external side-effect authorization

Do not introduce Spine-specific names, SQLite concepts, notification semantics, delivery/provider behavior, ledger state, or reason-code catalogs into Tickerd.

## Safety Stop Contract Under Audit

A consumer-supplied safety gate must be evaluated before Tickerd lists work, reconciles, processes work, invokes a processor, or permits an external side effect.

Outcomes:

- `allow` continues normally.
- `suspend` transitions health to `DOWN` and not ready, emits terminal evidence, performs no discovery/reconciliation/processing/adapter calls, and stops further cycles until external termination.
- `terminate_nonzero` transitions health to `DOWN` and not ready, emits terminal evidence, releases ownership, and exits nonzero.

Gate exceptions fail closed as `terminate_nonzero`.

Safety-stop `suspend` is distinct from ordinary runtime mode `suspended`.

## Event Storage Contract Under Audit

The compatibility contract may preserve explicitly unbounded debug streams, but a capability claiming bounded durable file storage must provide a construction path that cannot accidentally omit:

- positive maximum bytes
- positive backup count
- deterministic rotation behavior
- explicit fail-closed or bounded behavior for a single oversized event record

## Audit Question

Do the affected Tickerd specs and machine-readable capability artifact define a precise, service-agnostic compatibility contract that can be implemented and tested without claiming behavior Tickerd does not own?
