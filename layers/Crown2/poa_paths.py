"""Certified Spectrum paths on the finite Identity / PoA two-loop carrier."""


def warrior_path_report(host_poa, native_data):
    """Read an endpoint and the ordered preservation witness from native Spectrum."""
    identity = host_poa.identity
    maps, _, _ = identity.certified_model(native_data)
    basis = native_data.certificate["model"]["homology_basis"]
    words = host_poa.CATALOGUE
    witness_pair = ("BAA", "BCC")
    records = {word: host_poa.history_record(native_data, word) for word in words}

    def endpoint(word):
        return host_poa.observe(records[word], "final_cycle_cost")

    def uninterrupted(word):
        return records[word]["P_eta_uninterrupted"]

    histories = {}
    composites = {}
    for word, row in records.items():
        # State after each ordered prefix differs from membership of its last event.
        composite = maps[word[0]]
        prefix_membership = [host_poa.membership(native_data, composite)]
        for event in word[1:]:
            composite = identity.compose(composite, maps[event])
            prefix_membership.append(host_poa.membership(native_data, composite))
        composites[word] = composite
        cycle, costs = endpoint(word)
        histories[word] = {
            "history_id": word,
            "ordered_word": row["events"],
            "endpoint": {
                "cycle": [[basis[edge], coefficient] for edge, coefficient in cycle],
                "cumulative_costs": list(costs),
            },
            "period_trace": row["periods"],
            "event_preserves_covector": row["P_eta_membership"],
            "prefix_composite_preserves_covector": prefix_membership,
            "uninterrupted": uninterrupted(word),
            "composite_preserves_covector": row["P_eta_composite_admitted"],
            "composite_covector_pullback": row["composite_covector_pullback"],
        }

    decisions = {
        word: native_data.poa.fibre_decision(words, endpoint, uninterrupted, endpoint(word)).value
        for word in words
    }
    return {
        "carrier": "Spectrum Identity / PoA certified two-loop graph",
        "endpoint_observation": "final_cycle_cost",
        "good_predicate": "P_eta_uninterrupted",
        "histories": histories,
        "witness_pair": list(witness_pair),
        "same_endpoint": endpoint("BAA") == endpoint("BCC"),
        "same_composite_map": composites["BAA"] == composites["BCC"],
        "good_factors_through_endpoint": native_data.poa.factors_through(
            words, endpoint, uninterrupted
        ),
        "endpoint_fibre_decisions": decisions,
    }
