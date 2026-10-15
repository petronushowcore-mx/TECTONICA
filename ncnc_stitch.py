"""Finite native recurrence catalogue and a same-horizon wear intervention.

Catalogue factorisation concerns only these two declared roots and this channel.
Fresh counterfactual seals do not preserve support of the original seal.
The disclosed shared test key below is a fixture; Python mediation is not host enforcement.
"""
from dataclasses import replace
from pathlib import Path
from contextlib import contextmanager
import sys

import tectonica
import pinned_sources
import ncnc_adapter as adapter

HERE = Path(__file__).resolve().parent
EXPECTED_TEETH = 7
COUNTERFACTUAL_HORIZON = adapter.COUNTERFACTUAL_HORIZON
RESET_LOAD = adapter.RESET_LOAD
ROWS = []
NATIVE = None
core = access = control = scenarios = poa = None
SOURCE_BINDING = None


def check(name, ok):
    ROWS.append({"name": name, "ok": bool(ok)})
    print(("ok " if ok else "RED ") + name)


def transition(fixture, action):
    engine = core.ReservoirEngine()
    prior = adapter.root_evidence(
        NATIVE, fixture, core.AssuranceMode.ADAPTIVE_ROBUST, engine=engine,
    )
    authority = control.TokenAuthority("public-fixture-issuer", bytes(range(32)), engine=engine)
    policy = control.EmptySupportPolicy(
        "public-fixture-empty", "1", "public-fixture-authority",
        control.EmptyDisposition.DEFER, "No action when the declared support is empty.",
    )
    enforcer = control.Enforcer(authority, policy)
    executor = control.MediatedExecutor(authority)
    time = fixture.spec.root_time
    token = authority.issue(
        prior.assurance, action, issued_at=time, expires_at=time,
        decision_version=enforcer.decision_version,
    )
    decision = enforcer.decide(
        prior.assurance, action, token, now=time, runtime_regime="fixture",
    )
    if decision.verdict is not control.EnforcementVerdict.ADMIT:
        raise RuntimeError("fixture step was not admitted: " + decision.reason)
    disturbance = fixture.spec.dynamics.disturbances(prior.output.history, action, time)[0]
    successor = fixture.spec.dynamics.successors(
        prior.output.history, action, disturbance, time,
    )[0]
    trace = executor.attempt(
        fixture.spec, prior.output.history, action, disturbance, successor, decision,
        time=time, runtime_regime="fixture",
    )
    linked = adapter.successor_evidence(
        NATIVE, engine, fixture, prior, authority, decision, trace,
    )
    return engine, prior, linked


def catalogue_observation(records, observation, action):
    """Record declared adapter refusals so later checks remain observable."""
    try:
        return adapter.catalogue_audit(poa, records, observation, action)
    except adapter.Refusal as exc:
        return {"refusal": str(exc)}


def _run_catalogue():
    fixture = scenarios.robust_branching_scenario()
    engine, before, linked = transition(fixture, "b")
    next_fixture = replace(
        fixture, spec=linked.next_specification, observation=linked.next_observation,
        history=linked.next_output.history,
    )
    after = adapter.root_evidence(
        NATIVE, next_fixture, core.AssuranceMode.ADAPTIVE_ROBUST, engine=engine,
    )
    records = (before, after)
    check("CASE_BOUND_CONTEXT",
          all(record.case_id.endswith(":" + record.assurance.digest) for record in records)
          and len({record.case_id for record in records}) == 2)
    check("RECURRENCE_ROOTS",
          linked.next_output.history == linked.trace.post_history
          and after.output.seal.seal_commitment == linked.next_output.seal.seal_commitment
          and (before.assurance.time, before.assurance.remaining,
               after.assurance.time, after.assurance.remaining) == (0, 2, 1, 1))

    contextual = catalogue_observation(
        records, lambda record: record.assurance.digest, "b",
    )
    check("JOINT_CATALOGUE",
          contextual == {"factorable": True, "decisions": ("admit", "reject")})
    # This explicit channel retains the scenario label and drops every root context.
    collapsed = catalogue_observation(
        records, lambda record: fixture.name, "b",
    )
    channel_cases = tuple(
        access.ChannelCase(record.case_id, fixture.name, "b" in record.assurance.actions)
        for record in records
    )
    collisions = access.find_fibre_collisions(channel_cases)
    check("LOST_CONTEXT_COLLISION",
          collapsed == {"factorable": False, "decisions": ("insufficient observation",)}
          and len(collisions) == 1 and access.exact_factorisation_map(channel_cases) is None)
    try:
        adapter.catalogue_audit(
            poa, (before, after._replace(case_id=before.case_id)),
            lambda record: record.assurance.digest, "b",
        )
    except adapter.Refusal as exc:
        duplicate_refused = str(exc) == "DUPLICATE_CASE_ID"
    else:
        duplicate_refused = False
    check("DUPLICATE_CONTEXT_REFUSED", duplicate_refused)

    wear_fixture = scenarios.wear_accumulation_scenario()
    wear_engine, wear_before, wear_linked = transition(wear_fixture, "step")
    native_wear = wear_linked.next_specification.viability.clause.ledger.phi_load
    check("WEAR_ACCUMULATION", native_wear == 2)
    # Both are NEW declarations at H=1. The actual recurrence ended at H=0.
    charged_spec = replace(wear_linked.next_specification, horizon=COUNTERFACTUAL_HORIZON)
    charged_clause = charged_spec.viability.clause
    reset_clause = replace(charged_clause, ledger=replace(charged_clause.ledger, phi_load=RESET_LOAD))
    # By construction reset_spec differs from charged_spec only in its viability rule.
    reset_spec = replace(
        charged_spec, viability=core.viability_rule_from_clause(
            reset_clause, ground_refs=charged_spec.viability.record.ground_refs,
        ),
    )
    charged_fixture = replace(
        wear_fixture, spec=charged_spec, observation=wear_linked.next_observation,
        history=wear_linked.next_output.history,
    )
    reset_fixture = replace(charged_fixture, spec=reset_spec)
    charged = adapter.root_evidence(
        NATIVE, charged_fixture, core.AssuranceMode.ADAPTIVE_ROBUST, engine=wear_engine,
    )
    reset = adapter.root_evidence(
        NATIVE, reset_fixture, core.AssuranceMode.ADAPTIVE_ROBUST, engine=wear_engine,
    )
    check("WEAR_CAUSAL_SUPPORT",
          charged.assurance.remaining == reset.assurance.remaining == 1
          and charged.assurance.history == reset.assurance.history
          and charged.assurance.time == reset.assurance.time
          and charged.assurance.actions == () and reset.assurance.actions == ("step",))
    result = {
        "checks": ROWS, "catalogue": [
            {"case_id": record.case_id, "assurance": record.assurance.canonical_data(),
             "seal": record.output.seal.seal_commitment} for record in records
        ],
        "recurrence": linked.recurrence.canonical_data(),
        "contextual": contextual, "collapsed": collapsed,
        "wear": {
            "actual_before_horizon": wear_before.assurance.remaining,
            "actual_after_horizon": wear_linked.next_specification.horizon,
            "actual_load": native_wear,
            "counterfactual_horizon": charged_spec.horizon,
            "charged_actions": charged.assurance.actions,
            "reset_actions": reset.assurance.actions,
            "charged_seal": charged.output.seal.seal_commitment,
            "reset_seal": reset.output.seal.seal_commitment,
            "trace": wear_linked.trace.canonical_data(),
        },
        "limits": "Finite declared catalogue; same-horizon counterfactual wear comparison with new seals. No privacy certificate, original-seal preservation, host nonbypassability or universal identity conclusion.",
    }
    result["sources"] = SOURCE_BINDING
    print(core.canonical_json(result))
    failed = [row["name"] for row in ROWS if not row["ok"]]
    print("NCNC CONTEXT: %d/%d; first_red=%s" % (
        len(ROWS) - len(failed), EXPECTED_TEETH, failed[0] if failed else "-",
    ))
    return 1 if failed or len(ROWS) != EXPECTED_TEETH else 0


@contextmanager
def load_sources(root=HERE):
    """Capture selected commits, load PoA, and bind four native NCNC buffers.

    The caller keeps the package alive for the whole finite calculation.
    Only Python module ownership is managed; this is not OS isolation.
    """
    selected = tectonica.checked_layers(Path(root))
    poa_path = selected["PoA"][0] / "harness/seam_audit.py"
    poa_module = pinned_sources._load(selected, "_tectonica_ncnc_poa", poa_path)
    with adapter.bound_package(
            lambda path: pinned_sources.read_pinned(selected, path),
            selected["NCNC"][0], "_tectonica_ncnc_main") as native:
        provenance = {
            "NCNC_COMMIT": selected["NCNC"][1],
            "PoA_COMMIT": selected["PoA"][1],
            "NCNC_SOURCE_SHA256": dict(native.source_sha256),
            "PoA_SOURCE_SHA256": poa_module._xiv_stitch_source_sha256,
        }
        yield native, poa_module, provenance


def main():
    global NATIVE, core, access, control, scenarios, poa, SOURCE_BINDING
    ROWS.clear()
    try:
        with load_sources() as (native, poa_module, provenance):
            NATIVE = native
            core, access = native.core, native.access
            control, scenarios = native.control, native.scenarios
            poa, SOURCE_BINDING = poa_module, provenance
            try:
                return _run_catalogue()
            except core.NCNCError as exc:
                # The pinned engine's own refusal family is a declared refusal: status 2.
                raise RuntimeError("%s: %s" % (type(exc).__name__, exc)) from exc
    except (tectonica.Refusal, adapter.Refusal, OSError, ValueError, RuntimeError) as exc:
        print("NCNC: REFUSED " + str(exc), file=sys.stderr)
        return 2
    finally:
        NATIVE = core = access = control = scenarios = poa = SOURCE_BINDING = None


if __name__ == "__main__":
    sys.exit(main())
