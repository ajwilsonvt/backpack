"""Related notes from TF-IDF, computed locally. No note text leaves the process.

Each note becomes a unit-length vector of term weights. The cosine similarity of
two notes is then the sum, over the terms they share, of the product of their
weights, so each product is also the explanation of the score.
"""
import math
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable
from typing import NamedTuple

from backpack.store import IndexRow, Note, SharedTerm
from backpack.words import STOPWORDS

MIN_TERM_LENGTH = 3
MAX_TERM_LENGTH = 64
MAX_TERMS_PER_NOTE = 200
TITLE_WEIGHT = 3
MIN_SCORE = 0.05

WORD = re.compile(r'[^\W_]+')

# Search must mirror InnoDB's stopword list, but related notes are computed here,
# so common function words InnoDB keeps are dropped too: "and" is never a reason.
IGNORED = STOPWORDS | frozenset([
    'all', 'also', 'and', 'any', 'but', 'can', 'could', 'each', 'has', 'have', 'into', 'its', 'more',
    'most', 'not', 'often', 'our', 'over', 'than', 'their', 'them', 'then', 'there', 'they', 'very',
    'were', 'which', 'would', 'you', 'your',
])



class Related(NamedTuple):
    note_id: int
    score: float
    terms: list[str]


def tokens(text: str | None) -> list[str]:
    """Case-folded words with accents removed, minus stopwords and fragments."""
    decomposed = unicodedata.normalize('NFKD', (text or '').casefold())
    plain = ''.join(c for c in decomposed if not unicodedata.combining(c))
    return [word[:MAX_TERM_LENGTH] for word in WORD.findall(plain)
            if len(word) >= MIN_TERM_LENGTH and word not in IGNORED]


def build_index(notes: Iterable[Note]) -> list[IndexRow]:
    """Returns (note_id, term, weight) rows for one owner's notes, deterministically."""
    counts: dict[int, Counter[str]] = {}
    for note in notes:
        counter = Counter(tokens(note.body))
        for term in tokens(note.title):
            counter[term] += TITLE_WEIGHT
        counts[note.id] = counter
    document_frequency = Counter(term for counter in counts.values() for term in counter)
    rows: list[IndexRow] = []
    for note_id in sorted(counts):
        weights = {term: (1 + math.log(n)) * (math.log((1 + len(counts)) / (1 + document_frequency[term])) + 1)
                   for term, n in counts[note_id].items()}
        top = sorted(weights.items(), key=lambda item: (-item[1], item[0]))[:MAX_TERMS_PER_NOTE]
        length = math.sqrt(sum(weight * weight for _, weight in top))
        rows.extend((note_id, term, weight / length) for term, weight in top)
    return rows


def rank(shared_rows: Iterable[SharedTerm], limit: int = 5, shown_terms: int = 5) -> list[Related]:
    """Turns (other_note_id, term, weight_product) rows into explained suggestions."""
    by_note: dict[int, list[tuple[str, float]]] = {}
    for note_id, term, product in shared_rows:
        by_note.setdefault(note_id, []).append((term, product))
    related = []
    for note_id, parts in by_note.items():
        score = sum(product for _, product in parts)
        if score >= MIN_SCORE:
            parts.sort(key=lambda item: (-item[1], item[0]))
            related.append(Related(note_id, score, [term for term, _ in parts[:shown_terms]]))
    related.sort(key=lambda item: (-item.score, item.note_id))
    return related[:limit]
