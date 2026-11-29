"""Contracts of the finite boundary recomposition adapter on substituted carriers.

The pinned accounting carrier itself is read by the launcher's fourth child,
`recomposition_stitch.py`, not by these tests.
"""
from contextlib import redirect_stderr, redirect_stdout
from fractions import Fraction as F
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import identity_stitch
import poa_stitch
import recomposition_stitch as app
import tectonica


class RecompositionTests(unittest.TestCase):
    def setUp(self):
        self.upper = SimpleNamespace(X=set(range(5)), E=set(zip(range(4), range(1, 5))),
                                     C=F(2), phi_edge=lambda pair: F(1, 3))
        self.base = SimpleNamespace(poa=object(), commits={"PoA": "fixture"}, provenance={"fixture": True})

    def fixture(self):
        with patch.object(poa_stitch, "load_sources", return_value=self.base) as load, \
             patch.object(identity_stitch, "accounting_substrate", return_value=(self.upper, tuple(range(5)))):
            data = app.fixture(Path("source-fixture"))
            load.assert_called_once_with(Path("source-fixture"))
            return data

    def test_fixture(self):
        data = self.fixture()
        self.assertIs(data["base"], self.base)
        self.assertEqual(app.routes(data["graph"]), (((0, 1, 2, 3, 4), F(4, 3), 4),))
        self.assertEqual(data["source_provenance"], self.base.provenance)

    def test_route_membership_matches_enumeration(self):
        # is_route decides membership without enumerating; on every vertex word of up to
        # horizon + 2 vertices, one edge more than any route can have since every span is
        # positive, it must agree with membership in routes(graph).
        from itertools import product
        from random import Random
        generator, vertices = Random(20261128), (0, 1, 2, 3, 4)
        compared = listed_routes = 0
        for _ in range(24):
            edges = []
            for u, v in product(vertices, repeat=2):
                if generator.random() < 0.35:
                    span, cost = generator.choice((1, 2)), F(generator.randrange(4))
                    edges.append(app.Edge(u, v, cost, span, (app.Window(cost, span),)))
            graph = app.Graph(vertices, tuple(edges), F(2), 0, 4, generator.randrange(1, 5))
            listed = {path for path, _, _ in app.routes(graph)}
            listed_routes += len(listed)
            for length in range(1, graph.horizon + 3):
                for path in product(vertices, repeat=length):
                    self.assertEqual(app.is_route(graph, path), path in listed,
                                     ("R_ROUTE_EQUIVALENCE", graph.horizon, path))
                    compared += 1
        self.assertGreater(listed_routes, 0, "R_ROUTES_PRESENT")
        self.assertGreater(compared, listed_routes, "R_NON_ROUTES_PRESENT")

    def test_selected_route_is_checked_without_enumerating_routes(self):
        import person_adapter
        # Every step costs nothing and spans one tick; from the two middle vertices either
        # middle vertex or the goal follows, so horizon 60 has 2**60 - 1 routes. The edge
        # out of the goal adds no route, since a route stops at its first arrival.
        pairs = ((0, 3), (0, 1), (0, 2), (1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (2, 3), (3, 1))
        wide = app.Graph((0, 1, 2, 3), tuple(app.Edge(u, v, F(0), 1, (app.Window(F(0), 1),)) for u, v in pairs),
                         F(1), 0, 3, 60)
        person = SimpleNamespace(Window=lambda cost, span: (cost, span), validate=lambda trace: None)
        with patch.object(app, "routes", side_effect=AssertionError("R_ENUMERATED")):
            self.assertTrue(app.is_route(wide, (0, 3)), "R_DIRECT_SELECTED")
            self.assertFalse(app.is_route(wide, (0, 3, 1, 3)), "R_GOAL_ONLY_AT_END")
            self.assertEqual(person_adapter.project(wide, (0, 3), app, person), ((F(0), 1),),
                             "R_PROJECT_WITHOUT_ENUMERATION")

    def test_source_edges(self):
        self.upper.E.add((0, 4))
        with self.assertRaisesRegex(app.Refusal, "^SOURCE_EDGE_SET$"):
            self.fixture()

    def test_source_vertices(self):
        self.upper.X.add(5)
        with self.assertRaisesRegex(app.Refusal, "^SOURCE_VERTEX_SET$"):
            self.fixture()

    def test_source_capacity(self):
        self.upper.C = F(3)
        data = self.fixture()
        self.assertEqual(data["graph"].capacity, F(3), "SOURCE_CAPACITY_FIDELITY")

    def test_source_costs(self):
        self.upper.phi_edge = lambda pair: F(1, 4)
        with self.assertRaisesRegex(app.Refusal, "^ACTUAL_EDGE_COSTS$"):
            self.fixture()

    def test_checks_precede_success(self):
        with patch.object(app, "fixture", return_value={}), patch.object(app, "teeth", return_value=False), \
             patch.object(app, "result") as report, redirect_stdout(io.StringIO()):
            self.assertEqual(app.main([]), 1, "RECOMPOSITION_CHECK_FAILURE")
            report.assert_not_called()

    def test_source_refusal(self):
        with patch.object(app, "fixture", side_effect=tectonica.Refusal("SOURCE_CONTENT_MISMATCH")), \
             patch.object(app, "teeth") as checks, redirect_stderr(io.StringIO()) as error:
            self.assertEqual(app.main([]), 2)
            checks.assert_not_called()
            self.assertIn("SOURCE_CONTENT_MISMATCH", error.getvalue())


if __name__ == "__main__":
    unittest.main()
