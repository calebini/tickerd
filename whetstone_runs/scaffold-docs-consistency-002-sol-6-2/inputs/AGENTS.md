# Tickerd Repository Guidance

- Start with the [README](README.md) and [high-level design](specs/HLD.md). Follow the [component standard](specs/repo-standard.md) for repo boundaries.
- Put runtime promises in the [runtime contract](specs/runtime-contract.md), cross-repo adoption promises in the [compatibility spec](specs/compatibility.md), machine-readable agreements in [contracts](contracts/), and operator and adapter guidance in [docs](docs/).
- Keep service-specific work, persistence, dispatch, and provider logic in consumer adapters. The kernel depends on protocols and generic types. Keep orchestration and concrete I/O at the package boundaries.
- When changing public compatibility, review the spec, root and packaged descriptors, [contract tests](tests/contract/), migration guidance, and release notes together. Keep the two copies of a live descriptor byte-identical and preserve frozen historical descriptors.
- Record selected work and validation in the [implementation plan](docs/implementation-plan.md). Use the [roadmap](docs/roadmap.md) for future work and [decision records](specs/decisions/) for significant choices. Follow the [work-tracking guide](docs/work-tracking.md) for evidence and handoffs.

## Checks

For docs changes, check edited links and run `git diff --check`. For runtime or
contract changes, run `python -m pytest` or the dependency-free command below,
and `ruff check src tests` when Ruff is available. Use the
[conformance coverage map](docs/conformance.md#runtime-v2-acceptance-coverage) to
choose focused checks and record limitations.

```sh
PYTHONPATH=src python -m unittest discover -s tests -q
```
