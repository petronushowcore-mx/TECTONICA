"""Attach a scoped witness-routing verdict to an evaluated Crown 2 observation."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from layers.Crown2.relations import Channel, HistoryClass, fibre_sufficiency

from . import witness_routes_stitch
from .witness_routes_stitch import Scope, receive


SCHEMA = "spectrum.witness-routes.v1"


def _crown2_epoch(report):
    if report["schema"] != "spectrum.crown2.v1":
        raise ValueError("CROWN2_SCHEMA")
    observer = report["observer_reports"]
    mirrors = observer["reports"]["mirrors"]
    if (observer["selector_unchanged"] is not True or mirrors["view"] != "observer"
            or mirrors["active"] is not True or mirrors["schema"] != "crown2.budget-fibres.v1"):
        raise ValueError("CROWN2_OBSERVER")
    fields = (observer["snapshot"], observer["native_pulse"], observer["tick"])
    return json.dumps(fields, separators=(",", ":"))


def scope_from_crown2(report, *, lineage, scale, recipient):
    """Bind the route record to the expanded observer pulse for the actual snapshot."""
    return Scope(lineage, _crown2_epoch(report), scale, recipient)


def budget_witness(report, *, scope, action, readings, allowed, approved_generations,
                   budget, deadline, route_observations):
    """Refine one Delta E budget question using verified reads and modelled channels.

    route_observations has one complete channel projection per native compatible
    root. Its entries map routes to exact integers and share the native case IDs.
    The recorder supplies the measured readings and a bound scope independently.
    """
    observed_scope = scope_from_crown2(
        report, lineage=scope.lineage, scale=scope.scale, recipient=scope.recipient)
    if scope != observed_scope:
        raise ValueError("CROWN2_EPOCH")
    deltae_actions = report["deltae"]["by_action"]
    mirrors_actions = report["observer_reports"]["reports"]["mirrors"]["body"]["by_action"]
    if not isinstance(action, str) or action not in deltae_actions or action not in mirrors_actions:
        raise ValueError("CROWN2_ACTION")
    row = deltae_actions[action]
    mirrors = mirrors_actions[action]
    targets = row["budget_survives_by_root"]
    if (targets != mirrors["budget_survives_by_root"]
            or any(type(value) is not bool for value in targets.values())
            or any(type(value) is not bool for value in mirrors["budget_survives_by_root"].values())):
        raise ValueError("CROWN2_TARGET")
    if set(route_observations) != set(targets):
        raise ValueError("CROWN2_HISTORY_CLASS")

    readings = tuple(readings)
    record, spent, elapsed = receive(
        scope, readings, allowed, approved_generations, budget, deadline)
    history_class = HistoryClass(report["deltae"]["class"], scope.epoch, targets)
    paths = tuple(path for path, _ in record)
    projection = {}
    for history, observed in route_observations.items():
        values = tuple(observed.get(path) for path in paths)
        if any(type(value) is not int for value in values):
            raise ValueError("CROWN2_ROUTE_PROJECTION")
        projection[history] = values
    sufficiency = fibre_sufficiency(
        Channel(history_class, projection), Channel(history_class, targets))
    received_values = tuple(value for _, value in record)
    witnesses = {}
    for history in history_class.history_ids:
        if projection[history] == received_values:
            witnesses.setdefault(targets[history], history)
    if not witnesses:
        raise ValueError("INCOMPATIBLE_RECORD")
    observed_pair = (witnesses[False], witnesses[True]) if len(witnesses) == 2 else None
    # The report names the reading scope and each reading's witness generation, in record order.
    return {"schema": SCHEMA, "view": "observer",
            "epoch": scope.epoch, "lineage": scope.lineage, "scale": scope.scale,
            "recipient": scope.recipient,
            "generations": [reading.generation for reading in readings],
            "class": history_class.name, "action": action,
            "possible_budget_verdicts": sorted(witnesses),
            "all_fibres_sufficient": sufficiency.sufficient,
            "mixed_pair": sufficiency.mixed_pair, "observed_mixed_pair": observed_pair,
            "read_cost": [spent.numerator, spent.denominator], "read_ticks": elapsed}


def _observation_spec(native):
    sources = (Path(__file__), Path(witness_routes_stitch.__file__))
    inventory = [(source.name, sha256(source.read_bytes()).hexdigest()) for source in sources]
    digest = sha256(native.json_body(inventory)).hexdigest()
    source = native.ReportSource("WitnessRoutes", "budget-witness", SCHEMA, digest,
                                 "scoped-crown2-budget-witness")
    return native.ReportSpec(source, SCHEMA, "observer", True)


def _collect_witness_echo(bounded, actual, spec, body):
    import cycle
    import reports as native

    base = bounded.registry
    registry = replace(base, constituents=base.constituents + (spec.source.layer,),
                       native_specs=base.native_specs + (spec,))
    parent = replace(actual.parent, registry=registry.identity)
    _, pulse = cycle.view_pulses(registry, parent)
    echoes = tuple(replace(echo, pulse=pulse.identity) for echo in actual.echoes)
    witness = native.NativeEcho(spec.source, spec.schema, pulse.identity, actual.history.identity,
                                actual.history.tick, body)
    observed = cycle.collect_cycle(bounded.canon, actual.history, registry, parent, (),
                                   echoes + (witness,))
    return parent, observed


def attach_witness_observation(bounded, crown2_report, *, scope, action, readings, allowed,
                               approved_generations, budget, deadline, route_observations):
    """Evaluate and collect a Witness Routes result on the native observer channel.

    Use the same source-checked native worker as Crown 2. Its bounded example
    carries only native echoes. Numeric cycles require their own attachment path.
    """
    import reports as native

    if bounded.registry.numeric_layers:
        raise ValueError("WITNESS_NATIVE_CYCLE")
    _crown2_epoch(crown2_report)
    actual = bounded.case("actual")
    original = bounded.observe(actual)
    if not original.complete or original.native_result is None:
        raise ValueError("WITNESS_NATIVE_INPUT")
    crown2 = crown2_report["observer_reports"]
    if (crown2["snapshot"], crown2["tick"], crown2["captured_parent_pulse"],
            crown2["captured_native_pulse"]) != (actual.history.identity, actual.history.tick,
                                                  original.parent, original.native_result.pulse):
        raise ValueError("WITNESS_NATIVE_INPUT")
    witness_report = budget_witness(crown2_report, scope=scope, action=action, readings=readings,
                                    allowed=allowed, approved_generations=approved_generations,
                                    budget=budget, deadline=deadline,
                                    route_observations=route_observations)
    parent, observed = _collect_witness_echo(bounded, actual, _observation_spec(native),
                                            native.json_body(witness_report))
    if not observed.complete:
        raise ValueError("WITNESS_OBSERVATION: " + repr(observed.problems))
    if observed.for_selector() != original.for_selector():
        raise ValueError("WITNESS_SELECTOR_VIEW")
    return parent, observed
