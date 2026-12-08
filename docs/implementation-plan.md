# Tickerd Implementation Plan

The [HLD](../specs/HLD.md) links the design authorities. The
[work-tracking guide](work-tracking.md) describes how to maintain this plan.

## Scaffold adoption

The 2026-12-08 scaffold adoption adds repo guidance, an HLD, and delivery
tracking. The [adoption decision](../specs/decisions/0001-adopt-cortext-component-scaffold.md)
records the committed template reference and the scope requested by the
maintainer. Local links and heading anchors resolved, whitespace checks passed,
and the diff was confined to the requested documentation and README navigation.

The runtime baseline is the tagged v0.3.0 release below. The minimum-version
[Linux validation](#linux-validation) is recorded here. Other deployment
follow-ups are listed in the [roadmap](roadmap.md).

## Delivery history

On 2026-09-29, Tickerd v0.3.0 was tagged at
`5ea1e3d36bfedfc21f38f6ec58d742367a12c6f0` and published as a GitHub source
release. The [release notes](https://github.com/calebini/tickerd/releases/tag/v0.3.0)
record the runtime changes, migration requirements, and validation limits.

- The [final focused recheck](../whetstone_runs/robustness-spec-audit-009-canonical-reasons-recheck/assessment.md) found zero issues within its canonical terminal-reason scope. It used the runtime and compatibility spec snapshots at `1149d0ba400c35f698d06f368767405a2054a830` as inputs. The [diagnostic sweep assessment](../whetstone_runs/robustness-diagnostic-sweep-001/assessment.md) documents earlier findings.
- [Implementation commit `782459d`](https://github.com/calebini/tickerd/commit/782459d2fda757938d92815d67ed43d3d2fbfee9) delivered v2. After independent code review, [corrective commit `5ea1e3d`](https://github.com/calebini/tickerd/commit/5ea1e3d36bfedfc21f38f6ec58d742367a12c6f0) addressed completion evidence, stderr fields, malformed identifiers, and mismatched sinks.

## Release validation

The [conformance coverage map](conformance.md#runtime-v2-acceptance-coverage)
links requirements to executable checks. The results below distinguish the
pre-implementation review from checks of the released code.

| Requirement or scope | Performed evidence | Limits |
| --- | --- | --- |
| [Canonical terminal-reason mappings](../specs/runtime-contract.md#health-and-readiness) and their interaction with [terminal reporting](../specs/runtime-contract.md#terminal-reporting-order) at `1149d0ba` | [Focused spec assessment](../whetstone_runs/robustness-spec-audit-009-canonical-reasons-recheck/assessment.md) and [snapshot verification](../whetstone_runs/robustness-spec-audit-009-canonical-reasons-recheck/completion-verification.json). | Bounded review of the pre-implementation reason mappings and their interaction with precedence, reporting limits, and acceptance checks. |
| [Runtime acceptance checks](../specs/runtime-contract.md#robustness-acceptance-checks) and [capability compatibility](../specs/compatibility.md#compatibility-tests) at `5ea1e3d` | [Corrective commit](https://github.com/calebini/tickerd/commit/5ea1e3d36bfedfc21f38f6ec58d742367a12c6f0) records 100 pytest tests and 77 subtests passing, along with lint and whitespace checks. Coverage includes [runtime regressions](../tests/test_robustness.py) and [v2 contract tests](../tests/contract/test_capabilities_v2.py). | Local macOS validation. See [Linux validation](#linux-validation) for the later wheel checks. |
| Four corrective changes at `5ea1e3d` | The [release notes](https://github.com/calebini/tickerd/releases/tag/v0.3.0) record a bounded independent recheck with zero actionable findings in scope, plus 72 unittest tests, 7 focused tests, and 12 supplemental cases passing. | The recheck ran on macOS and excluded successor-health writes after ownership loss and shared-log rotation among competing processes. |

Consumer deployment evidence and outstanding qualification work belong in this
plan when selected from the [roadmap](roadmap.md).

### Linux validation

On 2026-12-08, the exact `v0.3.0` tag
(`5ea1e3d36bfedfc21f38f6ec58d742367a12c6f0`) was validated in a disposable
Linux ARM64 container with Debian 13.8, kernel 7.0.14-linuxkit, and CPython
3.11.18. The base image was
`python:3.11-slim@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34`.

| Requirement | Check and result |
| --- | --- |
| [Capability compatibility](../specs/compatibility.md#compatibility-tests) | Built `tickerd-0.3.0-py3-none-any.whl` from the tag and installed it offline with no dependencies in a fresh virtual environment. `pip check` passed. An isolated import resolved to the installed package, both descriptor files matched the tag, v2 advertised 16 claims, and the API rejected v1. |
| [Runtime acceptance checks](../specs/runtime-contract.md#robustness-acceptance-checks) | All 72 unittest tests passed against the installed wheel. Re-ran the three process integration tests explicitly. SIGTERM woke an idle runner and released its lock, drained only the in-flight call while holding ownership, and produced the specified grace-expiry exit. A competing process was denied the lock and left the active owner's metadata intact. |
| [Bounded durable file storage](../specs/runtime-contract.md#durable-file-event-storage) and [completion publication](../specs/runtime-contract.md#completion-publication) | A one-cycle smoke run used the file lock, bounded JSONL event sink, and JSON health sink. It persisted terminal health, retained the successful cycle ID, emitted completion evidence, and allowed lock reacquisition on exit. |

The wheel build used pip 24.0, setuptools 79.0.1, and wheel 0.48.0. The wheel
SHA-256 was
`21bd663ebb035b08678d9818893a97cb5c45403a78b5de29b678cc5b3aada760`.
The suite ran in a separate directory with the tagged tests and descriptor
fixtures. Only descriptor data was present under its `src/` directory, so
subprocesses also imported Tickerd from the wheel installation.

These results cover Linux ARM64 on the declared minimum Python version and
container-local storage. The production Python version, filesystem, and lease
topology still need deployment-specific checks if they differ.
