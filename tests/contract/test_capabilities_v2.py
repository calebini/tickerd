import hashlib
import json
import unittest
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

from tickerd.capabilities import RUNTIME_CAPABILITY_DESCRIPTOR, require_runtime_capability
from tickerd.config import TickerdConfig
from tickerd.events import ListEventSink
from tickerd.kernel import RuntimeKernel
from tickerd.types import ReconcileResult, RuntimeMode


class CapabilityTests(unittest.TestCase):
    def test_cycle_publication_contract_preserves_prior_success_on_health_failure(self):
        adapter = Mock()
        adapter.read_mode.return_value = RuntimeMode.ACTIVE
        adapter.list_work_items.return_value = []
        adapter.reconcile.return_value = ReconcileResult()
        events = ListEventSink()
        kernel = RuntimeKernel(
            TickerdConfig(),
            mode_reader=adapter,
            work_source=adapter,
            processor=adapter,
            reconciler=adapter,
            event_sink=events,
            trace_id="contract",
        )
        now = datetime(2026, 1, 1, tzinfo=UTC)
        kernel.startup(now)
        first = kernel.run_cycle(now, now)
        self.assertTrue(first["completion_committed"])
        second = kernel.run_cycle(now, now, defer_completion=True)
        self.assertFalse(second["completion_committed"])
        with self.assertRaises(OSError):
            kernel.finish_cycle(second, Mock(side_effect=OSError("unavailable")))
        self.assertFalse(second["completion_committed"])
        self.assertFalse(second["cycle_success"])
        self.assertEqual(kernel.health_snapshot(now).last_successful_cycle_id, first["cycle_id"])
        evidence = [x for x in events.records if x["event"] in ("cycle_summary", "health_transition")]
        self.assertTrue(evidence)
        self.assertTrue(all(x["provisional"] is True for x in evidence))

    def test_v2_descriptor_contract_and_frozen_v1(self):
        root = Path("contracts/tickerd.runtime-capabilities.v2.json").read_bytes()
        self.assertEqual(root, Path("src/tickerd/contracts/tickerd.runtime-capabilities.v2.json").read_bytes())
        desc = json.loads(root)
        expected = {
            "bounded_durable_event_file_storage",
            "cleanup_failure_evidence",
            "collapsed_reconciliation_cadence",
            "cooperative_shutdown",
            "cycle_completion",
            "cycle_identity",
            "failure_propagation_and_fatal_threshold",
            "generic_pre_cycle_safety_stop",
            "health_and_readiness_transitions",
            "maintenance_cadence",
            "meaningful_or_verbose_event_summaries",
            "ordinary_sink_failure_termination",
            "runtime_modes",
            "singleton_ownership_heartbeat",
            "terminal_reporting_bounds",
            "tick_cadence_no_burst_catchup",
        }
        self.assertEqual([x["id"] for x in desc["claims"]], sorted(expected))
        v1 = Path("contracts/tickerd.runtime-capabilities.v1.json").read_bytes()
        self.assertEqual(
            hashlib.sha256(v1).hexdigest(), "215f9aa6b54e6c0e6186796a55d78e1c5a270adc9b3ccefb433df5a3bb87b58b"
        )
        self.assertEqual(v1, Path("src/tickerd/contracts/tickerd.runtime-capabilities.v1.json").read_bytes())
        self.assertEqual(desc["safety_gate"], json.loads(v1)["safety_gate"])
        with self.assertRaises(ValueError):
            require_runtime_capability("tickerd.runtime-capabilities.v1")
        with self.assertRaises(TypeError):
            RUNTIME_CAPABILITY_DESCRIPTOR["capability_id"] = "bad"
