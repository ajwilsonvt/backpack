"""Query parsing, term matching, and highlighted snippets shared by every store.

Both stores receive the same normalized terms, so a query behaves the same in
demo mode and against MySQL. The rules mirror MySQL InnoDB full-text search in
boolean mode: words shorter than the minimum token size and InnoDB's default
stopwords cannot be indexed, so they are dropped up front and reported to the
user instead of silently matching nothing.
"""
import re
from typing import NamedTuple

from markupsafe import Markup, escape

from backpack.store import Note
from backpack.words import STOPWORDS

MIN_TERM_LENGTH = 3     # InnoDB innodb_ft_min_token_size default
MAX_TERMS = 8
SNIPPET_RADIUS = 70

WORD = re.compile(r'\w+', re.UNICODE)



class ParsedQuery(NamedTuple):
    terms: list[str]
    ignored: list[str]


def parse_query(raw: str | None) -> ParsedQuery:
    """Splits user input into searchable terms; returns terms and ignored words."""
    terms: list[str] = []
    ignored: list[str] = []
    for word in WORD.findall((raw or '').lower()):
        if len(word) < MIN_TERM_LENGTH or word in STOPWORDS:
            if word not in ignored:
                ignored.append(word)
        elif word not in terms:
            terms.append(word)
    return ParsedQuery(terms[:MAX_TERMS], ignored)


def boolean_mode_query(terms: list[str]) -> str:
    """Builds a MySQL BOOLEAN MODE query requiring every term as a prefix: '+term*'.

    Terms come from parse_query, so they contain only word characters and can
    never inject full-text operators.
    """
    return ' '.join(f'+{term}*' for term in terms)


def term_pattern(term: str) -> re.Pattern[str]:
    """Matches a word that starts with the term, case-insensitively."""
    return re.compile(r'\b' + re.escape(term) + r'\w*', re.IGNORECASE | re.UNICODE)


def count_matches(text: str | None, term: str) -> int:
    return len(term_pattern(term).findall(text or ''))


def matched_terms(note: Note, terms: list[str]) -> list[str]:
    """The terms that appear in the note's title or body."""
    text = note.title + '\n' + note.body
    return [term for term in terms if term_pattern(term).search(text)]


def match_reasons(note: Note, terms: list[str]) -> list[str]:
    """Says where each matched term was found."""
    reasons: list[str] = []
    for term in terms:
        places = [name for name, text in (('title', note.title), ('text', note.body)) if count_matches(text, term)]
        if places:
            reasons.append(f'"{term}" in the {" and ".join(places)}')
    return reasons


def snippet(text: str | None, terms: list[str], radius: int = SNIPPET_RADIUS) -> Markup:
    """Returns escaped Markup around the first match, with matches wrapped in <mark>."""
    text = text or ''
    first: int | None = None
    for term in terms:
        found = term_pattern(term).search(text)
        if found and (first is None or found.start() < first):
            first = found.start()
    if first is None:
        first = 0
    start = max(0, first - radius)
    end = min(len(text), first + radius)
    window = text[start:end]
    prefix = '…' if start > 0 else ''
    suffix = '…' if end < len(text) else ''
    return Markup(prefix) + highlight(window, terms) + Markup(suffix)


def highlight(text: str, terms: list[str]) -> Markup:
    """Escapes text and wraps every term match in <mark>, never trusting the input."""
    if not terms:
        return escape(text)
    combined = re.compile(
        r'\b(?:' + '|'.join(re.escape(term) for term in terms) + r')\w*',
        re.IGNORECASE | re.UNICODE)
    parts: list[Markup] = []
    position = 0
    for found in combined.finditer(text):
        parts.append(escape(text[position:found.start()]))
        parts.append(Markup('<mark>%s</mark>') % found.group(0))
        position = found.end()
    parts.append(escape(text[position:]))
    return Markup('').join(parts)
