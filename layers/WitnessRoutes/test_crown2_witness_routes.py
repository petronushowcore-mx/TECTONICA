"""Exercise the adapter on the normal Spectrum Crown 2 entry-point report."""
from copy import deepcopy
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SPECTRUM = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(SPECTRUM))

from crown2_stitch import observe
from layers.WitnessRoutes import crown2_witness_routes as witness_routes
from layers.WitnessRoutes.crown2_witness_routes import budget_witness, scope_from_crown2
from layers.WitnessRoutes.witness_routes_stitch import Charge, Reading


class ObservedFibreTests(unittest.TestCase):
    def test_witness_explains_the_received_record(self):
        targets = {"a": False, "b": True, "c": False, "d": True, "e": True}
        action = {"budget_survives_by_root": targets}
        mirrors = {"view": "observer", "active": True, "schema": "crown2.budget-fibres.v1",
                   "body": {"by_action": {"NEAR": action}}}
        report = {"schema": "spectrum.crown2.v1",
                  "deltae": {"class": "fixture", "by_action": {"NEAR": action}},
                  "observer_reports": {"selector_unchanged": True, "snapshot": "s",
                                       "native_pulse": "p", "tick": 0,
                                       "reports": {"mirrors": mirrors}}}
        scope = scope_from_crown2(report, lineage="test-line", scale="int", recipient="X")
        path = ("Y", "X")
        projections = {h: {path: value} for h, value in zip(targets, (0, 0, 1, 1, 2))}

        def evaluate(value):
            return budget_witness(
                report, scope=scope, action="NEAR", readings=(Reading(scope, 1, path, value),),
                allowed={("Y", "X"): Charge(F(1), 1)}, approved_generations={1},
                budget=F(1), deadline=1, route_observations=projections)

        mixed = evaluate(1)
        self.assertEqual(mixed["possible_budget_verdicts"], [False, True])
        self.assertEqual(mixed["mixed_pair"], ("a", "b"))
        self.assertEqual(mixed.get("observed_mixed_pair"), ("c", "d"))
        determined = evaluate(2)
        self.assertEqual(determined["possible_budget_verdicts"], [True])
        self.assertEqual(determined["mixed_pair"], ("a", "b"))
        self.assertIsNone(determined["observed_mixed_pair"])
        with self.assertRaisesRegex(ValueError, "INCOMPATIBLE_RECORD"):
            evaluate(3)
        for invalid in (None, True, 1.0, F(1)):
            with self.subTest(projected_value=invalid):
                projections["d"][path] = invalid
                with self.assertRaisesRegex(ValueError, "^CROWN2_ROUTE_PROJECTION$"):
                    evaluate(1)

    def test_report_names_the_scope_and_each_reading_generation(self):
        # Two approved generations with the same route record must stay distinguishable.
        targets = {"a": False, "b": True}
        action = {"budget_survives_by_root": targets}
        mirrors = {"view": "observer", "active": True, "schema": "crown2.budget-fibres.v1",
                   "body": {"by_action": {"NEAR": action}}}
        report = {"schema": "spectrum.crown2.v1",
                  "deltae": {"class": "fixture", "by_action": {"NEAR": action}},
                  "observer_reports": {"selector_unchanged": True, "snapshot": "s",
                                       "native_pulse": "p", "tick": 0,
                                       "reports": {"mirrors": mirrors}}}
        scope = scope_from_crown2(report, lineage="test-line", scale="int", recipient="X")
        path = ("Y", "X")

        def evaluate(generation):
            # A one-shot iterable must still name its generation after receive reads it.
            return budget_witness(
                report, scope=scope, action="NEAR",
                readings=iter((Reading(scope, generation, path, 1),)),
                allowed={path: Charge(F(1), 1)}, approved_generations={1, 2},
                budget=F(1), deadline=1, route_observations={"a": {path: 0}, "b": {path: 1}})

        first, second = evaluate(1), evaluate(2)
        self.assertEqual((first["generations"], second["generations"]), ([1], [2]),
                         "WITNESS_GENERATION_RETAINED")
        self.assertNotEqual(first, second, "WITNESS_GENERATION_RETAINED")
        self.assertEqual((first["epoch"], first["lineage"], first["scale"], first["recipient"]),
                         (scope.epoch, "test-line", "int", "X"), "WITNESS_SCOPE_RETAINED")


class NativeCrown2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = observe(SPECTRUM)
        cls.scope = scope_from_crown2(
            cls.report, lineage="declared-test-line", scale="exact-integer",
            recipient="witness")

    def evaluate(self, paths, report=None, route_observations=None, **options):
        coarse = ("DeltaE", "witness")
        refinement = ("DeltaE", "Mirrors", "witness")
        # Proposed observer channels on the native two-case comparison.
        # The second field uses the declared fixture's two root burdens.
        candidates = {"actual": {coarse: 0, refinement: 1},
                      "hidden": {coarse: 0, refinement: 2}}
        readings = tuple(Reading(self.scope, 1, path, candidates["actual"][path])
                         for path in paths)
        defaults = dict(scope=self.scope, action="NEAR", readings=readings,
                        allowed={edge: Charge(F(1), 1) for path in (coarse, refinement)
                                 for edge in zip(path, path[1:])},
                        approved_generations={1}, budget=F(3), deadline=3,
                        route_observations=(candidates if route_observations is None
                                            else route_observations))
        return budget_witness(self.report if report is None else report,
                              **{**defaults, **options})

    def test_native_mirrors_refinement_and_cost(self):
        coarse = ("DeltaE", "witness")
        refinement = ("DeltaE", "Mirrors", "witness")
        before = self.evaluate((coarse,))
        after = self.evaluate((coarse, refinement))
        self.assertEqual(before["possible_budget_verdicts"], [False, True])
        self.assertEqual(before["mixed_pair"], ("actual", "hidden"))
        self.assertEqual(after["possible_budget_verdicts"], [True])
        self.assertIs(after["all_fibres_sufficient"], True)
        self.assertEqual(after["read_cost"], [3, 1])
        self.assertEqual(self.report["deltae"]["native_decision"]["selected"], "FAR")
        with self.assertRaisesRegex(ValueError, "READ_BUDGET"):
            self.evaluate((coarse, refinement), budget=F(2))

    def test_common_epoch_and_target(self):
        coarse = ("DeltaE", "witness")
        with self.assertRaisesRegex(ValueError, "CROWN2_EPOCH"):
            self.evaluate((coarse,), scope=replace(self.scope, epoch="another-epoch"))
        report = deepcopy(self.report)
        report["deltae"]["by_action"]["NEAR"]["budget_survives_by_root"]["hidden"] = True
        with self.assertRaisesRegex(ValueError, "CROWN2_TARGET"):
            self.evaluate((coarse,), report=report)
        report = deepcopy(self.report)
        report["observer_reports"]["reports"]["mirrors"]["view"] = "selector"
        with self.assertRaisesRegex(ValueError, "CROWN2_OBSERVER"):
            self.evaluate((coarse,), report=report)
        with self.assertRaisesRegex(ValueError, "CROWN2_HISTORY_CLASS"):
            self.evaluate((coarse,), route_observations={"actual": {coarse: 0}})

    def test_action_must_name_a_row_in_both_reports(self):
        paths = (("DeltaE", "witness"),)
        for action in ("STAY", []):
            with self.subTest(action=action):
                with self.assertRaisesRegex(ValueError, "^CROWN2_ACTION$"):
                    self.evaluate(paths, action=action)
        for layer in ("DeltaE", "Mirrors"):
            with self.subTest(missing_from=layer):
                report = deepcopy(self.report)
                if layer == "DeltaE":
                    actions = report["deltae"]["by_action"]
                else:
                    actions = report["observer_reports"]["reports"]["mirrors"]["body"]["by_action"]
                del actions["NEAR"]
                with self.assertRaisesRegex(ValueError, "^CROWN2_ACTION$"):
                    self.evaluate(paths, report=report)

    def test_existing_sufficient_case(self):
        result = self.evaluate((("DeltaE", "witness"),), action="FAR")
        self.assertEqual(result["possible_budget_verdicts"], [True])
        self.assertIs(result["all_fibres_sufficient"], True)


class NativeComplementaryChannelsTests(unittest.TestCase):
    def test_two_native_channels_jointly_determine_ordered_witness(self):
        import poa_stitch
        from layers.Crown2.poa_paths import warrior_path_report
        from layers.Crown2.relations import Channel, HistoryClass, fibre_sufficiency

        rows = warrior_path_report(poa_stitch, poa_stitch.load_sources(SPECTRUM))["histories"]
        self.assertEqual(len(rows), 27)
        scope = HistoryClass("Spectrum PoA three-switch catalogue", "Identity certificate", rows)
        middle = {key: row["ordered_word"][1] for key, row in rows.items()}
        cycle = {key: tuple(map(tuple, row["endpoint"]["cycle"])) for key, row in rows.items()}
        targets = Channel(scope, {key: row["uninterrupted"] for key, row in rows.items()})
        joint = {key: (middle[key], cycle[key]) for key in rows}
        duplicate = {key: (cycle[key], cycle[key]) for key in rows}
        for observed, expected in ((middle, False), (cycle, False), (joint, True), (duplicate, False)):
            with self.subTest(sufficient=expected):
                result = fibre_sufficiency(Channel(scope, observed), targets)
                self.assertIs(result.sufficient, expected)
                if not expected:
                    left, right = result.mixed_pair
                    self.assertEqual(observed[left], observed[right])
                    self.assertNotEqual(targets.values[left], targets.values[right])


class SelectorBoundaryTests(unittest.TestCase):
    def test_witness_report_uses_the_real_observer_and_selector_boundaries(self):
        options = [] if __debug__ else ["-O"]
        result = subprocess.run([sys.executable, *options, "-I", "-B", "-S", __file__,
                                 "--native-selector", str(SPECTRUM)], capture_output=True, text=True,
                                encoding="utf-8", timeout=240)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


def native_selector_test(root, profile):
    from layers.Crown2 import adapter, observer_reports
    from layers.Crown2.crown2 import budget_observation

    adapter._stage_native_profile(root, profile)
    sys.path.insert(0, str(profile))
    import cycle
    import hybrid
    from observation import DomainError
    import reports
    import spectrum_observation

    test = unittest.TestCase()
    assess, select = hybrid.assess, hybrid.select
    with (patch.object(hybrid, "assess", wraps=assess) as used_assess,
          patch.object(hybrid, "select", wraps=select) as used_select):
        bounded, projection = adapter._collect(
            spectrum_observation.budget.build, spectrum_observation.assess_example, True)
    test.assertEqual(used_assess.call_count, 1)
    test.assertEqual(used_select.call_count, 1)
    baseline = used_assess.call_args
    selector = used_select.call_args
    bridge, history, original_parent, original, retained, *contract_args = baseline.args
    actual = bounded.case("actual")
    observer = observer_reports.emit_observer_reports(bounded, projection)
    crown2_report = {"schema": "spectrum.crown2.v1",
                     "deltae": budget_observation(projection), "observer_reports": observer}
    scope = scope_from_crown2(crown2_report, lineage="declared-test-line",
                              scale="exact-integer", recipient="witness")
    # The declared test route conveys the opening burden from the real native capture.
    route = ("DeltaE", "Mirrors", "witness")
    roots = set(projection["compatible_roots"])
    burdens = {row["case"]: F(*row["observer"]["burden"])
               for row in projection["rows"] if row["case"] in roots}
    test.assertEqual(set(burdens), roots)
    test.assertTrue(all(value.denominator == 1 for value in burdens.values()))
    route_inputs = dict(
        scope=scope, action="NEAR",
        readings=(Reading(scope, 1, route, int(burdens[actual.name])),),
        allowed={edge: Charge(F(1), 1) for edge in zip(route, route[1:])},
        approved_generations={1}, budget=F(2), deadline=2,
        route_observations={case: {route: int(burden)} for case, burden in burdens.items()})
    result = budget_witness(crown2_report, **route_inputs)
    test.assertEqual(result["possible_budget_verdicts"], [True])
    body = reports.json_body(result)

    parent, observed = witness_routes.attach_witness_observation(bounded, crown2_report, **route_inputs)
    published = [(spec, payload) for spec, payload in observed.native_result.entries
                 if spec.source.layer == "WitnessRoutes"]
    test.assertEqual(len(published), 1, "WITNESS_OBSERVER_ENTRY")
    spec, payload = published[0]
    test.assertEqual((spec.view, payload), ("observer", body), "WITNESS_OBSERVER_PAYLOAD")
    test.assertNotIn(spec.source.key, dict(observed.for_selector().native_payloads),
                     "WITNESS_SELECTOR_EXCLUSION")
    test.assertEqual(observed.for_selector(), original.for_selector(), "WITNESS_SELECTOR_INPUT")

    approved_bridge = replace(bridge, observed_constituents=observed.registry.constituents)
    assessment = assess(approved_bridge, history, parent, observed, retained, *contract_args, **baseline.kwargs)
    test.assertEqual(assessment.mask, selector.args[0], "WITNESS_SELECTOR_MASK")
    test.assertEqual(select(assessment.mask, *selector.args[1:], **selector.kwargs),
                     projection["selected"], "WITNESS_SELECTOR_DECISION")
    test.assertEqual(projection["selected"], "FAR")

    # Send the same body through the original registry, which has no witness slot.
    _, pulse = cycle.view_pulses(bounded.registry, original_parent)
    unregistered_echo = reports.NativeEcho(spec.source, spec.schema, pulse.identity, history.identity,
                                          history.tick, body)
    unregistered = cycle.collect_cycle(bounded.canon, history, bounded.registry, original_parent, (),
                                       actual.echoes + (unregistered_echo,))
    test.assertEqual(unregistered.problems, ("native/unexpected_report:" + repr(spec.source.key),),
                     "WITNESS_UNREGISTERED_ECHO")
    refusal = assess(bridge, history, original_parent, unregistered, retained,
                     *contract_args, **baseline.kwargs)
    test.assertEqual((refusal.status, refusal.mask), ("UNKNOWN", ()), "WITNESS_UNREGISTERED_MASK")

    # Change the trusted view, keeping the result bytes and native history identical.
    other_parent, relabelled = witness_routes._collect_witness_echo(
        bounded, actual, replace(spec, view="selector"), body)
    test.assertTrue(relabelled.complete, "WITNESS_RELABELLED_PACKET")
    test.assertEqual(dict(relabelled.for_selector().native_payloads)[spec.source.key], body,
                     "WITNESS_RELABELLED_PAYLOAD")
    with test.assertRaisesRegex(DomainError, "current permitted view or policy differs"):
        assess(approved_bridge, history, other_parent, relabelled, retained, *contract_args, **baseline.kwargs)
    with test.assertRaisesRegex(ValueError, "^CROWN2_EPOCH$"):
        witness_routes.attach_witness_observation(
            bounded, crown2_report, **dict(route_inputs, scope=replace(scope, epoch="another-epoch")))
    wrong_capture = deepcopy(crown2_report)
    wrong_capture["observer_reports"]["captured_native_pulse"] = "another-native-pulse"
    with test.assertRaisesRegex(ValueError, "^WITNESS_NATIVE_INPUT$"):
        witness_routes.attach_witness_observation(bounded, wrong_capture, **route_inputs)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--native-selector":
        with TemporaryDirectory() as directory:
            native_selector_test(Path(sys.argv[2]), Path(directory))
    else:
        unittest.main()
