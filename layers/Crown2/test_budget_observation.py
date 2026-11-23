"""Finite controls over the two permitted one-step actions and the two compatible roots."""
import unittest
from copy import deepcopy

from .crown2 import budget_observation


def example():
    roots = [("actual", "observed", 1), ("hidden", "compatible_alternative", 2)]
    rows = [{"role": role, "case": name, "permitted_view": 0, "observer": {"burden": [burden, 1]}}
            for name, role, burden in roots]
    for action in ("NEAR", "FAR"):
        for name, _, _ in roots:
            rows.append({"role": "hypothetical_successor", "predecessor": name, "action": action,
                         "budget": {"whole_survival": (name, action) != ("hidden", "NEAR")}})
    return {"horizon": 1, "actions": ["NEAR", "FAR"], "actual": "actual",
            "compatible_roots": ["actual", "hidden"], "rows": rows, "historical_transport": "unknown",
            "permitted_actions": ["FAR"], "selected": "FAR"}


class BudgetObservationTests(unittest.TestCase):
    def test_hidden_alternative_exposes_a_mixed_fibre(self):
        data = example()
        untouched = deepcopy(data)
        report = budget_observation(data)
        self.assertEqual(data, untouched)
        near, far = (report["by_action"][action] for action in ("NEAR", "FAR"))
        self.assertEqual(set(near["permitted_view"]["mixed_pair"]), {"actual", "hidden"})
        self.assertIs(near["permitted_view"]["sufficient"], False)
        self.assertIs(near["observer_view"]["sufficient"], True)
        self.assertEqual(near["observer_relative_to_permitted"], "strict_refinement")
        self.assertIs(far["permitted_view"]["sufficient"], True)
        self.assertEqual(report["history_transport"], "unknown")

    def test_reading_without_a_distinction_cannot_explain_a_mixed_target(self):
        data = example()
        data["rows"][1]["observer"]["burden"] = [1, 1]
        near = budget_observation(data)["by_action"]["NEAR"]
        self.assertEqual(near["observer_relative_to_permitted"], "equivalent")
        self.assertIs(near["observer_view"]["sufficient"], False)

    def test_grant_changes_decision_independently_of_conditional_budget(self):
        data = example()
        with_grant = budget_observation(data)
        data.update(selected=None, permitted_actions=[])
        without = budget_observation(data)
        self.assertEqual(without["by_action"], with_grant["by_action"])
        self.assertEqual(without["native_decision"], {"selected": None, "permitted_actions": []})

    def test_missing_and_duplicate_successors_are_rejected(self):
        for change in ("drop", "duplicate"):
            data = example()
            if change == "drop":
                data["rows"].pop()
            else:
                data["rows"].append(data["rows"][-1])
            with self.assertRaisesRegex(ValueError, "one hypothetical successor"):
                budget_observation(data)
