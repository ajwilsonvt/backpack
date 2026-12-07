"""The persistence port: the records the app works with and the NotesStore interface.

Every method that touches notes takes the owner's id. There is deliberately
no way to fetch, change, or search a note without naming its owner, so
ownership checks cannot be forgotten in a route.
"""
import abc
from collections import namedtuple

User = namedtuple('User', ['id', 'name', 'email', 'password_hash'])
Note = namedtuple('Note', ['id', 'owner_id', 'title', 'body', 'created_at', 'updated_at'])
SearchHit = namedtuple('SearchHit', ['note', 'score'])


class DuplicateEmail(Exception):
    """An account with this email address already exists."""


class StoreError(Exception):
    """The backing store failed; details are logged, not shown to users."""


class NotesStore(abc.ABC):
    """Persistence for users and their private notes."""

    @abc.abstractmethod
    def create_user(self, name, email, password_hash):
        """Returns the new User; raises DuplicateEmail if the email is taken."""

    @abc.abstractmethod
    def find_user_by_email(self, email):
        """Returns the User or None. Emails are stored lowercased."""

    @abc.abstractmethod
    def find_user(self, user_id):
        """Returns the User or None."""

    @abc.abstractmethod
    def list_notes(self, owner_id):
        """Returns the owner's notes, most recently updated first."""

    @abc.abstractmethod
    def get_note(self, owner_id, note_id):
        """Returns the Note only if it exists and belongs to owner_id."""

    @abc.abstractmethod
    def add_note(self, owner_id, title, body):
        """Returns the created Note."""

    @abc.abstractmethod
    def update_note(self, owner_id, note_id, title, body):
        """Returns True if the owner's note existed and was updated."""

    @abc.abstractmethod
    def delete_note(self, owner_id, note_id):
        """Returns True if the owner's note existed and was deleted."""

    @abc.abstractmethod
    def search_notes(self, owner_id, terms, limit=50):
        """Returns SearchHits for the owner's notes containing every term as a word prefix.

        terms are already normalized by backpack.search.parse_query. Hits are
        ordered by score (higher first), then most recently updated.
        """


def create_store(config):
    """Registry: the only place that chooses a store implementation."""
    if config.store == 'mysql':
        from backpack.store.mysql import MysqlNotesStore
        return MysqlNotesStore(config.mysql)
    from backpack.store.memory import MemoryNotesStore
    return MemoryNotesStore()
