"""End-to-end Crown 2 readings and common witnesses on a pinned Spectrum host."""
from itertools import combinations, product
import os
from pathlib import Path
import sys
import unittest

if __package__:
    from .composition import compose
    from .crown2 import join_path_evidence, path_observation
    from .poa_paths import warrior_path_report
    from .test_budget_observation import example
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from layers.Crown2.composition import compose
    from layers.Crown2.crown2 import join_path_evidence, path_observation
    from layers.Crown2.poa_paths import warrior_path_report
    from layers.Crown2.test_budget_observation import example


class CrownPathIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        host = Path(os.environ.get("CROWN2_SPECTRUM_ROOT", Path(__file__).resolve().parents[2])).resolve()
        if not (host / "poa_stitch.py").is_file():
            raise FileNotFoundError(f"Set CROWN2_SPECTRUM_ROOT to an assembled Spectrum host: {host}")
        sys.path.insert(0, str(host))
        try:
            import poa_stitch
            if Path(poa_stitch.__file__).resolve() != host / "poa_stitch.py":
                raise RuntimeError("Loaded PoA from a different Spectrum host")
            cls.native = warrior_path_report(poa_stitch, poa_stitch.load_sources(host))
        finally:
            sys.path.remove(str(host))
        cls.rows = cls.native["histories"]
        cls.readings = path_observation(cls.native)

    def test_warrior_reads_the_same_native_path_population(self):
        words = {"".join(events) for events in product("ABC", repeat=3)}
        self.assertEqual(set(self.rows), words)
        self.assertEqual(self.readings["histories"], len(words))
        warrior = self.readings["warrior"]
        self.assertEqual(warrior["per_history"], {w: self.rows[w]["uninterrupted"] for w in words})
        self.assertEqual(set(warrior["composite_preserved_after_loss"]), {
            w for w in words if self.rows[w]["composite_preserves_covector"] and not self.rows[w]["uninterrupted"]
        })
        self.assertTrue(warrior["per_history"]["BAA"])
        self.assertFalse(warrior["per_history"]["BCC"])
        self.assertIn("BCC", warrior["composite_preserved_after_loss"])
        self.assertNotIn("BAA", warrior["composite_preserved_after_loss"])

    def test_mirrors_fibres_and_body_refinements(self):
        # Enumerate pairs directly, independently of the implementation's fibre algorithm.
        rows = self.rows
        views = {
            "boundary": lambda w: rows[w]["endpoint"],
            "with_period_trace": lambda w: (rows[w]["endpoint"], rows[w]["period_trace"]),
            "with_switch_labels": lambda w: (rows[w]["endpoint"], rows[w]["ordered_word"]),
        }
        for name, view in views.items():
            with self.subTest(view=name):
                mixed = [(a, b) for a, b in combinations(rows, 2)
                         if view(a) == view(b) and rows[a]["uninterrupted"] != rows[b]["uninterrupted"]]
                reading = self.readings["mirrors"][name]
                self.assertIs(reading["sufficient"], not mixed)
                if mixed:
                    a, b = reading["mixed_pair"]
                    self.assertEqual(view(a), view(b))
                    self.assertNotEqual(rows[a]["uninterrupted"], rows[b]["uninterrupted"])
                else:
                    self.assertIsNone(reading["mixed_pair"])

        self.assertEqual(views["boundary"]("BAA"), views["boundary"]("BCC"))
        for name, relation in (("with_period_trace", "period_trace_relative_to_boundary"),
                               ("with_switch_labels", "switch_labels_relative_to_boundary")):
            self.assertNotEqual(views[name]("BAA"), views[name]("BCC"))
            for a, b in combinations(rows, 2):
                if views[name](a) == views[name](b):
                    self.assertEqual(views["boundary"](a), views["boundary"](b))
            self.assertEqual(self.readings["body"][relation], "strict_refinement")

    def test_joint_evidence_requires_one_preserving_history(self):
        boundary = self.rows["BAA"]["endpoint"]
        self.assertEqual(boundary, self.rows["BCC"]["endpoint"])
        self.assertEqual(self.rows["BCC"]["period_trace"], ["1", "1", "0", "1"])
        positive = join_path_evidence(self.native, self.readings, "BAA", "BAA")
        self.assertEqual(positive, {"status": "nonempty", "histories": ["BAA"]})
        negative = join_path_evidence(self.native, self.readings, "BAA", "BCC")
        self.assertEqual(negative, {"status": "empty", "histories": []})
        # The published report must give the same two answers as the helper.
        report = compose(self.native, example())
        self.assertEqual(report["joint_witnesses"], {"boundary_BAA_prefix_BAA": positive,
                                                     "boundary_BAA_prefix_BCC": negative},
                         "C2_JOINT_WITNESS_REPORT")

    def test_joint_evidence_reads_the_boundary_it_is_given(self):
        # AAA and BAA both preserve the covector and end at different points, so the boundary
        # supplied decides whether AAA can witness the AAA prefix.
        self.assertNotEqual(self.rows["AAA"]["endpoint"], self.rows["BAA"]["endpoint"])
        own = join_path_evidence(self.native, self.readings, "AAA", "AAA")
        self.assertEqual(own, {"status": "nonempty", "histories": ["AAA"]}, "C2_JOINT_WITNESS_BOUNDARY")
        other = join_path_evidence(self.native, self.readings, "BAA", "AAA")
        self.assertEqual(other, {"status": "empty", "histories": []}, "C2_JOINT_WITNESS_BOUNDARY")


if __name__ == "__main__":
    unittest.main()
