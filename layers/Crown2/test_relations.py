"""Specification of the finite relations used by the Crown 2 layer.

Mirrors of Whole Trajectories (V4XP5), M1 and §5, distinguishes fibre
constancy from the existence of one history satisfying every obligation at
the same root. M6 (§8) additionally requires transport and rooted lifting.
The tests below cover only the finite fibre and common-history premises
applicable on one given class. They do not establish M6 across systems.

Warrior III (UJNKM), §VI, C3–C4, gives the A,B,A histories with seam labels
(0,0), (1,0), (1,-1), admission label zero, and membership words (1,1),
(0,1), (0,0). Returning to the same endpoint or total cannot erase an
earlier measured loss. The seam function receives ordered seam identifiers
and measured memberships for ONE history. Missing evidence leaves an
unknown unless an observed loss already refutes persistence.

Body IV (NWRKC), N1 and F-e (§§3,5), compares two partitions of the SAME
cases. Relabelling alone is equivalence. Strict refinement retains every
old distinction and makes another one. This tests the finite order of
channels, without drawing a conclusion about recognition or consciousness.

All operations use an explicit nonempty population with a class name, one
root and history IDs. An input outside its scope is an error. A positive
factorisation requires complete supplied observation and reference tables.
A measured mixed pair refutes it. A definite common history is sufficient
for existence, and an empty intersection of the possible sets proves
absence. Other incomplete joint evidence is unknown.
"""

import unittest

if __package__:
    from .relations import Channel, HistoryClass, common_history, compare_channels, fibre_sufficiency, ordered_seam_witness
else:
    from relations import Channel, HistoryClass, common_history, compare_channels, fibre_sufficiency, ordered_seam_witness


class FiniteRelationsTests(unittest.TestCase):
    def setUp(self):
        self.scope = HistoryClass("A,B,A", "A", ("good", "bad", "cancel"))

    def channel(self, **values):
        return Channel(self.scope, values)

    def test_ordered_loss_return_missing_and_invalid_evidence(self):
        ids = ("depart", "cross", "return")
        self.assertIs(ordered_seam_witness(ids, dict.fromkeys(ids, True)), True)
        self.assertIs(ordered_seam_witness(ids, dict(zip(ids, (1, 0, 1)))), False)
        self.assertIs(ordered_seam_witness(ids, {"cross": False}), False)
        self.assertIsNone(ordered_seam_witness(ids, {"return": True}))
        self.assertIsNone(ordered_seam_witness((), {}))
        for seams, observations in [
            (("same", "same"), {}), (ids, {"foreign": False}),
            (ids, {"depart": False, "cross": "missing"}), ({"x", "y"}, {}),
        ]:
            with self.subTest(seams=seams, observations=observations):
                with self.assertRaises(ValueError):
                    ordered_seam_witness(seams, observations)

    def test_published_warrior_histories(self):
        labels = {"good": (0, 0), "bad": (1, 0), "cancel": (1, -1)}
        words = {h: tuple(label == 0 for label in seq) for h, seq in labels.items()}
        seams = ("A-to-B", "B-to-A")
        verdicts = Channel(self.scope, {
            h: ordered_seam_witness(seams, dict(zip(seams, word)))
            for h, word in words.items()
        })
        self.assertEqual(dict(verdicts.values), {"good": True, "bad": False, "cancel": False})
        totals = Channel(self.scope, {h: sum(seq) for h, seq in labels.items()})
        result = fibre_sufficiency(totals, verdicts)
        self.assertIs(result.sufficient, False)
        self.assertEqual(set(result.mixed_pair), {"good", "cancel"})
        complete = fibre_sufficiency(Channel(self.scope, words), verdicts)
        self.assertIs(complete.sufficient, True)
        self.assertIsNone(complete.mixed_pair)

    def test_fibre_needs_independent_targets_and_coverage(self):
        view = self.channel(good="a", bad="a", cancel="b")
        self.assertIsNone(fibre_sufficiency(view, self.channel(good=True, cancel=False)).sufficient)
        missing_view = self.channel(good="a", bad=None)
        self.assertIsNone(fibre_sufficiency(missing_view, self.channel(good=True, bad=True, cancel=True)).sufficient)
        refuted = fibre_sufficiency(view, self.channel(good=True, bad=False))
        self.assertIs(refuted.sufficient, False)
        self.assertEqual(set(refuted.mixed_pair), {"good", "bad"})
        self.assertIs(fibre_sufficiency(view, self.channel(good=False, bad=False, cancel=True)).sufficient, True)

    def test_refinement_is_directional_and_invariant_under_recoding(self):
        fine = self.channel(good="X", bad="Y", cancel="Z")
        old = self.channel(good="A", bad="A", cancel="B")
        relabelled = self.channel(good=25, bad=25, cancel=17)
        crossed = self.channel(good="A", bad="B", cancel="A")
        self.assertEqual(compare_channels(fine, old), "strict_refinement")
        self.assertEqual(compare_channels(old, fine), "coarser")
        self.assertEqual(compare_channels(old, relabelled), "equivalent")
        self.assertEqual(compare_channels(old, crossed), "incomparable")
        self.assertEqual(compare_channels(old, self.channel(good=25, bad=25)), "unknown")

    def test_join_distinguishes_split_witnesses_from_a_common_one(self):
        p = self.channel(good=True, bad=False, cancel=None)
        q = self.channel(good=False, bad=True, cancel=False)
        split = common_history(self.scope, [p, q])
        self.assertEqual((split.status, split.history_ids), ("empty", ()))
        shared = common_history(self.scope, [p, self.channel(good=True, bad=False)])
        self.assertEqual((shared.status, shared.history_ids), ("nonempty", ("good",)))
        undecided = common_history(self.scope, [p, self.channel(good=False, cancel=True)])
        self.assertEqual((undecided.status, undecided.history_ids), ("unknown", ()))
        with self.assertRaises(ValueError):
            common_history(self.scope, [])
        with self.assertRaises(ValueError):
            common_history(self.scope, [q, self.channel(good="yes")])

    def test_scope_alignment_and_frozen_coverage(self):
        full = self.channel(good=True, bad=False, cancel=True)
        for scope in (HistoryClass("A,B,A", "B", self.scope.history_ids),
                      HistoryClass("other", "A", self.scope.history_ids),
                      HistoryClass("A,B,A", "A", ("good", "bad", "new"))):
            foreign = Channel(scope, {"good": True})
            for run in (lambda: fibre_sufficiency(full, foreign),
                        lambda: compare_channels(full, foreign),
                        lambda: common_history(self.scope, [full, foreign])):
                with self.subTest(scope=scope):
                    with self.assertRaises(ValueError):
                        run()
        for ids in ((), ("a", "a"), "abc"):
            with self.assertRaises(ValueError):
                HistoryClass("finite", "root", ids)
        with self.assertRaises(ValueError):
            self.channel(foreign=True)
        with self.assertRaises(ValueError):
            self.channel(good=[])
        external = {"bad": False}
        observation = Channel(self.scope, external)
        external["bad"] = True
        self.assertIs(observation.values["bad"], False)
        reordered = HistoryClass("A,B,A", "A", ("bad", "cancel", "good"))
        self.assertEqual(self.scope, reordered)


if __name__ == "__main__":
    unittest.main()
