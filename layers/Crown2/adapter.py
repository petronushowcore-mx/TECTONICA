"""Read one finite native Delta E example. The actual root is the observed snapshot;
the other compatible roots and the hypothetical successors are reported with their roles.

The selector classes are equality classes of full native retained transcripts,
including own actions. An observer can additionally inspect host burdens and
hypothetical outcomes. Neither the examples nor their budget arithmetic supplies
a historical operator transport. capture() returns ordinary JSON-compatible data.
"""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import Literal, TypedDict


class BudgetEvidence(TypedDict):
    capacity: list[int]
    trace: list
    prefix_budgets: list
    whole_survival: bool


class Observer(TypedDict):
    position: list
    centre: list
    burden: list[int]


class Row(TypedDict):
    case: str
    role: Literal["observed", "compatible_alternative", "hypothetical_successor"]
    predecessor: str | None
    action: str | None
    tick: int
    permitted_view: int
    observer: Observer
    budget: BudgetEvidence


class NativeProjection(TypedDict):
    schema: str
    horizon: int
    actual: str
    actual_snapshot: str
    actual_parent_pulse: str
    actual_tick: int
    compatible_roots: list[str]
    actions: list[str]
    permitted_actions: list[str]
    selected: str | None
    historical_transport: Literal["unknown"]
    rows: list[Row]
    initial_native_calls: dict[str, int]
    future_native_calls: dict[str, int]


class Evidence(NativeProjection):
    observer_reports: dict


# Runtime sources and fixture inputs of the supported native profile, ordered
# by repository-relative path. The host separately verifies its repository pins.
# A Delta E revision that changes a non-Markdown file under self_observation, outside its
# __pycache__ directories, needs the new digest.
PROFILE_SHA256 = "1d80ea9933b135efd631a42829506c5232e222a809e52c1007d516fcddd8724c"


def _stage_native_profile(root: Path, destination: Path) -> None:
    """Stage the exact buffers used to check the native profile digest."""
    root = root.resolve(strict=True)
    source = root / "layers" / "DeltaE" / "self_observation"
    if source.resolve(strict=True) != source or not source.is_dir():
        raise ValueError("unexpected native layer path")
    if destination.resolve().is_relative_to(source):
        raise ValueError("native profile staging directory is inside the source tree")
    seal = hashlib.sha256()
    for path in sorted(source.rglob("*"), key=lambda p: p.relative_to(source).as_posix()):
        rel = path.relative_to(source)
        if "__pycache__" in rel.parts:
            continue
        attrs = getattr(path.lstat(), "st_file_attributes", 0)
        if path.is_symlink() or attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError("linked native source: " + rel.as_posix())
        if path.is_file() and path.suffix.lower() != ".md":
            body = path.read_bytes()
            name = rel.as_posix().encode("utf-8")
            seal.update(len(name).to_bytes(4, "big"))
            seal.update(name)
            seal.update(hashlib.sha256(body).digest())
            target = destination / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)
    if seal.hexdigest() != PROFILE_SHA256:
        raise ValueError("unsupported native profile bytes")


def _pair(value: Fraction) -> list[int]:
    return [value.numerator, value.denominator]


def _rational(raw) -> Fraction:
    if (not isinstance(raw, list) or len(raw) != 2 or
            any(type(n) is not int for n in raw) or raw[1] <= 0):
        raise ValueError("invalid exact fraction in Person echo")
    value = Fraction(*raw)
    if _pair(value) != raw:
        raise ValueError("noncanonical exact fraction in Person echo")
    return value


def _budget(body: bytes) -> BudgetEvidence:
    """Recompute exact prefix balances from capacity and cost/span observations."""
    packet = json.loads(body)
    if packet["schema"] != "person-budget":
        raise ValueError("expected native person-budget")
    capacity = _rational(packet["capacity"])
    trace = packet["trace"]
    if capacity <= 0 or not isinstance(trace, list) or not trace:
        raise ValueError("positive capacity and nonempty native trace required")
    remaining = capacity
    tick = 0
    balances = []
    first_crossing = None
    for index, (cost_pair, span) in enumerate(trace, 1):
        cost = _rational(cost_pair)
        if cost < 0 or type(span) is not int or span <= 0:
            raise ValueError("invalid native window")
        remaining -= cost
        tick += span
        balances.append([_pair(remaining), tick])
        if remaining <= 0 and first_crossing is None:
            first_crossing = [index, tick]
    survives = first_crossing is None
    # JSON avoids accepting True as the integer 1 in a nested native record.
    if (json.dumps(packet["prefix_budgets"]) != json.dumps(balances)
            or json.dumps(packet["first_crossing"]) != json.dumps(first_crossing)
            or packet["final_survival"] is not (remaining > 0)
            or packet["whole_survival"] is not survives):
        raise ValueError("native Person report disagrees with its trace")
    return {"capacity": _pair(capacity), "trace": trace,
            "prefix_budgets": balances, "whole_survival": survives}


def _coordinate(point) -> list:
    chart, axes, values = point.data()
    return [chart, list(axes), [list(value) for value in values]]


def _collect(build, assess, permit_takeover: bool):
    # These are the two normal entry operations of spectrum_observation.run().
    # The unabridged assessment also retains the native hypothetical Person echoes.
    bounded, assessment, choice = assess(build(), permit_takeover=permit_takeover)
    bridge = bounded.bridge()
    roots = list(bridge.information(*bounded.context()))
    actual = bounded.case("actual")
    transcripts = {r.node: r.transcript for r in bridge.records}
    view_ids = {}
    rows = []
    for case in bounded.cases:
        if case.predecessor is None:
            if case.name not in roots:
                continue
            role = "observed" if case.name == actual.name else "compatible_alternative"
        elif case.predecessor in roots:
            role = "hypothetical_successor"
        else:
            continue
        retained = transcripts[case.name]
        permitted = dict(retained.views[-1].native_payloads)
        person = _budget(permitted[("Person", "budget")])
        position = case.history.positions[-1]
        rows.append({"case": case.name, "predecessor": case.predecessor,
                     "action": case.action, "role": role, "tick": case.history.tick,
                     "permitted_view": view_ids.setdefault(retained, len(view_ids)),
                     "observer": {"position": _coordinate(position), "centre": _coordinate(case.history.centre),
                                  "burden": _pair(case.history.burden)},
                     "budget": person})
    projection: NativeProjection = {
            "schema": "crown2.native-evidence.v1", "horizon": 1, "actual": actual.name,
            "actual_snapshot": actual.history.identity, "actual_parent_pulse": actual.parent.identity,
            "actual_tick": actual.history.tick,
            "compatible_roots": roots, "actions": [a.name for a in bridge.model.actions],
            "permitted_actions": list(assessment.mask), "selected": choice,
            "historical_transport": "unknown", "rows": rows,
            "initial_native_calls": dict(bounded.calls),
            "future_native_calls": {"Person": bounded.future_person_calls}}
    return bounded, projection


def _worker(root: Path, permit_takeover: bool) -> Evidence:
    with TemporaryDirectory(prefix="spectrum-native-") as directory:
        native = Path(directory)
        _stage_native_profile(root, native)
        sys.path.insert(0, str(native))
        sys.path.append(str(Path(__file__).resolve().parents[2]))
        import spectrum_observation
        from layers.Crown2.observer_reports import emit_observer_reports
        bounded, projection = _collect(spectrum_observation.budget.build,
                                       spectrum_observation.assess_example, permit_takeover)
        return {**projection, "observer_reports": emit_observer_reports(bounded, projection)}


def capture(spectrum_root: Path, *, permit_takeover: bool = True) -> Evidence:
    """Collect a single native execution in a fresh, isolated stdlib interpreter."""
    if type(permit_takeover) is not bool:
        raise ValueError("permit_takeover must be Boolean")
    optimization = ["-" + "O" * sys.flags.optimize] if sys.flags.optimize else []
    proc = subprocess.run([sys.executable, "-I", "-B", "-S", *optimization, str(Path(__file__).resolve()),
                           "--native-capture", str(Path(spectrum_root).resolve(strict=True)),
                           "allow" if permit_takeover else "deny"], capture_output=True)
    if proc.returncode:
        raise ValueError("native capture failed: " +
                         proc.stderr.decode("utf-8", errors="replace").strip())
    return json.loads(proc.stdout)


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "--native-capture" or sys.argv[3] not in ("allow", "deny"):
        raise SystemExit("Use capture(spectrum_root, permit_takeover=...)")
    print(json.dumps(_worker(Path(sys.argv[2]), sys.argv[3] == "allow"), allow_nan=False))
