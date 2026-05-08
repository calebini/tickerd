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
