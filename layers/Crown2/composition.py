"""Executable correspondence between the two native carriers and the published claims."""
from .crown2 import budget_observation, join_path_evidence, path_observation


def _joint(paths, reading):
    return {
        "boundary_BAA_prefix_BAA": join_path_evidence(paths, reading, "BAA", "BAA"),
        "boundary_BAA_prefix_BCC": join_path_evidence(paths, reading, "BAA", "BCC"),
    }


# Dependencies both determine evaluation order and travel with the observer report.
# References point to the mathematical condition exercised at each connection.
CONNECTIONS = (
    ("poa", ("poa_histories",), "Mirrors M1; Warrior III C3-C4; Body IV sections 2-4", path_observation),
    ("joint_witnesses", ("poa_histories", "poa"), "Mirrors section 5, one history for all obligations", _joint),
    ("deltae", ("deltae_snapshot",), "Mirrors M1; Body IV sections 2-4, declared observation channels", budget_observation),
)


def compose(poa_histories, deltae_snapshot):
    available = {"poa_histories": poa_histories, "deltae_snapshot": deltae_snapshot}
    report = {}
    links = []
    for name, dependencies, reference, evaluate in CONNECTIONS:
        if name in available or any(key not in available for key in dependencies):
            raise ValueError("invalid dependency order at " + name)
        value = evaluate(*(available[key] for key in dependencies))
        available[name] = report[name] = value
        links.append({"result": name, "reads": list(dependencies), "source": reference})
    report["correspondence"] = links
    report["poa"]["example"] = {word: poa_histories["histories"][word] for word in ("BAA", "BCC")}
    return report
