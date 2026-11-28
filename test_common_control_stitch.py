"""Probe VI source binding and expected scientific rejection at the child boundary."""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch
import tectonica
import pinned_sources
import common_control_stitch as app

class CommonControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = tectonica.checked_layers(tectonica.ROOT)

    def test_pin_required(self):
        with self.assertRaisesRegex(tectonica.Refusal, "^PIN_REQUIRED: ProbeVI$"):
            app.load({})

    def test_verified_buffer(self):
        source = Path(self.selected["ProbeVI"][0]) / "harness/probe_vi.py"
        module = app.load(self.selected)
        body = pinned_sources.read_pinned(self.selected, source)
        self.assertEqual(module.__file__, str(source.resolve()))
        self.assertEqual(module._xiv_stitch_source_sha256, hashlib.sha256(body).hexdigest())

    def test_tampered_buffer(self):
        source = (Path(self.selected["ProbeVI"][0]) / "harness/probe_vi.py").resolve()
        original = Path.read_bytes
        def tamper(path):
            body = original(path)
            return body + b"\n# drift\n" if path.resolve() == source else body
        with patch.object(Path, "read_bytes", tamper):
            with self.assertRaisesRegex(tectonica.Refusal, "^SOURCE_CONTENT_MISMATCH:"):
                app.load(self.selected)

    def test_foreign_module(self):
        with patch.dict(sys.modules, {"tectonica_probe_vi": ModuleType("tectonica_probe_vi")}), \
             patch.dict(pinned_sources._LOADED, clear=True):
            with self.assertRaisesRegex(tectonica.Refusal, "^PINNED_MODULE_CONFLICT:"):
                app.load(self.selected)

    def test_single_consumed_buffer(self):
        source = (Path(self.selected["ProbeVI"][0]) / "harness/probe_vi.py").resolve()
        original, calls = Path.read_bytes, []
        def once(path):
            body = original(path)
            if path.resolve() == source:
                calls.append(body)
                if len(calls) != 1:
                    raise RuntimeError("SECOND_BUFFER")
            return body
        with patch.dict(sys.modules), patch.dict(pinned_sources._LOADED, clear=True):
            sys.modules.pop("tectonica_probe_vi", None)
            with patch.object(Path, "read_bytes", once):
                module = app.load(self.selected)
            self.assertEqual(len(calls), 1)
            self.assertEqual(module._xiv_stitch_source_sha256, hashlib.sha256(calls[0]).hexdigest())
            self.assertEqual(module.check_sum_rate(module.ProbeModel())["d_dt_x1_plus_x2"], "2")

    def test_scientific_obstruction_is_success(self):
        with patch.object(tectonica, "checked_layers", return_value=self.selected), \
             redirect_stdout(io.StringIO()) as output:
            self.assertEqual(app.main(), 0)
        self.assertIn("PROVED_CANONICAL_OBSTRUCTION", output.getvalue())
        self.assertIn("COMMON_CONTROL_CONNECTION: PASS", output.getvalue())

    def test_canonical_obstruction_uses_the_fixture_under_review(self):
        from dataclasses import replace
        probe, adapter = app.load(self.selected), app.adapter
        declared = adapter.fixtures(probe)
        canonical = declared[0]
        self.assertEqual(adapter.report(probe, canonical)["status"], "PROVED_CANONICAL_OBSTRUCTION")
        # A producer that moves the canonical point to a stationary one keeps the local
        # certificates; only the obstruction step may refuse it.
        moved = replace(canonical, x0=(adapter.Q(-1), adapter.Q(-1), adapter.Q(0)))
        self.assertEqual(adapter.local_viability(probe, moved), (True, True), "C_MOVED_FIXTURE_LOCAL")
        with patch.object(adapter, "fixtures", return_value=(moved,) + declared[1:]):
            result = adapter.report(probe, moved)
        self.assertEqual(result["status"], "NOT_ESTABLISHED", "C_CANONICAL_FIXTURE_BINDING")
        # Wider control bounds leave the Probe VI premise U = [-1, 1]; the proof must not apply.
        widened = replace(canonical, u_bounds=(adapter.Q(-2), adapter.Q(2)))
        self.assertEqual(adapter.local_viability(probe, widened), (True, True), "C_WIDENED_FIXTURE_LOCAL")
        with patch.object(adapter, "fixtures", return_value=(widened,) + declared[1:]):
            result = adapter.report(probe, widened)
        self.assertEqual(result, {"status": "NOT_ESTABLISHED", "reason": "canonical premises differ from Probe VI"},
                         "C_CANONICAL_PREMISES")

    def test_stationary_witness_reads_the_fixture_drift(self):
        from dataclasses import replace
        probe, adapter = app.load(self.selected), app.adapter
        declared = adapter.fixtures(probe)
        zero, aligned = declared[1], declared[2]
        self.assertEqual(adapter.report(probe, zero)["status"], "CONCRETE_COMMON_WITNESS")
        self.assertEqual(adapter.report(probe, aligned)["status"], "CONCRETE_COMMON_WITNESS")
        # A declared zero fixture whose first drift row also reads x2: at x0 = (0, -1, 0)
        # with control 0 its own A x + B u is (-1, 0, 0), so x0 is not stationary.
        first = (zero.a[0][0], zero.a[0][1] + 1, zero.a[0][2])
        moved = replace(zero, a=(first,) + zero.a[1:])
        self.assertEqual(adapter.local_viability(probe, moved), (True, True), "C_MOVED_DRIFT_LOCAL")
        with patch.object(adapter, "fixtures", return_value=(declared[0], moved, aligned)):
            result = adapter.report(probe, moved)
        self.assertEqual(result, {"status": "NOT_ESTABLISHED", "reason": "stationary shared witness not certified"},
                         "C_STATIONARY_FIXTURE_DRIFT")

    def test_typed_index_and_independent_target(self):
        probe, poa = app.load(self.selected), app.load_poa(self.selected)
        rows = app.catalogue(probe)
        with patch.object(poa, "factors_through", wraps=poa.factors_through) as factor:
            result = app.audit(poa, rows, "local_viability")
        histories, observation, predicate = factor.call_args.args
        self.assertEqual(len(histories), 3)
        self.assertTrue(all(poa.well_typed(history) and len(history) == 1 for history in histories))
        self.assertEqual(tuple(predicate(history) for history in histories), (False, True, True))
        self.assertTrue(all(history[0].admitted for history in histories))
        self.assertEqual(tuple(observation(history) for history in histories), ((True, True),)*3)
        self.assertFalse(result["factors_through"])

    def test_exact_output_domain(self):
        rendered = json.dumps({"exact": app.adapter.Q(1, 3)}, default=app.encode_exact)
        self.assertEqual(json.loads(rendered), {"exact": "1/3"}, "C_FRACTION_OUTPUT")
        with self.assertRaisesRegex(TypeError, "^COMMON_CONTROL_REPORT_TYPE: object$"):
            json.dumps({"unexpected": object()}, default=app.encode_exact)

    def test_refused_child(self):
        with patch.object(tectonica, "checked_layers", side_effect=tectonica.Refusal("PIN_REQUIRED: ProbeVI")), \
             redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as error:
            self.assertEqual(app.main(), 2)
        self.assertIn("COMMON_CONTROL_CONNECTION: REFUSED PIN_REQUIRED: ProbeVI", error.getvalue())

if __name__ == "__main__":
    unittest.main()


