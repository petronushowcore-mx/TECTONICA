"""Finite relations for a named sample of histories at one root.

Mirrors M1 is fibre constancy of a supplied target on that sample. The
common-history test is the rooted intersection premise of §5. It does not
establish the inter-system transport and lifting conditions of M6. Warrior
C3–C4 concerns persistence along a given ordered history. Body IV N1/F-e
compares channel partitions on the same cases. All results are relative to
the declared population, supplied observations and reference labels.
"""

from collections.abc import Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from types import MappingProxyType


def _identifier(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


@dataclass(frozen=True)
class HistoryClass:
    """The class name, root and complete set of distinct history IDs."""

    name: str
    root: str
    history_ids: tuple[str, ...]

    def __init__(self, name: str, root: str, history_ids: Iterable[str]):
        if not _identifier(name) or not _identifier(root):
            raise ValueError("class name and root must be nonblank strings")
        if isinstance(history_ids, str) or not isinstance(history_ids, Iterable):
            raise ValueError("supply the history IDs as a collection")
        ids = tuple(history_ids)
        if not ids or not all(_identifier(key) for key in ids) or len(set(ids)) != len(ids):
            raise ValueError("a class needs distinct nonblank history IDs and at least one history")
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "root", root)
        object.__setattr__(self, "history_ids", tuple(sorted(ids)))


@dataclass(frozen=True)
class Channel:
    """A snapshot of readings on a declared class. None or an absent row is unknown.

    Known labels must have stable, reflexive Python equality and hashing.
    For example, tuples encode a word without losing order or multiplicity.
    """

    scope: HistoryClass
    values: Mapping[str, Hashable | None]

    def __post_init__(self):
        if not isinstance(self.scope, HistoryClass) or not isinstance(self.values, Mapping):
            raise ValueError("a channel needs a history class and a mapping")
        rows = dict(self.values)
        if rows.keys() - set(self.scope.history_ids):
            raise ValueError("channel contains a history outside its declared class")
        for value in rows.values():
            try:
                hash(value)
            except TypeError as exc:
                raise ValueError("channel labels must be hashable") from exc
            if value != value:
                raise ValueError("channel labels must have reflexive equality")
        object.__setattr__(self, "values", MappingProxyType(rows))


def _bit(value: object) -> bool | None:
    if value is None:
        return None
    if type(value) in (bool, int) and value in (0, 1):
        return bool(value)
    raise ValueError("membership must be True, False, 1, 0 or None")


def ordered_seam_witness(
    seam_ids: Sequence[str], observations: Mapping[str, bool | int | None]
) -> bool | None:
    """Has one history retained membership at every declared seam occurrence?

    Repeated geometric seams need separate occurrence IDs. Any measured loss
    refutes persistence, even after recovery. A positive requires at least
    one occurrence and evidence for all of them.
    """
    if isinstance(seam_ids, str) or not isinstance(seam_ids, Sequence):
        raise ValueError("supply seam occurrence IDs in order")
    seams = tuple(seam_ids)
    if not all(_identifier(key) for key in seams) or len(set(seams)) != len(seams):
        raise ValueError("each ordered seam occurrence needs a distinct nonblank ID")
    if not isinstance(observations, Mapping) or observations.keys() - set(seams):
        raise ValueError("seam observations must be keyed by declared occurrence IDs")
    word = tuple(_bit(observations.get(key)) for key in seams)
    if False in word:
        return False
    return True if word and None not in word else None


@dataclass(frozen=True)
class FibreResult:
    sufficient: bool | None
    mixed_pair: tuple[str, str] | None


def _require_scope(scope: HistoryClass, channel: Channel) -> None:
    if not isinstance(channel, Channel) or channel.scope != scope:
        raise ValueError("channels must agree on class name, root and history IDs")


def fibre_sufficiency(channel: Channel, verdicts: Channel) -> FibreResult:
    """Test whether the supplied reference verdict factors through this channel.

    A mixed pair gives two history IDs with equal known readings and
    different known target verdicts. In its absence, only complete tables
    can give a positive answer.
    """
    if not isinstance(channel, Channel):
        raise ValueError("supply a channel for the observation")
    _require_scope(channel.scope, verdicts)
    representatives = {}
    incomplete = False
    for key in channel.scope.history_ids:
        reading = channel.values.get(key)
        target = verdicts.values.get(key)
        if reading is None or target is None:
            incomplete = True
            continue
        if reading in representatives:
            first_key, first_target = representatives[reading]
            if first_target != target:
                return FibreResult(False, (first_key, key))
        else:
            representatives[reading] = (key, target)
    return FibreResult(None if incomplete else True, None)


def compare_channels(left: Channel, right: Channel) -> str:
    """Compare partitions of one named class, with direction relative to left."""
    left_determines_right = fibre_sufficiency(left, right).sufficient
    right_determines_left = fibre_sufficiency(right, left).sufficient
    if left_determines_right is None or right_determines_left is None:
        return "unknown"
    if left_determines_right:
        return "equivalent" if right_determines_left else "strict_refinement"
    return "coarser" if right_determines_left else "incomparable"


@dataclass(frozen=True)
class JoinResult:
    status: str
    history_ids: tuple[str, ...]


def common_history(scope: HistoryClass, witnesses: Iterable[Channel]) -> JoinResult:
    """Intersect finite witness sets. Return IDs proved to meet every obligation.

    An incomplete table can still prove existence with one definite witness,
    or prove emptiness when every history has a measured exclusion.
    """
    if not isinstance(scope, HistoryClass):
        raise ValueError("supply a named history class")
    obligations = tuple(witnesses)
    if not obligations:
        raise ValueError("at least one witness obligation is required")
    definite = set(scope.history_ids)
    possible = set(scope.history_ids)
    for obligation in obligations:
        _require_scope(scope, obligation)
        observed = {key: _bit(value) for key, value in obligation.values.items()}
        definite.intersection_update(key for key, fact in observed.items() if fact is True)
        possible.difference_update(key for key, fact in observed.items() if fact is False)
    if definite:
        return JoinResult("nonempty", tuple(sorted(definite)))
    return JoinResult("unknown" if possible else "empty", ())
