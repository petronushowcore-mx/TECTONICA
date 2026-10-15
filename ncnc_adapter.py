"""Finite NCNC assurance records projected onto explicit PoA catalogue fibres.

This adapter preserves native history, specification, seal and mode evidence.
Catalogue seams are index encodings, not physical transitions. No arbitrary
plant conversion or numeric burden bridge is supplied. Authenticated recurrence
is limited to the native finite scenario update; Python mediation is not OS enforcement.
The reader passed to bound_package is trusted to bind each returned buffer to
its declared source commit. This module supplies package context and cache
separation; it does not establish an OS access boundary.
"""
from collections import defaultdict
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import re
import sys
from types import ModuleType, SimpleNamespace
from typing import NamedTuple


# Inputs used only by the declared counterfactual checks; no executor policy.
COUNTERFACTUAL_HORIZON = 1
RESET_LOAD = 0


class Refusal(Exception):
    pass


@contextmanager
def bound_package(read_body, root, namespace):
    """Execute four already bound buffers in a fresh private package context."""
    if not re.fullmatch(r"_tectonica_ncnc_[a-z0-9_]+", namespace):
        raise Refusal("PACKAGE_NAMESPACE_INVALID")
    if any(key == namespace or key.startswith(namespace + ".") for key in sys.modules):
        raise Refusal("PACKAGE_NAMESPACE_OCCUPIED")
    root = Path(root).resolve()
    names = ("core", "access", "control", "scenarios")
    paths = {name: root / "harness" / "ncnc" / (name + ".py") for name in names}
    bodies = {name: read_body(paths[name]) for name in names}
    owned = {}
    try:
        package = ModuleType(namespace)
        package.__package__ = namespace
        package.__path__ = []
        sys.modules[namespace] = package
        owned[namespace] = package
        modules = {}
        for name in names:
            qualified = namespace + "." + name
            module = ModuleType(qualified)
            module.__package__ = namespace
            module.__file__ = str(paths[name])
            sys.modules[qualified] = module
            owned[qualified] = module
            setattr(package, name, module)
            exec(compile(bodies[name], str(paths[name]), "exec"), module.__dict__)
            modules[name] = module
        yield SimpleNamespace(
            **modules,
            source_sha256={name: sha256(bodies[name]).hexdigest() for name in names},
        )
    finally:
        # Remove only entries whose object is still ours.
        for name, module in reversed(tuple(owned.items())):
            if sys.modules.get(name) is module:
                del sys.modules[name]


class Evidence(NamedTuple):
    case_id: str
    specification: object
    output: object
    assurance: object


def root_evidence(native, scenario, mode, runtime_regime="fixture", *, engine=None):
    """Compute a native root assurance, including its original seal when used."""
    core = native.core
    engine = core.ReservoirEngine() if engine is None else engine
    output = core.MinervaOperator(engine).generate(scenario.observation, scenario.spec)
    assurance = engine.assurance_context(
        mode, scenario.spec, output.history,
        scenario.spec.root_time, scenario.spec.horizon,
        runtime_regime=runtime_regime,
        seal=output.seal, prefix=core.Tail.empty(),
    )
    return Evidence(
        scenario.name + ":" + mode.value + ":" + assurance.digest, scenario.spec, output, assurance,
    )



class SuccessorEvidence(NamedTuple):
    prior: Evidence
    decision: object
    trace: object
    next_specification: object
    next_observation: object
    next_output: object
    recurrence: object


def successor_evidence(native, engine, scenario, prior, authority, decision, trace,
                       runtime_regime="fixture"):
    """Bind a native scenario successor using its charged fixture update.

    This is the native finite fixture update, not an arbitrary plant converter.
    The next root has a new seal; the recurrence retains both seal bindings.
    """
    control = native.control
    provenance = control.HistoryFutureRecurrence.provenance_token(
        prior.output.seal.seal_commitment, trace.digest,
    )
    next_spec, next_observation = native.scenarios.recurrence_update_inputs(
        scenario, trace.post_history, provenance,
    )
    recurrence, next_output = control.HistoryFutureRecurrence.advance(
        engine, prior.specification, prior.output, scenario.observation,
        prior.assurance, decision, authority, trace, next_spec, next_observation,
        next_runtime_regime=runtime_regime,
    )
    return SuccessorEvidence(
        prior, decision, trace, next_spec, next_observation, next_output, recurrence,
    )


def catalogue_audit(poa, records, observation, action):
    """Ask whether membership of one named action factors through this channel."""
    records = tuple(records)
    if not records:
        raise Refusal("EMPTY_CATALOGUE")
    if len({record.case_id for record in records}) != len(records):
        raise Refusal("DUPLICATE_CASE_ID")
    decode = {
        (poa.Seam(record.case_id, "catalogue", "catalogue", 0, True),): record
        for record in records
    }
    histories = tuple(decode)
    observe = lambda history: observation(decode[history])
    target = lambda history: action in decode[history].assurance.actions
    groups = defaultdict(list)
    for history in histories:
        groups[observe(history)].append(history)
    return {
        "factorable": poa.factors_through(histories, observe, target),
        "decisions": tuple(
            poa.fibre_decision(histories, observe, target, value).value
            for value in groups
        ),
    }




