"""MySQL NotesStore. All data access goes through the stored procedures defined
in migrations/, each of which takes the owner id for any note operation."""
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

import pymysql
from pymysql.constants import CLIENT, ER
from pymysql.cursors import DictCursor

from backpack import search
from backpack.store import DuplicateEmail, IndexRow, Note, NotesStore, SearchHit, SharedTerm, StoreError, User

if TYPE_CHECKING:
    from backpack.config import MysqlSettings

# One result row from a stored procedure, keyed by column name.
type Row = dict[str, Any]

log = logging.getLogger(__name__)


class MysqlNotesStore(NotesStore):

    def __init__(self, settings: 'MysqlSettings') -> None:
        self._settings = settings

    @contextmanager
    def _cursor(self) -> Iterator[DictCursor]:
        try:
            connection = pymysql.connect(
                host=self._settings.host,
                port=self._settings.port,
                user=self._settings.user,
                password=self._settings.password,
                database=self._settings.database,
                charset='utf8mb4',
                cursorclass=DictCursor,
                # Report matched rather than changed rows, so saving an
                # unchanged note still counts as "found".
                client_flag=CLIENT.FOUND_ROWS,
                autocommit=False,
            )
        except pymysql.MySQLError as error:
            log.error('MySQL connection failed: %s', error)
            raise StoreError('database unavailable') from error
        try:
            with connection.cursor() as cursor:
                yield cursor
            connection.commit()
        except pymysql.MySQLError:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _call(self, procedure: str, args: tuple[object, ...]) -> list[Row]:
        """Calls a procedure and returns the rows of its first result set."""
        with self._cursor() as cursor:
            cursor.callproc(procedure, args)
            rows = cursor.fetchall()
            while cursor.nextset():
                pass
            return list(rows)

    def create_user(self, name: str, email: str, password_hash: str) -> User:
        try:
            rows = self._call('sp_createUser', (name, email, password_hash))
        except pymysql.IntegrityError as error:
            if error.args and error.args[0] == ER.DUP_ENTRY:
                raise DuplicateEmail(email) from error
            raise
        return User(rows[0]['user_id'], name, email, password_hash)

    def find_user_by_email(self, email: str) -> User | None:
        rows = self._call('sp_getUserByEmail', (email,))
        return _user(rows[0]) if rows else None

    def find_user(self, user_id: int) -> User | None:
        rows = self._call('sp_getUser', (user_id,))
        return _user(rows[0]) if rows else None

    def list_notes(self, owner_id: int) -> list[Note]:
        return [_note(row) for row in self._call('sp_getUserNotes', (owner_id,))]

    def get_note(self, owner_id: int, note_id: int) -> Note | None:
        rows = self._call('sp_getNote', (owner_id, note_id))
        return _note(rows[0]) if rows else None

    def add_note(self, owner_id: int, title: str, body: str) -> Note:
        rows = self._call('sp_addNote', (owner_id, title, body))
        note = self.get_note(owner_id, rows[0]['note_id'])
        if note is None:
            raise StoreError('a note vanished right after it was added')
        return note

    def update_note(self, owner_id: int, note_id: int, title: str, body: str) -> bool:
        rows = self._call('sp_updateNote', (owner_id, note_id, title, body))
        return int(rows[0]['affected']) > 0

    def delete_note(self, owner_id: int, note_id: int) -> bool:
        rows = self._call('sp_deleteNote', (owner_id, note_id))
        return int(rows[0]['affected']) > 0

    def search_notes(self, owner_id: int, terms: list[str], limit: int = 50) -> list[SearchHit]:
        if not terms:
            return []
        rows = self._call('sp_searchNotes', (owner_id, search.boolean_mode_query(terms), limit))
        return [SearchHit(_note(row), float(row['score'])) for row in rows]

    def replace_index(self, owner_id: int, rows: list[IndexRow]) -> None:
        with self._cursor() as cursor:  # one transaction: readers never see half an index
            cursor.callproc('sp_clearIndex', (owner_id,))
            for note_id, term, weight in rows:
                cursor.callproc('sp_addTerm', (owner_id, note_id, term, weight))

    def shared_terms(self, owner_id: int, note_id: int) -> list[SharedTerm]:
        rows = self._call('sp_sharedTerms', (owner_id, note_id))
        return [(row['note_id'], row['term'], float(row['product'])) for row in rows]

    def user_ids(self) -> list[int]:
        return [row['user_id'] for row in self._call('sp_getUserIds', ())]


def _user(row: Row) -> User:
    return User(row['user_id'], row['user_name'], row['user_email'], row['user_password'])


def _note(row: Row) -> Note:
    return Note(row['note_id'], row['note_user_id'], row['note_title'], row['note_post'],
                row['note_created'], row['note_updated'])
