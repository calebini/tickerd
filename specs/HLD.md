# Tickerd High-Level Design

Tickerd is a reusable Python daemon kernel for Cortext services such as Kinflow
and Foreman. Each consuming service runs its own process and supplies its adapter
and configuration. Tickerd owns cadence, cycle execution, health, event reporting,
ownership, and shutdown. Consumers own work eligibility and meaning, persistence,
provider calls, side effects, and service-specific safety policy. See the
[component overview](overview.md) for scope and non-goals.

## Architecture and state

| Boundary | Responsibility |
| --- | --- |
| [Consumer protocols](../src/tickerd/protocols/__init__.py) | Define mode, discovery, processing, reconciliation, safety gate, ownership, and reporting interfaces. |
| [Runtime kernel](../src/tickerd/kernel.py) | Runs a cycle through the consumer protocols and maintains cycle identity, health state, and the reconciliation checkpoint. It depends on abstractions and generic types. |
| [Foreground runner](../src/tickerd/runner.py) | Composes the kernel, clock, lease, and sinks. It schedules work and maintenance, evaluates the safety gate, handles signals, and coordinates terminal reporting and cleanup. |
| [Operations backends](../docs/operations.md) | Publish health and events and provide singleton ownership. Consumers can supply their own implementations. |

Cycle counters, the last successful cycle identity, and the reconciliation
checkpoint are run-local. Owner metadata, health snapshots, and events are
published through their respective backends. Consumer adapters own durable
business state and must account for repeated or partially completed work.

## Runtime flow

The runner acquires ownership and publishes startup health. At each eligible
tick, it evaluates the safety gate before calling the adapter. An allowed cycle
reads the runtime mode, discovers bounded work, handles items according to the
mode, and runs due reconciliation. Completion publication updates health and
provides cycle evidence. During normal operation, health and heartbeat
maintenance have their own deadlines and run between synchronous calls and
during waits. During safety-stop suspension, the runner continues heartbeats
and stops periodic health writes after the terminal health attempt. See
[maintenance cadence](runtime-contract.md#maintenance-cadence).

Shutdown wakes waiting and stops new adapter calls after observation. A current
call can finish before terminal reporting and cleanup. The process supervisor
supplies any hard stop. The [runtime contract](runtime-contract.md) defines the
cadence, mode, lifecycle, precedence, reporting limits, and ownership guarantees.

## Compatibility and acceptance

- The [compatibility spec](compatibility.md) defines consumer promises and the [v2 capability descriptor](../contracts/tickerd.runtime-capabilities.v2.json) defines the machine-readable agreement. See the [migration guide](../docs/migration-v2.md) for upgrade instructions.
- The [runtime acceptance requirements](runtime-contract.md#robustness-acceptance-checks) and [compatibility tests](compatibility.md#compatibility-tests) define what to verify. The [conformance guide](../docs/conformance.md#runtime-v2-acceptance-coverage) maps requirements to tests.
- The [implementation plan](../docs/implementation-plan.md) records which revisions were reviewed and tested. The [scaffold adoption decision](decisions/0001-adopt-cortext-component-scaffold.md) records the scope of the repository changes.
