"""Finite observer for the Spectrum PoA catalogue and the one-step Delta E example."""
from .relations import Channel, HistoryClass, common_history, compare_channels, fibre_sufficiency, ordered_seam_witness


def _fibre(view, target):
    result = fibre_sufficiency(view, target)
    return {"sufficient": result.sufficient, "mixed_pair": result.mixed_pair}


def _join(scope, obligations):
    result = common_history(scope, obligations)
    return {"status": result.status, "histories": sorted(result.history_ids)}


def path_observation(native):
    """Evaluate the three questions on the same native fixed-initial-cycle catalogue."""
    rows = native["histories"]
    scope = HistoryClass("Spectrum PoA three-switch catalogue", "Identity certificate initial cycle", tuple(rows))
    endpoints, period_views, expanded, complete, recovered = {}, {}, {}, {}, {}
    for name, row in rows.items():
        sequence = row["ordered_word"]
        if name != row["history_id"] or "".join(sequence) != name or len(sequence) != 3:
            raise ValueError("history key does not match its native word")
        membership = row["event_preserves_covector"]
        if len(membership) != len(sequence):
            raise ValueError("incomplete native event table")
        seams = tuple(str(index) for index in range(len(sequence)))
        calculated = ordered_seam_witness(seams, dict(zip(seams, membership)))
        if type(row["uninterrupted"]) is not bool or calculated is not row["uninterrupted"]:
            raise ValueError("ordered membership disagrees with the native uninterrupted predicate")
        # The final graph cycle is a boundary reading. The extended instrument also records
        # the switch label at each seam; it never reads the covector preservation verdict.
        end = row["endpoint"]
        endpoints[name] = (tuple(tuple(term) for term in end["cycle"]), tuple(end["cumulative_costs"]))
        period_views[name] = (endpoints[name], tuple(row["period_trace"]))
        expanded[name] = (endpoints[name], tuple(sequence))
        complete[name] = calculated
        recovered[name] = row["composite_preserves_covector"]
    boundary, periods, extended, target = (Channel(scope, v) for v in (endpoints, period_views, expanded, complete))
    return {
        "class": scope.name, "histories": len(rows), "target": "uninterrupted preservation of the fixed covector",
        "warrior": {"per_history": complete,
                    "composite_preserved_after_loss": sorted(k for k in rows if recovered[k] and not complete[k])},
        "mirrors": {"boundary": _fibre(boundary, target), "with_period_trace": _fibre(periods, target),
                    "with_switch_labels": _fibre(extended, target)},
        "body": {"period_trace_relative_to_boundary": compare_channels(periods, boundary),
                 "switch_labels_relative_to_boundary": compare_channels(extended, boundary)},
    }


def budget_observation(evidence):
    """Read future Person evidence conditional on each possible action and compatible root."""
    if type(evidence["horizon"]) is not int or evidence["horizon"] != 1:
        raise ValueError("this observation has a one-step horizon")
    ids = tuple(evidence["compatible_roots"])
    scope = HistoryClass("Delta E compatible roots", evidence["actual"], ids)
    root_rows = [r for r in evidence["rows"] if r["role"] in ("observed", "compatible_alternative")]
    roots = {row["case"]: row for row in root_rows}
    observed = [r["case"] for r in root_rows if r["role"] == "observed"]
    if len(roots) != len(root_rows) or set(roots) != set(ids) or observed != [evidence["actual"]]:
        raise ValueError("incomplete Delta E root population")
    observations = {h: roots[h]["permitted_view"] for h in ids}
    visible = Channel(scope, observations)
    by_action = {}
    for action in evidence["actions"]:
        outcomes = [r for r in evidence["rows"] if r["role"] == "hypothetical_successor" and r["action"] == action]
        branches = {r["predecessor"]: r for r in outcomes}
        if set(branches) != set(ids) or len(outcomes) != len(ids):
            raise ValueError("expected one hypothetical successor per root and action")
        alive = {h: branches[h]["budget"]["whole_survival"] for h in ids}
        # An observer can inspect the alternative's pre-action burden in this model.
        # It is deliberately excluded from the permitted channel above.
        refined = Channel(scope, {h: (observations[h], tuple(roots[h]["observer"]["burden"])) for h in ids})
        if any(type(value) is not bool for value in alive.values()):
            raise ValueError("invalid native Person budget verdict")
        budget = Channel(scope, alive)
        by_action[action] = {
            "permitted_view": _fibre(visible, budget), "observer_view": _fibre(refined, budget),
            "observer_relative_to_permitted": compare_channels(refined, visible),
            "budget_survives_by_root": alive, "all_roots_survive": all(alive.values()),
        }
    return {"class": scope.name, "horizon": 1, "by_action": by_action,
            "history_transport": evidence["historical_transport"],
            "native_decision": {"permitted_actions": evidence["permitted_actions"], "selected": evidence["selected"]}}


def join_path_evidence(native, path, boundary_word, extension_prefix):
    """Find a single native history meeting the supplied readings and the path obligation."""
    rows = native["histories"]
    if boundary_word not in rows or not extension_prefix or any(c not in "ABC" for c in extension_prefix):
        raise ValueError("expected a native boundary word and a nonempty switch prefix")
    scope = HistoryClass("Spectrum PoA three-switch catalogue", "Identity certificate initial cycle", tuple(rows))
    boundary = rows[boundary_word]["endpoint"]
    claimed = path["warrior"]["per_history"]
    if set(claimed) != set(rows) or any(claimed[h] is not rows[h]["uninterrupted"] for h in rows):
        raise ValueError("path evidence disagrees with the supplied native history table")
    criteria = [Channel(scope, {h: row["endpoint"] == boundary for h, row in rows.items()}),
                Channel(scope, {h: h.startswith(extension_prefix) for h in rows}),
                Channel(scope, claimed)]
    return _join(scope, criteria)
