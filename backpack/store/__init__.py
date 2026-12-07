"""The persistence port: the records the app works with and the NotesStore interface.

Every method that touches notes takes the owner's id. There is deliberately
no way to fetch, change, or search a note without naming its owner, so
ownership checks cannot be forgotten in a route.
"""
import abc
from datetime import datetime
from typing import TYPE_CHECKING, NamedTuple

if TYPE_CHECKING:
    from backpack.config import Config


class User(NamedTuple):
    id: int
    name: str
    email: str
    password_hash: str


class Note(NamedTuple):
    id: int
    owner_id: int
    title: str
    body: str
    created_at: datetime
    updated_at: datetime


class SearchHit(NamedTuple):
    note: Note
    score: float


# (note_id, term, weight) for one note's entry in the related-notes index.
type IndexRow = tuple[int, str, float]
# (other_note_id, term, weight_product) for a term two notes share.
type SharedTerm = tuple[int, str, float]


class DuplicateEmail(Exception):
    """An account with this email address already exists."""


class StoreError(Exception):
    """The backing store failed; details are logged, not shown to users."""


class NotesStore(abc.ABC):
    """Persistence for users and their private notes."""

    @abc.abstractmethod
    def create_user(self, name: str, email: str, password_hash: str) -> User:
        """Returns the new User; raises DuplicateEmail if the email is taken."""

    @abc.abstractmethod
    def find_user_by_email(self, email: str) -> User | None:
        """Returns the User or None. Emails are stored lowercased."""

    @abc.abstractmethod
    def find_user(self, user_id: int) -> User | None:
        """Returns the User or None."""

    @abc.abstractmethod
    def list_notes(self, owner_id: int) -> list[Note]:
        """Returns the owner's notes, most recently updated first."""

    @abc.abstractmethod
    def get_note(self, owner_id: int, note_id: int) -> Note | None:
        """Returns the Note only if it exists and belongs to owner_id."""

    @abc.abstractmethod
    def add_note(self, owner_id: int, title: str, body: str) -> Note:
        """Returns the created Note."""

    @abc.abstractmethod
    def update_note(self, owner_id: int, note_id: int, title: str, body: str) -> bool:
        """Returns True if the owner's note existed and was updated."""

    @abc.abstractmethod
    def delete_note(self, owner_id: int, note_id: int) -> bool:
        """Returns True if the owner's note existed and was deleted."""

    @abc.abstractmethod
    def search_notes(self, owner_id: int, terms: list[str], limit: int = 50) -> list[SearchHit]:
        """Returns SearchHits for the owner's notes containing every term as a word prefix.

        terms are already normalized by backpack.search.parse_query. Hits are
        ordered by score (higher first), then most recently updated.
        """

    @abc.abstractmethod
    def replace_index(self, owner_id: int, rows: list[IndexRow]) -> None:
        """Replaces the owner's (note_id, term, weight) rows. Rows for other owners' notes are ignored."""

    @abc.abstractmethod
    def shared_terms(self, owner_id: int, note_id: int) -> list[SharedTerm]:
        """Returns (other_note_id, term, weight_product) rows within the owner's notes."""

    @abc.abstractmethod
    def user_ids(self) -> list[int]:
        """Returns every account id, for index maintenance."""


def create_store(config: 'Config') -> NotesStore:
    """Registry: the only place that chooses a store implementation."""
    # load_config sets MySQL settings exactly when BACKPACK_STORE=mysql.
    if config.mysql is not None:
        from backpack.store.mysql import MysqlNotesStore
        return MysqlNotesStore(config.mysql)
    from backpack.store.memory import MemoryNotesStore
    return MemoryNotesStore()
