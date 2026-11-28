"""Controls for the Crown 2 projection of the native bounded Delta E example."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

if __package__:
    from . import adapter
else:
    # Also permits this file to be invoked in an isolated test subprocess.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import adapter


ROOT = Path(os.environ.get("CROWN2_SPECTRUM_ROOT", Path(__file__).resolve().parents[2]))


class EntryPointTests(unittest.TestCase):
    def test_both_entry_points_load_spectrums_layers_package(self):
        optimization = ["-" + "O" * sys.flags.optimize] if sys.flags.optimize else []
        environment = dict(os.environ, PYTHONVERBOSE="1", PYTHONIOENCODING="utf-8")
        expected = ROOT.resolve() / "layers" / "__init__.py"
        source_message = "# code object from "
        for entry in ("crown2_stitch.py", "tectonica.py"):
            with self.subTest(entry=entry):
                run = subprocess.run(
                    [sys.executable, "-B", *optimization, entry], cwd=ROOT, env=environment,
                    capture_output=True, encoding="utf-8", timeout=240,
                )
                self.assertEqual(run.returncode, 0, run.stderr[-4000:])
                lines = run.stderr.splitlines()
                # CPython reports the source of this regular package before its successful import.
                sources = [previous.removeprefix(source_message) for previous, current in zip(lines, lines[1:])
                           if current.startswith("import 'layers' # ")]
                self.assertEqual([Path(source).resolve() for source in sources], [expected])
                reports = [json.loads(line) for line in run.stdout.splitlines()
                           if '"schema": "spectrum.crown2.v1"' in line]
                self.assertEqual(len(reports), 1)
                self.assertEqual(reports[0]["schema"], "spectrum.crown2.v1")


class AdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # A caller's cached module must never supply the native evidence.
        with patch.dict(sys.modules, {"spectrum_observation": None}):
            cls.capture = adapter.capture(ROOT)
        cls.rows = {r["case"]: r for r in cls.capture["rows"]}

    def test_observed_history_and_indistinguishable_alternative(self):
        evidence = self.capture
        self.assertEqual(evidence["schema"], "crown2.native-evidence.v1")
        self.assertEqual(evidence["horizon"], 1)
        self.assertEqual(evidence["actual"], "actual")
        self.assertEqual(evidence["compatible_roots"], ["actual", "hidden"])
        actual, hidden = self.rows["actual"], self.rows["hidden"]
        self.assertEqual((actual["role"], hidden["role"]), ("observed", "compatible_alternative"))
        self.assertEqual(actual["permitted_view"], hidden["permitted_view"])
        self.assertEqual([r["observer"]["burden"] for r in (actual, hidden)], [[1, 1], [2, 1]])
        self.assertEqual([r["case"] for r in evidence["rows"] if r["role"] == "observed"], ["actual"])
        self.assertEqual(evidence["historical_transport"], "unknown")

    def test_same_action_can_have_distinct_compatible_budget_outcomes(self):
        edges = {(r["predecessor"], r["action"]): r for r in self.rows.values()
                 if r["role"] == "hypothetical_successor"}
        expected = {("actual", "NEAR"): (True, [2, 1]), ("hidden", "NEAR"): (False, [0, 1]),
                    ("actual", "FAR"): (True, [3, 1]), ("hidden", "FAR"): (True, [3, 1])}
        self.assertEqual(edges.keys(), expected.keys())
        for edge, (survives, remaining) in expected.items():
            with self.subTest(edge=edge):
                budget = edges[edge]["budget"]
                self.assertIs(budget["whole_survival"], survives)
                self.assertEqual(budget["prefix_budgets"][-1][0], remaining)
        self.assertEqual(set(self.capture["actions"]), {"NEAR", "FAR"})
        self.assertEqual(self.capture["permitted_actions"], ["FAR"])
        self.assertEqual(self.capture["selected"], "FAR")

    def test_revoking_takeover_changes_permission_only(self):
        denied = adapter.capture(ROOT, permit_takeover=False)
        self.assertEqual(denied["permitted_actions"], [])
        self.assertIsNone(denied["selected"])
        self.assertEqual(denied["rows"], self.capture["rows"])
        self.assertEqual(denied["historical_transport"], "unknown")

    def test_worker_reads_the_verified_profile_and_makes_the_declared_native_calls(self):
        optimization = ["-" + "O" * sys.flags.optimize] if sys.flags.optimize else []
        probe = subprocess.run([sys.executable, "-I", "-B", "-S", *optimization,
                                str(Path(__file__).resolve()), "--trace-native-capture", str(ROOT)],
                               check=True, capture_output=True)
        trace = json.loads(probe.stdout)
        self.assertEqual(trace["entries"],
                         ["native_budget_bridge.py:build", "spectrum_observation.py:assess_example"])
        self.assertTrue(trace["opened_fixture"])
        self.assertEqual(trace["source_opens"], [])
        self.assertEqual(self.capture["future_native_calls"], {"Person": 4})
        self.assertEqual(len(self.capture["initial_native_calls"]), 8)
        self.assertEqual(set(self.capture["initial_native_calls"].values()), {1})

    def test_captured_snapshot_and_selector_are_preserved_by_the_report_projection(self):
        evidence = self.capture
        bundle = evidence["observer_reports"]
        self.assertEqual(bundle["snapshot"], evidence["actual_snapshot"])
        self.assertEqual(bundle["captured_parent_pulse"], evidence["actual_parent_pulse"])
        self.assertEqual(bundle["tick"], evidence["actual_tick"])
        self.assertIs(bundle["selector_unchanged"], True)
        self.assertEqual(set(bundle["reports"]), {"mirrors", "warrior", "body"})
        for report in bundle["reports"].values():
            self.assertEqual(report["view"], "observer")
            self.assertIs(report["active"], True)

    def test_trace_prefix_and_closed_boundary_are_independent_of_verdict_labels(self):
        packet = {"schema": "person-budget", "capacity": [3, 2],
                  "trace": [[[1, 2], 4], [[1, 1], 2]],
                  "prefix_budgets": [[[1, 1], 4], [[0, 1], 6]],
                  "first_crossing": [2, 6], "final_survival": False, "whole_survival": False}
        def read(record):
            return adapter._budget(json.dumps(record).encode())
        self.assertIs(read(packet)["whole_survival"], False)
        mutations = {"whole_survival": True, "final_survival": True,
                     "first_crossing": [2, 5], "prefix_budgets": [[[1, 1], 4], [[1, 1], 6]],
                     "trace": [[[1, 2], 4], [[0, 1], 2]], "capacity": [True, 1]}
        for field, wrong in mutations.items():
            with self.subTest(field=field), self.assertRaises(ValueError):
                read({**packet, field: wrong})

    def test_profile_rejects_one_changed_source_byte(self):
        original = Path.read_bytes
        touched = []
        def changed(path):
            data = original(path)
            if path.name == "spectrum_observation.py":
                touched.append(path)
                return data + b" "
            return data
        with (TemporaryDirectory() as directory,
              patch.object(Path, "read_bytes", new=changed)):
            with self.assertRaisesRegex(ValueError, "unsupported native profile bytes"):
                adapter._stage_native_profile(ROOT, Path(directory))
        self.assertEqual(len(touched), 1)

    def test_non_boolean_permission_fails_before_running_native(self):
        with patch.object(adapter.subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "Boolean"):
                adapter.capture(ROOT, permit_takeover=1)
            run.assert_not_called()


def _trace_native_capture(root):
    entries = {"build": "native_budget_bridge.py", "assess_example": "spectrum_observation.py"}
    source = root.resolve() / "layers" / "DeltaE" / "self_observation"
    calls = []
    opened = set()
    snapshot = None
    stage_profile = adapter._stage_native_profile

    def stage_checked_profile(host, destination):
        nonlocal snapshot
        stage_profile(host, destination)
        snapshot = destination.resolve()

    def trace_open(event, args):
        # Capture only opens made after the profile digest has passed.
        if (snapshot is not None and event == "open"
                and isinstance(args[0], (str, bytes))):
            opened.add(Path(os.fsdecode(args[0])).resolve())

    def watch(frame, event, arg):
        code = frame.f_code
        if event == "call" and code.co_name in entries:
            path = Path(code.co_filename)
            if path.name == entries[code.co_name]:
                calls.append((path, code.co_name))

    sys.addaudithook(trace_open)
    with patch.object(adapter, "_stage_native_profile", side_effect=stage_checked_profile) as stage:
        sys.setprofile(watch)
        try:
            adapter._worker(root, True)
        finally:
            sys.setprofile(None)
    stage.assert_called_once()
    if snapshot is None or any(path.parent.resolve() != snapshot for path, _ in calls):
        raise AssertionError("native entries must execute from the verified profile")
    fixture = snapshot / "test_sources" / "double_fibre" / "sources.json"
    print(json.dumps({
        "entries": [path.name + ":" + name for path, name in calls],
        "opened_fixture": fixture in opened,
        "source_opens": sorted(path.relative_to(source).as_posix()
                               for path in opened if path.is_relative_to(source)),
    }))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--trace-native-capture":
        _trace_native_capture(Path(sys.argv[2]))
    else:
        unittest.main()
