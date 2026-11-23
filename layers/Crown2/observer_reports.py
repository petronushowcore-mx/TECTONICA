"""Attach three observer projections to the captured Delta E budget snapshot.

The expanded registry gets its own parent and child bindings. It reuses the
captured history, cost, tick and immutable native bodies. It does not charge
another observation or execute the producers on the hypothetical branches.
The separate PoA catalogue has no pulse in this Delta E packet.
"""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

from .crown2 import budget_observation


PROJECTIONS = {
    "mirrors": ("budget-fibres", "one-step future budget on compatible roots"),
    "warrior": ("historical-transport", "ordered operator transport on the actual history"),
    "body": ("channel-refinement", "pre-action observer burden and the permitted transcript"),
}


def _producer_revision(native):
    # All three local projections consume the same implementation bundle.
    # These hashes identify the code that produced the bodies, not the papers.
    directory = Path(__file__).resolve().parent
    return sha256(native.json_body([
        [name, sha256((directory / name).read_bytes()).hexdigest()]
        for name in ("adapter.py", "crown2.py", "observer_reports.py", "relations.py")
    ])).hexdigest()


def _verdicts(bounded, evidence):
    observation = budget_observation(evidence)
    roots = {row["case"]: row for row in evidence["rows"]
             if row["role"] in ("observed", "compatible_alternative")}
    futures = {(case.predecessor, case.action): case for case in bounded.cases
               if case.predecessor in roots}
    mirrors, body = {}, {}
    for action, row in observation["by_action"].items():
        targets = {name: futures[name, action].budget for name in roots}
        if (any(type(value) is not bool for value in targets.values()) or
                any(row["budget_survives_by_root"][name] is not value for name, value in targets.items())):
            raise ValueError("future budget disagrees with native successor")
        readings = {}
        for key in ("permitted_view", "observer_view"):
            fibre = row[key]
            pair = fibre["mixed_pair"]
            if fibre["sufficient"] is False:
                if not isinstance(pair, (list, tuple)) or len(pair) != 2 or any(h not in roots for h in pair):
                    raise ValueError("expected a concrete mixed fibre pair")
                a, b = pair
                if (roots[a]["permitted_view"] != roots[b]["permitted_view"] or targets[a] == targets[b]
                        or (key == "observer_view" and
                            bounded.case(a).history.burden != bounded.case(b).history.burden)):
                    raise ValueError("mixed fibre pair disagrees with view or native future verdicts")
            elif pair is not None:
                raise ValueError("unexpected mixed fibre pair")
            readings[key] = fibre
        mirrors[action] = {**readings, "budget_survives_by_root": targets}
        body[action] = row["observer_relative_to_permitted"]
    if evidence["historical_transport"] != "unknown":
        raise ValueError("this Delta E profile supplies no historical operator transport")
    return {
        "mirrors": {"class": observation["class"], "horizon": 1, "by_action": mirrors},
        "warrior": {"status": "unknown", "target": "historical operator transport",
                    "reason": "No per-seam operator memberships are supplied on this snapshot."},
        "body": {"class": observation["class"], "by_action": body,
                 "left": "permitted transcript plus pre-action burden", "right": "permitted transcript"},
    }


def emit_observer_reports(bounded, evidence):
    """Collect active observer-only native reports using one evaluated host Example.

    The caller loads the source-checked Delta E modules in its isolated
    worker. No native imports or fixture loading occur at module import time.
    """
    import cycle
    import reports as native

    actual = bounded.case("actual")
    history = actual.history
    if (evidence["actual"], evidence["actual_snapshot"], evidence["actual_parent_pulse"],
            evidence["actual_tick"]) != (actual.name, history.identity, actual.parent.identity, history.tick):
        raise ValueError("Crown 2 evidence belongs to another snapshot or pulse")
    original = bounded.observe(actual)
    if not original.complete or original.native_result is None:
        raise ValueError("incomplete captured Delta E packet")
    before = original.for_selector()
    verdicts = _verdicts(bounded, evidence)
    digest = _producer_revision(native)
    specs = {
        key: native.ReportSpec(native.ReportSource("Crown2", projection, "spectrum.crown2.v1", digest, context),
                               "crown2." + projection + ".v1", "observer", True)
        for key, (projection, context) in PROJECTIONS.items()
    }
    old_registry = bounded.registry
    registry = replace(old_registry, constituents=old_registry.constituents + ("Crown2",),
                       native_specs=old_registry.native_specs + tuple(specs.values()))
    parent = replace(actual.parent, registry=registry.identity)
    _, child = cycle.view_pulses(registry, parent)
    # Original collection above must accept all old echo bindings before they
    # may be re-enveloped in the expanded registry. Payload bytes stay intact.
    echoes = tuple(replace(echo, pulse=child.identity) for echo in actual.echoes)
    echoes += tuple(native.NativeEcho(spec.source, spec.schema, child.identity, history.identity,
                                      history.tick, native.json_body(verdicts[key])) for key, spec in specs.items())
    # collect_cycle calls the native collect_reports, also enforcing outer
    # registry, snapshot, tick and cost before the selector can see the packet.
    collected = cycle.collect_cycle(bounded.canon, history, registry, parent, (), echoes)
    if not collected.complete:
        raise ValueError("expanded Delta E packet refused: " + repr(collected.problems))
    after = collected.for_selector()
    if after != before:
        raise ValueError("observer projections changed the native selector view")
    report_rows = {spec.source.key: (spec, payload) for spec, payload in collected.native_result.entries}
    reports = {}
    for key, expected in specs.items():
        spec, payload = report_rows[expected.source.key]
        reports[key] = {"projection": spec.source.projection, "context": spec.source.context,
                        "schema": spec.schema, "view": spec.view, "active": spec.active,
                        "consumed_sha256": spec.source.consumed_sha256, "body": json.loads(payload)}
    return {"snapshot": history.identity, "tick": history.tick, "parent_pulse": parent.identity,
            "native_pulse": child.identity, "captured_parent_pulse": actual.parent.identity,
            "captured_native_pulse": original.native_result.pulse,
            "selector_unchanged": True, "selector_payload_count": len(after.native_payloads),
            "reports": reports}
