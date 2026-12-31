"""Name similarity for the suggestions of the pairing (Sales 03 §6.4; Sales 34 §6.1; decision 26; D1).

The pg_trgm formula in Python, so the sales module neither needs a database extension nor
touches the other modules' tables: alphanumeric words, each padded with two spaces before and one
after, the set of trigrams, shared ÷ (|A| + |B| − shared), over the inventory's normalized names.
The trigrams of a candidate are computed once per call, however many products are compared to it.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from src.modules.inventory.public import normalize_name
from src.modules.sales.constants import SUGGESTION_REVIEW

_WORD = re.compile(r"[^\W_]+")
_PLACES = Decimal("0.001")


def trigrams(text: str) -> frozenset[str]:
    found: set[str] = set()
    for word in _WORD.findall(normalize_name(text)):
        padded = f"  {word} "
        found.update(padded[index : index + 3] for index in range(len(padded) - 2))
    return frozenset(found)


def set_similarity(first: frozenset[str], second: frozenset[str]) -> Decimal:
    """3 places, half up; 0 when both are empty."""
    shared = len(first & second)
    union = len(first) + len(second) - shared
    if union == 0:
        return Decimal("0.000")
    return (Decimal(shared) / Decimal(union)).quantize(_PLACES, rounding=ROUND_HALF_UP)


def trigram_similarity(a: str, b: str) -> Decimal:
    return set_similarity(trigrams(a), trigrams(b))


@dataclass(frozen=True, slots=True)
class Candidate[T]:
    target: T
    name: str
    trigrams: frozenset[str]
    tie_key: tuple  # recipes before items; then the shorter code or name, then the id


def best_match[T](wanted: frozenset[str], candidates: Sequence[Candidate[T]]) -> tuple[Candidate[T], Decimal] | None:
    """The closest candidate; the lower tie_key wins a tie. None below SUGGESTION_REVIEW."""
    best: tuple[Candidate[T], Decimal] | None = None
    for candidate in candidates:
        score = set_similarity(wanted, candidate.trigrams)
        if best is None or score > best[1] or (score == best[1] and candidate.tie_key < best[0].tie_key):
            best = (candidate, score)
    if best is None or best[1] < SUGGESTION_REVIEW:
        return None
    return best
