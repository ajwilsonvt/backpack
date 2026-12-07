from collections import namedtuple

from conftest import add_note, sign_up, text

from backpack import library, relations
from backpack.store.memory import MemoryNotesStore

Doc = namedtuple('Doc', ['id', 'title', 'body'])


def test_tokens_fold_case_and_accents_and_drop_noise():
    assert relations.tokens('The Café, an ÉCOLE of x_y') == ['cafe', 'ecole']


def test_index_vectors_have_unit_length_and_are_deterministic():
    docs = [Doc(1, 'Matrix', 'eigenvalues of a matrix'), Doc(2, 'Food', 'rice and lentils')]
    rows = relations.build_index(docs)
    assert rows == relations.build_index(list(reversed(docs)))
    for note_id in (1, 2):
        assert abs(sum(w * w for n, _, w in rows if n == note_id) - 1) < 1e-9


def test_related_notes_are_ranked_explained_and_owner_scoped():
    store = MemoryNotesStore()
    mine = store.create_user('A', 'a@example.com', 'h').id
    theirs = store.create_user('B', 'b@example.com', 'h').id
    source = library.add_note(store, mine, 'Eigenvalues', 'matrix determinant')
    close = library.add_note(store, mine, 'Matrix work', 'determinant and eigenvalues')
    library.add_note(store, mine, 'Groceries', 'coffee and rice')
    library.add_note(store, theirs, 'Eigenvalues', 'matrix determinant')

    related = library.related_notes(store, mine, source.id)
    assert [note.id for note, _ in related] == [close.id]
    assert 0 < related[0][1].score <= 1
    assert 'determinant' in related[0][1].terms
    assert library.related_notes(store, theirs, source.id) == []


def test_note_page_links_related_notes_and_drops_deleted_ones(client):
    sign_up(client)
    first = add_note(client, 'Photosynthesis', 'chlorophyll absorbs light')
    second = add_note(client, 'Plant cells', 'chlorophyll and light reactions')
    page = text(client.get(f'/notes/{first}'))
    assert 'Plant cells' in page and 'Shared words' in page
    # Follow the redirect, as a browser would, so the "Deleted" flash is shown and consumed there.
    client.post(f'/notes/{second}/delete', follow_redirects=True)
    assert 'Plant cells' not in text(client.get(f'/notes/{first}'))


def test_function_words_are_never_a_reason():
    assert relations.tokens('Proteins and enzymes, but not the lipids') == ['proteins', 'enzymes', 'lipids']
