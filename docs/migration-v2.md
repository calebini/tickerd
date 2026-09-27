# Migrating to Tickerd v2

Version 0.3.0 implements `tickerd.runtime-capabilities.v2`. The package exposes
v2 only. A v1 exact-match request fails; keeping the historical v1 descriptor in
the distribution does not provide a v1 behavior path. Upgrade consumers explicitly:

```python
from tickerd import require_runtime_capability

require_runtime_capability("tickerd.runtime-capabilities.v2")
```

## Runtime changes

- Recoverable adapter exceptions and unsuccessful results degrade health, count
  once per failed cycle, and retain readiness below threshold. Successful complete
  cycles restore health and reset the count, including allowed no-work, blocked,
  observe-only, and runtime suspended cycles. Safety suspension runs no cycles.
- Ordinary sink or ownership failures stop further calls and exit nonzero. Do not
  expect the adapter retry threshold to recover a broken health or event sink.
- Shutdown wakes waits and stops between synchronous calls. An in-flight call may
  finish and partial effects remain. Grace expiry produces nonzero exit after
  the call returns; configure backend timeouts and a supervisor hard-stop budget.
- Reconciliation checkpoints are in memory per run, selected from cycle start,
  and advance only after all configured batches succeed. Adapters must tolerate
  repeated/partial effects after failure or restart. Tickerd stores no work cursor.
- Heartbeat and health intervals are active independently of ticks, using monotonic
  time. Writes remain serial; callback/backend latency must fit health and lease
  expiry margins. Successful writes schedule the next update from completion.
  Immediate health publication resets the health deadline. Metadata files replace
  their previous snapshot; maintenance does not add durable heartbeat events.
- Terminal health uses canonical reason literals from the runtime contract.
  `RunnerResult.reason` uses the same current primary reason. Custom shutdown text
  and consumer safety reasons belong to detailed evidence, not reason-code parsing.
  Clean requested shutdown returns `requested`, including bounded `max_cycles` runs.

## Configuration and custom backends

`terminal_stderr_max_bytes` must be at least 179, including LF. Each encoded reason
and facts value must fit `safety_reason_max_bytes`, which must be at least 2.
Defaults remain 4096 and 2048. Keep bounded durable event rotation configured.

Adapter, event, health, and lease call signatures are unchanged. Custom clocks now
provide `monotonic() -> float` (seconds) and `wait(seconds, wake_event) -> None`.
`wait` must return promptly when the supplied `threading.Event` is set. Wall-clock
adjustments must not affect `monotonic`. `SystemClock` supplies both operations;
deterministic test clocks should advance elapsed and wall time independently.

Create one runner and kernel per daemon run. `max_cycles` is a test/development
bound; if a safety suspension occurs in such a run, the runner requests shutdown
instead of waiting indefinitely. A normal run without a limit retains ownership
and maintains its heartbeat throughout safety suspension until shutdown or failure.

Lease implementations must reject renewal after ownership loss and make release
idempotent. Acquisition includes initial metadata publication and must clean up
partial ownership even while its exception is retained. If that cleanup also
fails, raise `tickerd.locks.AcquisitionCleanupError` with the original failure
chain so the runner can retain acquisition precedence and emit cleanup evidence.
No acquisition failure permits overwriting an active owner's health.

## Diagnostics and operator interpretation

The health attempt precedes terminal event construction. Each failed sink consumes
its terminal allowance and is not retried. Safety-reporting failures preserve the
selected safety action. Health may therefore retain an older persisted snapshot
when publication fails; consumers must still apply health staleness rules.

Collect process stderr. A failed terminal event permits one bounded fallback;
cleanup failure permits one additional bounded cleanup record unless stderr already
failed. Each record fits the configured stderr budget, so the combined upper bound
is twice that budget. Cleanup can change the final exit after the health snapshot
was attempted. The compact record may omit identity and consumer details; its
safety outcome need not equal the later process-exit reason.

Detailed reason normalization is implementation-defined within the contract.
This implementation inspects only exact built-in dict/list/tuple and JSON scalar
types: at most 128 nodes, depth 8, 32 entries per container, and 4096 characters per
string (also capped by the byte budget before encoding). Integers above 128 bits,
nonfinite floats, unsupported values, cycles, and deeper structures are omitted;
no consumer conversion or custom mapping methods are invoked. Omitted values use
`<omitted>`, invalid/oversized keys are skipped, and whole over-budget values become
`{}` or `""`. The terminal `truncated` flag records omission. Traversal retains
insertion order; consumers must not depend on detailed JSON byte identity.

## Validation

Run `PYTHONPATH=src python -m unittest discover -s tests -q`, or `python -m pytest`.
The suite includes deterministic-clock and injected-failure coverage, subprocess
SIGTERM/drain checks, real file-lock contention, partial-acquisition cleanup,
compact byte bounds, and descriptor parity. Consumer domain ordering, idempotency,
and deployment-specific callback/lease timing still require service tests.
