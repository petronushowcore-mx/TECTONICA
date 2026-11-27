"""Verify the ΔE packet on a single real capture in an isolated loader.

Inspect the actual selector bytes and observer payloads of the expanded
native cycle, challenge its snapshot binding and corrupt a mixed-fibre pair.
The native fixture supports one capture per fresh interpreter.
"""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


class ObserverReportTests(unittest.TestCase):
    def test_captured_observer_packet_and_refusals(self):
        candidate = Path(__file__).resolve().parents[2]
        host = Path(os.environ.get("CROWN2_SPECTRUM_ROOT", candidate)).resolve()
        options = [] if __debug__ else ["-O"]
        result = subprocess.run([sys.executable, *options, "-I", "-B", "-S", __file__,
                                 "--native-test", str(host)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


def native_test(host, profile):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from layers.Crown2 import adapter, observer_reports as product

    adapter._stage_native_profile(host, profile)
    sys.path.insert(0, str(profile))
    import cycle
    import spectrum_observation

    bounded, evidence = adapter._collect(spectrum_observation.budget.build,
                                         spectrum_observation.assess_example, True)
    actual = bounded.case("actual")
    test = unittest.TestCase()
    original = bounded.observe(actual)
    collect = cycle.collect_cycle
    captured = []

    def inspect(*args):
        result = collect(*args)
        if "Crown2" in args[2].constituents:
            captured.append(result)
        return result

    with patch.object(cycle, "collect_cycle", inspect):
        packet = product.emit_observer_reports(bounded, evidence)
    test.assertEqual(len(captured), 1)
    extended = captured[0]
    test.assertEqual(extended.for_selector().native_payloads, original.for_selector().native_payloads)
    test.assertGreater(len(original.for_selector().native_payloads), 0)
    test.assertEqual((packet["snapshot"], packet["tick"]), (actual.history.identity, actual.history.tick))
    test.assertEqual(packet["captured_parent_pulse"], original.parent)
    test.assertEqual(packet["captured_native_pulse"], original.native_result.pulse)
    test.assertEqual(packet["parent_pulse"], extended.parent)
    test.assertEqual(packet["native_pulse"], extended.native_result.pulse)
    test.assertNotEqual(packet["native_pulse"], original.native_result.pulse)
    additions = {spec.source.projection: (spec, body) for spec, body in extended.native_result.entries
                 if spec.source.layer == "Crown2"}
    test.assertEqual(set(additions), {"budget-fibres", "historical-transport", "channel-refinement"})
    test.assertEqual(len({s.source.context for s, _ in additions.values()}), 3)
    for record in packet["reports"].values():
        spec, raw = additions[record["projection"]]
        test.assertIs(spec.active, True)
        test.assertEqual(spec.view, "observer")
        test.assertEqual(json.loads(raw), record["body"])
    test.assertEqual(json.loads(additions["historical-transport"][1])["status"], "unknown")
    near = json.loads(additions["budget-fibres"][1])["by_action"]["NEAR"]
    a, b = near["permitted_view"]["mixed_pair"]
    views = {row["case"]: row["permitted_view"] for row in evidence["rows"]}
    test.assertEqual(views[a], views[b])
    future = {c.predecessor: c.budget for c in bounded.cases if c.action == "NEAR"}
    test.assertNotEqual(future[a], future[b])
    test.assertEqual(json.loads(additions["channel-refinement"][1])["by_action"]["NEAR"], "strict_refinement")

    other = bounded.case("hidden").history.identity
    test.assertNotEqual(other, actual.history.identity)
    with test.assertRaisesRegex(ValueError, "another snapshot or pulse"):
        product.emit_observer_reports(bounded, {**evidence, "actual_snapshot": other})

    def change_snapshot(canon, history, registry, parent, numeric_echoes, native_echoes):
        if "Crown2" in registry.constituents:
            native_echoes = tuple(replace(e, snapshot=other) if e.source.projection == "budget-fibres"
                                  else e for e in native_echoes)
        return collect(canon, history, registry, parent, numeric_echoes, native_echoes)

    with patch.object(cycle, "collect_cycle", change_snapshot):
        with test.assertRaisesRegex(ValueError, "report_echo_binding"):
            product.emit_observer_reports(bounded, evidence)
    bad = product.budget_observation(evidence)
    bad["by_action"]["NEAR"]["permitted_view"]["mixed_pair"] = (a, a)
    with patch.object(product, "budget_observation", return_value=bad):
        with test.assertRaisesRegex(ValueError, "mixed fibre pair disagrees"):
            product.emit_observer_reports(bounded, evidence)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--native-test":
        with TemporaryDirectory() as directory:
            native_test(Path(sys.argv[2]), Path(directory))
    else:
        unittest.main()
