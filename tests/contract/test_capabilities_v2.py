import hashlib
import json
import unittest
from pathlib import Path

from tickerd.capabilities import RUNTIME_CAPABILITY_DESCRIPTOR, require_runtime_capability


class CapabilityTests(unittest.TestCase):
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
