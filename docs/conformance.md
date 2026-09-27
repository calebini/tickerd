# Conformance

`tickerd` exposes a small helper suite for adapter smoke tests:

```python
from tickerd.conformance import AdapterComponents, assert_basic_adapter_conformance

def test_adapter_conforms():
    assert_basic_adapter_conformance(
        AdapterComponents(
            mode_reader=adapter,
            work_source=adapter,
            processor=adapter,
            reconciler=adapter,
        )
    )
```

The helper checks:

- startup produces a ready kernel snapshot
- one cycle can run
- cycle summaries include required identity and counter fields
- root causation semantics are present

Service repositories should add their own domain tests around ordering, persistence, idempotency, and side-effect blocking.

## Runtime v2 acceptance coverage

The reusable helper is an adapter smoke check, not certification of all runtime
behavior. The repository's runtime suite covers the v2 acceptance requirements:

| Contract area | Executable coverage |
| --- | --- |
| Mode-specific success, health recovery, exceptions, threshold reset | `tests/test_robustness.py` — adapter failures/recovery, mode matrix, failure-count tests |
| Shutdown boundaries, grace, gate result precedence, interrupted failures | `tests/test_robustness.py` — idle/call shutdown, gate matrix, repeated requests, real SIGTERM tests |
| Reconciliation checkpoint lifetime, retry, collapse, and partial batches | `tests/test_robustness.py` — checkpoint outcomes, restart/backward clock, post-reconciliation sink failure |
| Monotonic maintenance and publication timestamps | `tests/test_robustness.py` — idle cadence, completion anchors, immediate writes, clock jumps, health coalescing |
| Sink attempt budgets, safety exceptions, compact bytes, bounded normalization | `tests/test_robustness.py` — ordinary sink positions, all six compact encodings, hostile facts, suspension failures |
| Ownership, lease loss, and independent cleanup | `tests/test_robustness.py` — expiry, real contention, retained-traceback acquisition failure, release/handler failure |
| Public capability identity, fixed claim inventory, frozen v1, descriptor parity | `tests/contract/test_capabilities_v2.py` and existing capability tests |
| Provisional completion evidence and rollback, detailed stderr discriminators, malformed identifiers, shared sink validation | `tests/test_robustness.py` — corrective regression cases; `tests/contract/test_capabilities_v2.py` — prior-success preservation on failed publication |

Both `python -m pytest` and `PYTHONPATH=src python -m unittest discover -s tests -q`
run these checks. Pytest also discovers the legacy function tests wrapped by the
unittest class, so its test count includes those repeated executions. No live
reviewer or network service is required by the test suite.
