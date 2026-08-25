# Tickerd Runtime Capability and Safety Stop Audit Recheck Notes

## Change Intent

Tickerd is adding `tickerd.runtime-capabilities.v1`, a service-agnostic compatibility contract and generic pre-cycle safety-stop substrate.

## Recheck Context

The first bounded audit preserved the boundary but returned two minor consistency findings:

1. Retry ownership wording was inconsistent. The specs now distinguish Tickerd-owned generic retry/backoff helper utilities from consumer-owned service retry semantics.
2. Safety-stop prose used the broad term "adapter calls" while the machine-readable contract listed narrower operations. The specs now use the shared term "governed adapter operation" and the JSON descriptor declares the exhaustive operation vocabulary.

## Boundary

Tickerd owns runtime cadence, event mechanics, health/readiness transitions, singleton ownership and heartbeat, failure propagation and fatal-threshold behavior, bounded durable event-file construction, generic pre-cycle safety-stop lifecycle mechanics, and public capability disclosure.

Consumers own unsafe-condition definitions, service thresholds, storage measurements, domain reason codes, ledger state, work eligibility, retries and domain reconciliation, and external side-effect authorization.

## Audit Question

Do the updated specs and machine-readable capability artifact now consistently define the `tickerd.runtime-capabilities.v1` boundary without terminology drift or capability overclaiming?
