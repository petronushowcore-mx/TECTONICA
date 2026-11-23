"""Run inside an assembled Spectrum host with its pinned layers available."""
from itertools import product
import json
from pathlib import Path
import unittest

import poa_stitch

if __package__:
    from .poa_paths import warrior_path_report
else:
    from poa_paths import warrior_path_report


class WarriorPathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        host = Path(poa_stitch.__file__).resolve().parent
        cls.data = poa_stitch.load_sources(host)
        cls.report = warrior_path_report(poa_stitch, cls.data)

    def test_native_observation_identifies_the_same_endpoint(self):
        histories = self.report["histories"]
        self.assertEqual(set(histories), {"".join(w) for w in product("ABC", repeat=3)})
        self.assertEqual(self.report["witness_pair"], ["BAA", "BCC"])
        self.assertEqual(json.loads(json.dumps(self.report)), self.report)
        for word, path in histories.items():
            row = poa_stitch.history_record(self.data, word)
            cycle, costs = poa_stitch.observe(row, "final_cycle_cost")
            basis = self.data.certificate["model"]["homology_basis"]
            self.assertEqual(path["endpoint"]["cycle"],
                             [[basis[i], coefficient] for i, coefficient in cycle])
            self.assertEqual(path["endpoint"]["cumulative_costs"], list(costs))
            self.assertEqual(path["history_id"], word)
            self.assertEqual(path["ordered_word"], list(word))
            self.assertEqual(path["event_preserves_covector"], row["P_eta_membership"])
            self.assertEqual(path["uninterrupted"], row["P_eta_uninterrupted"])
            self.assertEqual(path["composite_covector_pullback"], row["composite_covector_pullback"])
            self.assertEqual(path["prefix_composite_preserves_covector"][-1],
                             row["P_eta_composite_admitted"])
        self.assertEqual(histories["BAA"]["endpoint"], histories["BCC"]["endpoint"])
        self.assertTrue(self.report["same_endpoint"])
        self.assertTrue(self.report["same_composite_map"])

    def test_restored_composite_and_continuous_preservation(self):
        continuous, restored = (self.report["histories"][w] for w in ("BAA", "BCC"))
        self.assertEqual(continuous["period_trace"], ["1", "1", "1", "1"])
        self.assertEqual(restored["period_trace"], ["1", "1", "0", "1"])
        self.assertEqual(continuous["event_preserves_covector"], [True, True, True])
        self.assertEqual(restored["event_preserves_covector"], [True, False, False])
        self.assertEqual(continuous["prefix_composite_preserves_covector"], [True, True, True])
        self.assertEqual(restored["prefix_composite_preserves_covector"], [True, False, True])
        self.assertTrue(continuous["composite_preserves_covector"])
        self.assertTrue(restored["composite_preserves_covector"])
        self.assertTrue(continuous["uninterrupted"])
        self.assertFalse(restored["uninterrupted"])

    def test_native_fibre_decision_cannot_recover_the_path_predicate(self):
        self.assertFalse(self.report["good_factors_through_endpoint"])
        decisions = self.report["endpoint_fibre_decisions"]
        self.assertEqual(set(decisions), set(self.report["histories"]))
        self.assertEqual(decisions["BAA"], "insufficient observation")
        self.assertEqual(decisions["BCC"], "insufficient observation")


if __name__ == "__main__":
    unittest.main()
