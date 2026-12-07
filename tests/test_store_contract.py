"""Behavior every NotesStore must share. The MySQL run needs a real, migrated
database and is skipped unless BACKPACK_TEST_MYSQL is set to 1 alongside the
usual BACKPACK_MYSQL_* variables."""
import os
import uuid

import pytest

from backpack.store import DuplicateEmail
from backpack.store.memory import MemoryNotesStore


def _stores():
    yield pytest.param(MemoryNotesStore, id='memory')
    yield pytest.param('mysql', id='mysql', marks=pytest.mark.skipif(
        os.environ.get('BACKPACK_TEST_MYSQL') != '1', reason='set BACKPACK_TEST_MYSQL=1 to run against MySQL'))


@pytest.fixture(params=list(_stores()))
def store(request):
    if request.param != 'mysql':
        return request.param()
    from backpack.config import load_config
    from backpack.store.mysql import MysqlNotesStore
    return MysqlNotesStore(load_config().mysql)


def _user(store, email):
    # A unique suffix lets the MySQL run repeat against the same database.
    local, domain = email.split('@')
    return store.create_user('Tester', f'{local}-{uuid.uuid4().hex[:8]}@{domain}', 'hash')


def test_users_are_unique_by_email(store):
    user = _user(store, 'contract-unique@example.com')
    with pytest.raises(DuplicateEmail):
        store.create_user('Again', user.email, 'hash')


def test_crud_is_owner_scoped(store):
    owner = _user(store, 'contract-owner@example.com')
    other = _user(store, 'contract-other@example.com')
    note = store.add_note(owner.id, 'Title', 'Body')

    assert store.get_note(owner.id, note.id).title == 'Title'
    assert store.get_note(other.id, note.id) is None
    assert not store.update_note(other.id, note.id, 'x', 'y')
    assert not store.delete_note(other.id, note.id)

    assert store.update_note(owner.id, note.id, 'Title', 'Body')
    assert store.update_note(owner.id, note.id, 'New', 'Text')
    assert store.get_note(owner.id, note.id).body == 'Text'
    assert store.delete_note(owner.id, note.id)
    assert store.get_note(owner.id, note.id) is None


def test_search_requires_all_terms_and_respects_owner(store):
    owner = _user(store, 'contract-search@example.com')
    other = _user(store, 'contract-search-other@example.com')
    both = store.add_note(owner.id, 'Thermodynamics', 'entropy and enthalpy notes')
    store.add_note(owner.id, 'Entropy only', 'disorder')
    store.add_note(other.id, 'Thermodynamics', 'entropy enthalpy')

    hits = store.search_notes(owner.id, ['entrop', 'enthalp'])
    assert [hit.note.id for hit in hits] == [both.id]
    assert store.search_notes(owner.id, []) == []


def test_index_is_owner_scoped(store):
    owner = _user(store, 'contract-index@example.com')
    other = _user(store, 'contract-index-other@example.com')
    first = store.add_note(owner.id, 'One', 'text')
    second = store.add_note(owner.id, 'Two', 'text')
    foreign = store.add_note(other.id, 'Three', 'text')

    store.replace_index(owner.id, [(first.id, 'text', 1.0), (second.id, 'text', 0.5), (foreign.id, 'text', 1.0)])

    assert store.shared_terms(owner.id, first.id) == [(second.id, 'text', 0.5)]
    assert store.shared_terms(other.id, first.id) == []
