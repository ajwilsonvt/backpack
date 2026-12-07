from conftest import add_note, sign_up, text

from backpack import search
from backpack.store import Note


def test_parse_query_drops_short_words_and_stopwords():
    parsed = search.parse_query('The SN2 mechanism of an alkyl halide, mechanism!')
    assert parsed.terms == ['sn2', 'mechanism', 'alkyl', 'halide']
    assert parsed.ignored == ['the', 'of', 'an']


def test_boolean_query_cannot_carry_operators():
    parsed = search.parse_query('+evil -"quoted" (group) @distance ~x* <script>')
    query = search.boolean_mode_query(parsed.terms)
    assert query == '+evil* +quoted* +group* +distance* +script*'


def test_snippet_escapes_and_highlights():
    body = 'x' * 200 + ' the <b>eigenvalue</b> of a matrix ' + 'y' * 200
    result = str(search.snippet(body, ['eigen']))
    assert result.startswith('…') and result.endswith('…')
    assert '&lt;b&gt;<mark>eigenvalue</mark>&lt;/b&gt;' in result
    assert '<b>' not in result


def test_matched_terms_reports_which_words_hit():
    note = Note(1, 1, 'Linear algebra', 'eigenvectors and determinants', None, None)
    assert search.matched_terms(note, ['eigen', 'algebra', 'calculus']) == ['eigen', 'algebra']


def test_search_ranks_title_matches_first_and_requires_every_term(client):
    sign_up(client)
    add_note(client, 'Groceries', 'remember the chemistry textbook and coffee')
    add_note(client, 'Chemistry lab', 'titration results for chemistry class')
    add_note(client, 'Physics', 'nothing relevant here')
    page = text(client.get('/notes?q=chemistry'))
    assert page.index('<mark>Chemistry</mark> lab') < page.index('Groceries')
    assert 'Physics' not in page
    assert 'Matched chemistry' in page
    assert 'No notes match' in text(client.get('/notes?q=chemistry physics'))


def test_search_explains_ignored_words(client):
    sign_up(client)
    page = text(client.get('/notes?q=of'))
    assert 'Ignored short or very common words: of' in page
    assert 'three or more letters' in page
