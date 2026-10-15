"""Finite source-binding fixtures for the NCNC product caller.

These fixtures exercise caller/lifecycle behaviour. They do not replay the
native scientific catalogue or replace the native package's own checks.
"""
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import ncnc_stitch as stitch
import pinned_sources
import tectonica


class ProductBindingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="ncnc-binding-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.ncnc = self.root / "layers/NCNC"
        self.poa = self.root / "layers/PoA"
        self.selected = {
            "NCNC": (self.ncnc, "f93e44c162c8143c5c45fb7c558784ce6f5ff7a5"),
            "PoA": (self.poa, "7b46eac803cd4073e5478bb383fc9b1f384001b7"),
        }
        self.native_bodies = {
            "core.py": (b"VALUE = 17\nclass NCNCError(Exception):\n    pass\n"
                        b"class HorizonError(NCNCError):\n    pass\n"),
            "access.py": b"from . import core\nVALUE = core.VALUE\n",
            "control.py": b"from . import core, access\nVALUE = access.VALUE\n",
            "scenarios.py": b"from . import core, control\nVALUE = control.VALUE\n",
        }
        self.bodies = {self.ncnc / "harness/ncnc" / name: body
                       for name, body in self.native_bodies.items()}
        self.bodies[self.poa / "harness/seam_audit.py"] = b"VALUE = 23\n"
        self.names = ("_tectonica_ncnc_main", "_tectonica_ncnc_poa")
        self.modules = patch.dict(sys.modules)
        self.modules.start()
        self.addCleanup(self.modules.stop)
        self.cache = patch.dict(pinned_sources._LOADED)
        self.cache.start()
        self.addCleanup(self.cache.stop)
        for name in tuple(sys.modules):
            if any(name == prefix or name.startswith(prefix + ".") for prefix in self.names):
                self.fail("binding test requires an unoccupied namespace")
        self.selection = patch.object(tectonica, "checked_layers", return_value=self.selected)
        self.checked = self.selection.start()
        self.addCleanup(self.selection.stop)
        self.read_patch = patch.object(pinned_sources, "read_pinned", side_effect=self.read)
        self.reader = self.read_patch.start()
        self.addCleanup(self.read_patch.stop)

    def read(self, selected, path):
        self.assertIs(selected, self.selected, "N_CAPTURED_SELECTION")
        return self.bodies[Path(path)]

    def assert_package_removed(self):
        self.assertFalse(any(name == "_tectonica_ncnc_main" or
                             name.startswith("_tectonica_ncnc_main.")
                             for name in sys.modules), "N_PACKAGE_CLEANUP")

    def test_bound_reader_and_package(self):
        with stitch.load_sources(self.root) as (native, poa, provenance):
            self.assertEqual(native.scenarios.VALUE, 17, "N_CROSS_MODULE_BUFFER")
            self.assertIs(native.access.core, native.core, "N_CORE_IDENTITY")
            self.assertEqual(poa.VALUE, 23, "N_POA_BUFFER")
            self.assertEqual(set(native.source_sha256), {"core", "access", "control", "scenarios"}, "N_FOUR_BUFFERS")
            self.assertEqual(native.source_sha256,
                             {name.removesuffix(".py"): hashlib.sha256(body).hexdigest()
                              for name, body in self.native_bodies.items()}, "N_NATIVE_DIGESTS")
            self.assertEqual(provenance["NCNC_SOURCE_SHA256"], native.source_sha256,
                             "N_PROVENANCE_DIGESTS")
            self.assertEqual(provenance["NCNC_COMMIT"], self.selected["NCNC"][1], "N_NATIVE_PIN")
            self.assertEqual(provenance["PoA_COMMIT"], self.selected["PoA"][1], "N_POA_PIN")
            self.assertEqual(provenance["PoA_SOURCE_SHA256"],
                             hashlib.sha256(self.bodies[self.poa / "harness/seam_audit.py"]).hexdigest(),
                             "N_POA_DIGEST")
            self.assertIn("_tectonica_ncnc_main.core", sys.modules, "N_ACTIVE_PACKAGE")
        self.checked.assert_called_once_with(self.root)
        self.assertEqual([Path(call.args[1]) for call in self.reader.call_args_list],
                         [self.poa / "harness/seam_audit.py"] +
                         [self.ncnc / "harness/ncnc" / name for name in self.native_bodies],
                         "N_ONE_READ_PER_SOURCE")
        self.assert_package_removed()

    def test_main_calls_catalogue_inside_package(self):
        def calculate():
            self.assertIn("_tectonica_ncnc_main.core", sys.modules, "N_LIVE_CALLER")
            self.assertIs(stitch.NATIVE.core, stitch.core, "N_ACTIVE_NATIVE")
            self.assertIs(stitch.scenarios.core, stitch.core, "N_ACTIVE_TYPES")
            self.assertEqual(stitch.SOURCE_BINDING["NCNC_COMMIT"],
                             self.selected["NCNC"][1], "N_ACTIVE_BINDING")
            return 0
        with patch.object(stitch, "_run_catalogue", side_effect=calculate) as calculate_call:
            self.assertEqual(stitch.main(), 0, "N_PRODUCT_SUCCESS")
            calculate_call.assert_called_once_with()
        self.assertIsNone(stitch.NATIVE, "N_GLOBAL_RELEASE")
        self.assert_package_removed()

    def test_source_refusal_precedes_catalogue(self):
        def refuse(selected, path):
            if Path(path).name == "control.py":
                raise tectonica.Refusal("SOURCE_CONTENT_MISMATCH: NCNC/control.py")
            return self.read(selected, path)
        self.reader.side_effect = refuse
        with patch.object(stitch, "_run_catalogue") as calculate, redirect_stderr(io.StringIO()):
            self.assertEqual(stitch.main(), 2, "N_SOURCE_REFUSAL_STATUS")
            calculate.assert_not_called()
        self.assertIsNone(stitch.NATIVE, "N_REFUSED_GLOBAL_RELEASE")
        self.assert_package_removed()

    def test_exception_and_failed_result_cleanup(self):
        def native_refusal():
            raise stitch.core.HorizonError("fixture stop")
        for failure in ("exception", "native", "result"):
            with self.subTest(failure=failure):
                if failure == "exception":
                    replacement = patch.object(stitch, "_run_catalogue",
                                               side_effect=RuntimeError("fixture stop"))
                    expected = 2
                elif failure == "native":
                    replacement = patch.object(stitch, "_run_catalogue", side_effect=native_refusal)
                    expected = 2
                else:
                    replacement = patch.object(stitch, "_run_catalogue", return_value=1)
                    expected = 1
                stderr = io.StringIO()
                with replacement, redirect_stdout(io.StringIO()), redirect_stderr(stderr):
                    self.assertEqual(stitch.main(), expected, "N_FAILURE_STATUS")
                if failure == "native":
                    self.assertIn("NCNC: REFUSED HorizonError: fixture stop", stderr.getvalue(),
                                  "N_NATIVE_REFUSAL")
                self.assertIsNone(stitch.NATIVE, "N_FAILED_GLOBAL_RELEASE")
                self.assert_package_removed()


if __name__ == "__main__":
    unittest.main()
