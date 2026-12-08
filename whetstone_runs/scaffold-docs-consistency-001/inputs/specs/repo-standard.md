# Tickerd Component Repository Standard

Tickerd adopts the Cortext Python component conventions incrementally. The
[adoption decision](decisions/0001-adopt-cortext-component-scaffold.md) records
the template baseline and scope.

| Location | Responsibility |
| --- | --- |
| [README](../README.md) and [agent guidance](../AGENTS.md) | Orient contributors and identify repository checks. |
| [HLD](HLD.md) and supporting specs | Define the design and link each detailed behavioral promise to its authority. |
| [Contracts](../contracts/) | Hold versioned, machine-readable interoperability agreements. |
| [Docs](../docs/) | Explain adoption, operation, and project workflow. |
| [Source](../src/tickerd/) and [protocols](../src/tickerd/protocols/) | Implement Tickerd and expose the typed adapter interfaces. |
| [Tests](../tests/), [contract tests](../tests/contract/), and [examples](../examples/) | Verify behavior and compatibility, and demonstrate consumer wiring. |
| [Audit records](../whetstone_runs/) | Preserve the inputs, reports, and limits of past reviews. |

## Dependency boundaries

Keep the kernel independent of concrete storage, filesystem, network, and provider
adapters. The foreground runner composes runtime components, while concrete
backends own I/O. Preserve existing public import paths. Use named modules for
real responsibilities and introduce new directories when they improve those
boundaries.

## Interoperability

Maintain public compatibility in the [compatibility spec](compatibility.md),
relevant [contracts](../contracts/), and [contract tests](../tests/contract/).
Update migration guidance and release notes when consumer behavior changes.
The [work-tracking guide](../docs/work-tracking.md) defines where design decisions,
execution status, and verification evidence belong.
