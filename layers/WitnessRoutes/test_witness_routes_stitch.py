"""Acceptance tests for the finite Spectrum adapter."""
from dataclasses import replace
from fractions import Fraction as F
from itertools import product
import unittest

from layers.WitnessRoutes.witness_routes_stitch import (
    Charge, Reading, Scope, Witness, drift_components, possible_answers,
    receive, renew_witness,
)


class WitnessRoutesTests(unittest.TestCase):
    def setUp(self):
        self.long = ("Y5", "Y4", "Y3", "Y2", "Y1", "X1", "X2", "X3")
        self.short = ("Y5", "Y4", "Y3", "Y2", "X2", "X3")
        self.scope = Scope("operator-1", "e0", "scale-0", "X3")
        self.a = Reading(self.scope, 2, self.long, 1)
        self.b = Reading(self.scope, 2, self.short, 0)
        self.edges = {edge: Charge(F(1), 1) for path in (self.long, self.short)
                      for edge in zip(path, path[1:])}
        self.cases = [({self.long: a, self.short: b}, abs(a - b))
                      for a, b in product(range(2), repeat=2)]

    def read(self, readings=None, edges=None, generations=frozenset({2}),
             budget=F(12), deadline=12):
        return receive(self.scope, (self.a, self.b) if readings is None else readings,
                       self.edges if edges is None else edges, generations, budget, deadline)

    def test_single_joint_and_duplicate(self):
        for a, b in product(range(2), repeat=2):
            first, second = replace(self.a, value=a), replace(self.b, value=b)
            for replies, answers in (((first,), {0, 1}), ((second,), {0, 1}),
                                     ((first, second), {abs(a - b)})):
                record, _, _ = self.read(replies)
                self.assertEqual(possible_answers(self.cases, record), answers)
        record, _, _ = self.read((self.b, self.b))
        self.assertEqual(possible_answers(self.cases, record), {0, 1})

    def test_joint_prefix_limits(self):
        self.assertEqual(self.read()[1:], (F(12), 12))
        self.assertEqual(self.read((self.a,), budget=11, deadline=11)[1:], (F(7), 7))
        self.assertEqual(self.read((self.b,), budget=11, deadline=11)[1:], (F(5), 5))
        for limits, error in (({"budget": 11}, "READ_BUDGET"),
                              ({"deadline": 11}, "READ_DEADLINE")):
            with self.assertRaisesRegex(ValueError, error):
                self.read(**limits)

    def test_limits_must_be_nonnegative_exact_numbers(self):
        for invalid in (float("nan"), float("inf"), True, -1):
            with self.subTest(budget=invalid), self.assertRaisesRegex(ValueError, "READ_BUDGET_LIMIT"):
                self.read(budget=invalid)
            with self.subTest(deadline=invalid), self.assertRaisesRegex(ValueError, "READ_DEADLINE_LIMIT"):
                self.read(deadline=invalid)
        with self.assertRaisesRegex(ValueError, "READ_DEADLINE_LIMIT"):
            self.read(deadline=F(12))
        self.assertEqual(self.read(budget=F(12), deadline=12)[1:], (F(12), 12))

    def test_scope_and_permission(self):
        for readings, error in (
            ((), "EMPTY_RECORD"),
            ((replace(self.a, scope=replace(self.scope, epoch="e1")),), "READ_SCOPE"),
            ((replace(self.a, scope=replace(self.scope, scale="other")),), "READ_SCOPE"),
            ((replace(self.a, generation=1),), "READ_SCOPE"),
            ((replace(self.a, path=self.long[:-1]),), "RECEIVER"),
        ):
            with self.assertRaisesRegex(ValueError, error):
                self.read(readings)
        edges = self.edges.copy()
        del edges[("Y2", "X2")]
        with self.assertRaisesRegex(ValueError, "READ_PERMISSION"):
            self.read(edges=edges)

    def test_generations_require_exact_integers(self):
        reading = replace(self.a, generation=1)
        self.assertEqual(self.read((reading,), generations={1})[0], ((reading.path, reading.value),))
        for invalid in (True, 1.0, F(1)):
            with self.subTest(generation=invalid):
                with self.assertRaisesRegex(ValueError, "^READ_SCOPE$"):
                    self.read((replace(reading, generation=invalid),), generations={1})
                with self.assertRaisesRegex(ValueError, "^READ_APPROVED_GENERATIONS$"):
                    self.read((reading,), generations={invalid})
        with self.assertRaisesRegex(ValueError, "^READ_APPROVED_GENERATIONS$"):
            self.read((reading,), generations=None)

    def test_route_values_require_exact_integers(self):
        valid = ((self.long, 1),)
        for invalid in (True, 1.0, F(1)):
            with self.subTest(value=invalid):
                with self.assertRaisesRegex(ValueError, "^READ_VALUE$"):
                    self.read((replace(self.a, value=invalid),))
                with self.assertRaisesRegex(ValueError, "^INCOMPATIBLE_RECORD$"):
                    possible_answers(self.cases, ((self.long, invalid),))
                cases = [({self.long: invalid}, "invalid"), ({self.long: 1}, "valid")]
                self.assertEqual(possible_answers(cases, valid), {"valid"})

    def test_one_shot_record_reaches_every_case(self):
        cases = [({self.long: 1}, True), ({self.long: 0}, False)]
        record = ((self.long, 1),)
        self.assertEqual(possible_answers(cases, record), {True})
        self.assertEqual(possible_answers(cases, iter(record)), {True}, "W_ONE_SHOT_RECORD")

    def test_incompatible_record(self):
        record, _, _ = self.read((replace(self.a, value=2),))
        with self.assertRaisesRegex(ValueError, "INCOMPATIBLE_RECORD"):
            possible_answers(self.cases, record)

    def test_exact_components(self):
        readings = [("X", "Y", F(3)), ("Y", "Z", F(-1)), ("X", "Z", F(2)),
                    ("P", "Q", F(8))]
        self.assertEqual(drift_components(readings), (
            ("P", False, {"P": 0, "Q": 8}), ("X", False, {"X": 0, "Y": 3, "Z": 2})))
        self.assertEqual(drift_components(readings, {"X": F(12), "Z": F(14)})[1],
                         ("X", True, {"X": 12, "Y": 15, "Z": 14}))
        with self.assertRaisesRegex(ValueError, "DRIFT_CONFLICT"):
            drift_components(readings + [("X", "Z", F(3))])
        with self.assertRaisesRegex(ValueError, "ANCHOR_CONFLICT"):
            drift_components(readings, {"X": F(12), "Z": F(15)})

    def test_renewal_retains_line_and_charges(self):
        old = Witness("operator-1", 2, F(11))
        allowed = frozenset({(old.lineage, 2, 3)})
        self.assertEqual(renew_witness(old, 3, F(2), True, approved_transitions=allowed),
                         Witness("operator-1", 3, F(13)))
        self.assertEqual(renew_witness(old, 3, F(0), True, approved_transitions=allowed).spent, old.spent)
        for generation, cost, proof, error in (
            (3, F(0), False, "LINEAGE_UNESTABLISHED"),
            (2, F(0), True, "WITNESS_GENERATION"),
            (3, F(-1), True, "SERVICE_COST"),
        ):
            with self.assertRaisesRegex(ValueError, error):
                renew_witness(old, generation, cost, proof, approved_transitions=allowed)

    def test_renewal_requires_permission_for_this_line_and_generation_pair(self):
        old = Witness("operator-1", 2, F(11))
        with self.assertRaisesRegex(ValueError, "^WITNESS_PERMISSION$"):
            renew_witness(old, 3, F(0), True)
        for grant in (("operator-2", 2, 3), ("operator-1", 1, 3),
                      ("operator-1", 2, 4), ("operator-1", 2.0, 3)):
            with self.subTest(grant=grant), self.assertRaisesRegex(ValueError, "^WITNESS_PERMISSION$"):
                renew_witness(old, 3, F(0), True, approved_transitions=frozenset({grant}))


if __name__ == "__main__":
    unittest.main()
