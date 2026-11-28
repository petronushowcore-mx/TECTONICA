"""Finite witness routing for a declared Spectrum composition.

The caller supplies verified readings, permissions, and lineage evidence.
A protocol here is serial, with declared prices and durations and no reuse.
"""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Scope:
    lineage: str
    epoch: str
    scale: str
    recipient: str


@dataclass(frozen=True)
class Reading:
    scope: Scope
    generation: int
    path: tuple[str, ...]
    value: int


@dataclass(frozen=True)
class Charge:
    cost: Fraction
    ticks: int


@dataclass(frozen=True)
class Witness:
    lineage: str
    generation: int
    spent: Fraction


def receive(scope, readings, allowed, approved_generations, budget, deadline):
    """Return the ordered route-and-value record after charging each traversal."""
    if (type(budget) is not int and not isinstance(budget, Fraction)) or budget < 0:
        raise ValueError("READ_BUDGET_LIMIT")
    if type(deadline) is not int or deadline < 0:
        raise ValueError("READ_DEADLINE_LIMIT")
    readings = tuple(readings)
    spent, elapsed = Fraction(0), 0
    if not readings:
        raise ValueError("EMPTY_RECORD")
    try:
        generations = tuple(approved_generations)
    except TypeError as error:
        raise ValueError("READ_APPROVED_GENERATIONS") from error
    if any(type(generation) is not int for generation in generations):
        raise ValueError("READ_APPROVED_GENERATIONS")
    approved = frozenset(generations)
    for reading in readings:
        if (reading.scope != scope or type(reading.generation) is not int
                or reading.generation not in approved):
            raise ValueError("READ_SCOPE")
        if type(reading.value) is not int:
            raise ValueError("READ_VALUE")
        if len(reading.path) < 2 or reading.path[-1] != scope.recipient:
            raise ValueError("RECEIVER")
        for edge in zip(reading.path, reading.path[1:]):
            if edge not in allowed:
                raise ValueError("READ_PERMISSION")
            charge = allowed[edge]
            if (not isinstance(charge.cost, Fraction) or charge.cost < 0
                    or type(charge.ticks) is not int or charge.ticks <= 0):
                raise ValueError("READ_CHARGE")
            spent += charge.cost
            elapsed += charge.ticks
            if spent > budget:
                raise ValueError("READ_BUDGET")
            if elapsed > deadline:
                raise ValueError("READ_DEADLINE")
    return tuple((row.path, row.value) for row in readings), spent, elapsed


def possible_answers(cases, record):
    """Filter a fixed model catalogue using entire atomic route-and-value entries."""
    record = tuple(record)  # A one-shot iterable must reach every case.
    answers = frozenset(target for observation, target in cases
                        if all(path in observation and type(value) is int
                               and type(observation[path]) is int and observation[path] == value
                               for path, value in record))
    if not answers:
        raise ValueError("INCOMPATIBLE_RECORD")
    return answers


def drift_components(differences, anchors=None):
    """Exact scalar differences from one epoch, returning each component's offsets.

    Each result has a reference vertex, whether scope is anchored, and its values.
    Backwards algebra uses the negative difference from the same delivered item.
    """
    links = defaultdict(list)
    for left, right, value in differences:
        if not isinstance(value, Fraction):
            raise ValueError("EXACT_DRIFT")
        links[left].append((right, value))
        links[right].append((left, -value))
    anchors = {} if anchors is None else anchors
    for vertex, value in anchors.items():
        if not isinstance(value, Fraction):
            raise ValueError("EXACT_ANCHOR")
        links[vertex]

    offsets = {}
    components = []
    for root in sorted(links):
        if root in offsets:
            continue
        offsets[root] = Fraction(0)
        pending = [root]
        members = []
        while pending:
            vertex = pending.pop()
            members.append(vertex)
            for neighbour, difference in links[vertex]:
                proposed = offsets[vertex] + difference
                if neighbour not in offsets:
                    offsets[neighbour] = proposed
                    pending.append(neighbour)
                elif offsets[neighbour] != proposed:
                    raise ValueError("DRIFT_CONFLICT")
        reference = next((v for v in sorted(members) if v in anchors), None)
        shift = Fraction(0) if reference is None else anchors[reference] - offsets[reference]
        values = {v: offsets[v] + shift for v in sorted(members)}
        if any(v in anchors and values[v] != anchors[v] for v in members):
            raise ValueError("ANCHOR_CONFLICT")
        components.append((root if reference is None else reference, reference is not None, values))
    return tuple(components)


def renew_witness(current, generation, service_cost, preservation_confirmed, *,
                  approved_transitions=frozenset()):
    """Continue a line with separate preservation evidence and renewal permission.

    The trusted caller supplies approved (lineage, current generation, next
    generation) tuples for this operation.
    """
    if preservation_confirmed is not True:
        raise ValueError("LINEAGE_UNESTABLISHED")
    if (type(current.generation) is not int or type(generation) is not int
            or generation <= current.generation):
        raise ValueError("WITNESS_GENERATION")
    if not isinstance(service_cost, Fraction) or service_cost < 0:
        raise ValueError("SERVICE_COST")
    transition = (current.lineage, current.generation, generation)
    if (type(current.lineage) is not str or type(approved_transitions) is not frozenset
            or not any(type(grant) is tuple and tuple(map(type, grant)) == (str, int, int)
                       and grant == transition for grant in approved_transitions)):
        raise ValueError("WITNESS_PERMISSION")
    return Witness(current.lineage, generation, current.spent + service_cost)
