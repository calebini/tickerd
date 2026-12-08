# tickerd Overview

## Purpose

`tickerd` provides a reusable daemon kernel for Cortext services that need deterministic ticking, bounded work execution, health/readiness reporting, singleton ownership, and structured event emission.

## Product Promise

Bring a small adapter and config; get a deterministic, durable ticker daemon.

## Scope

The package owns service-agnostic runtime behavior:

- tick cadence and overrun behavior
- reconcile cadence
- cycle identity
- runtime mode semantics
- side-effect permission handoff
- readiness and health snapshot model
- event shape
- graceful shutdown
- fatal threshold behavior
- generic retry/backoff helper utilities; consumers own service retry semantics
- singleton ownership interfaces and local implementations
- generic pre-cycle safety-stop mechanics
- versioned runtime capability disclosure

## Non-Goals

`tickerd` does not own:

- service domain models
- service persistence schemas
- provider integrations
- dispatch semantics
- service-specific failure reason catalogs
- a global scheduler for multiple services
- service-specific safety thresholds or unsafe-condition definitions

Kinflow, Foreman, and future Cortext services adopt `tickerd` by providing adapters.

## Vocabulary

The kernel uses generic vocabulary:

- work item
- item_id
- items_scanned
- items_processed
- items_blocked
- items_failed
- active
- suspended
- observe_only

Adapters may map these terms to service-specific concepts at their boundary.
