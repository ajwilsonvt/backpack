"""Query parsing, term matching, and highlighted snippets shared by every store.

Both stores receive the same normalized terms, so a query behaves the same in
demo mode and against MySQL. The rules mirror MySQL InnoDB full-text search in
boolean mode: words shorter than the minimum token size and InnoDB's default
stopwords cannot be indexed, so they are dropped up front and reported to the
user instead of silently matching nothing.
"""
import re
from collections import namedtuple

from markupsafe import Markup, escape

MIN_TERM_LENGTH = 3     # InnoDB innodb_ft_min_token_size default
MAX_TERMS = 8
SNIPPET_RADIUS = 70

# InnoDB's default full-text stopword list (INFORMATION_SCHEMA.INNODB_FT_DEFAULT_STOPWORD).
STOPWORDS = frozenset("""
a about an are as at be by com de en for from how i in is it la of on or that
the this to was what when where who will with und www
""".split())

WORD = re.compile(r'\w+', re.UNICODE)

ParsedQuery = namedtuple('ParsedQuery', ['terms', 'ignored'])


def parse_query(raw):
    """Splits user input into searchable terms; returns terms and ignored words."""
    terms = []
    ignored = []
    for word in WORD.findall((raw or '').lower()):
        if len(word) < MIN_TERM_LENGTH or word in STOPWORDS:
            if word not in ignored:
                ignored.append(word)
        elif word not in terms:
            terms.append(word)
    return ParsedQuery(terms[:MAX_TERMS], ignored)


def boolean_mode_query(terms):
    """Builds a MySQL BOOLEAN MODE query requiring every term as a prefix: '+term*'.

    Terms come from parse_query, so they contain only word characters and can
    never inject full-text operators.
    """
    return ' '.join('+%s*' % term for term in terms)


def term_pattern(term):
    """Matches a word that starts with the term, case-insensitively."""
    return re.compile(r'\b' + re.escape(term) + r'\w*', re.IGNORECASE | re.UNICODE)


def count_matches(text, term):
    return len(term_pattern(term).findall(text or ''))


def matched_terms(note, terms):
    """The terms that appear in the note's title or body."""
    text = note.title + '\n' + note.body
    return [term for term in terms if term_pattern(term).search(text)]


def snippet(text, terms, radius=SNIPPET_RADIUS):
    """Returns escaped Markup around the first match, with matches wrapped in <mark>."""
    text = text or ''
    first = None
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


def highlight(text, terms):
    """Escapes text and wraps every term match in <mark>, never trusting the input."""
    if not terms:
        return escape(text)
    combined = re.compile(
        r'\b(?:' + '|'.join(re.escape(term) for term in terms) + r')\w*',
        re.IGNORECASE | re.UNICODE)
    parts = []
    position = 0
    for found in combined.finditer(text):
        parts.append(escape(text[position:found.start()]))
        parts.append(Markup('<mark>%s</mark>') % found.group(0))
        position = found.end()
    parts.append(escape(text[position:]))
    return Markup('').join(parts)
