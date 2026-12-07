"""MySQL NotesStore. All data access goes through the stored procedures defined
in migrations/, each of which takes the owner id for any note operation."""
import logging
from contextlib import contextmanager

import pymysql
from pymysql.constants import CLIENT, ER

from backpack import search
from backpack.store import DuplicateEmail, Note, NotesStore, SearchHit, StoreError, User

log = logging.getLogger(__name__)


class MysqlNotesStore(NotesStore):

    def __init__(self, settings):
        self._settings = settings

    @contextmanager
    def _cursor(self):
        try:
            connection = pymysql.connect(
                host=self._settings.host,
                port=self._settings.port,
                user=self._settings.user,
                password=self._settings.password,
                database=self._settings.database,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor,
                # Report matched rather than changed rows, so saving an
                # unchanged note still counts as "found".
                client_flag=CLIENT.FOUND_ROWS,
                autocommit=False,
            )
        except pymysql.MySQLError as error:
            log.error('MySQL connection failed: %s', error)
            raise StoreError('database unavailable')
        try:
            with connection.cursor() as cursor:
                yield cursor
            connection.commit()
        except pymysql.MySQLError:
            connection.rollback()
            raise
        finally:
            connection.close()

    def _call(self, procedure, args):
        """Calls a procedure and returns the rows of its first result set."""
        with self._cursor() as cursor:
            cursor.callproc(procedure, args)
            rows = cursor.fetchall()
            while cursor.nextset():
                pass
            return list(rows)

    def create_user(self, name, email, password_hash):
        try:
            rows = self._call('sp_createUser', (name, email, password_hash))
        except pymysql.IntegrityError as error:
            if error.args and error.args[0] == ER.DUP_ENTRY:
                raise DuplicateEmail(email)
            raise
        return User(rows[0]['user_id'], name, email, password_hash)

    def find_user_by_email(self, email):
        rows = self._call('sp_getUserByEmail', (email,))
        return _user(rows[0]) if rows else None

    def find_user(self, user_id):
        rows = self._call('sp_getUser', (user_id,))
        return _user(rows[0]) if rows else None

    def list_notes(self, owner_id):
        return [_note(row) for row in self._call('sp_getUserNotes', (owner_id,))]

    def get_note(self, owner_id, note_id):
        rows = self._call('sp_getNote', (owner_id, note_id))
        return _note(rows[0]) if rows else None

    def add_note(self, owner_id, title, body):
        rows = self._call('sp_addNote', (owner_id, title, body))
        return self.get_note(owner_id, rows[0]['note_id'])

    def update_note(self, owner_id, note_id, title, body):
        rows = self._call('sp_updateNote', (owner_id, note_id, title, body))
        return rows[0]['affected'] > 0

    def delete_note(self, owner_id, note_id):
        rows = self._call('sp_deleteNote', (owner_id, note_id))
        return rows[0]['affected'] > 0

    def search_notes(self, owner_id, terms, limit=50):
        if not terms:
            return []
        rows = self._call('sp_searchNotes', (owner_id, search.boolean_mode_query(terms), limit))
        return [SearchHit(_note(row), float(row['score'])) for row in rows]


def _user(row):
    return User(row['user_id'], row['user_name'], row['user_email'], row['user_password'])


def _note(row):
    return Note(row['note_id'], row['note_user_id'], row['note_title'], row['note_post'],
                row['note_created'], row['note_updated'])
