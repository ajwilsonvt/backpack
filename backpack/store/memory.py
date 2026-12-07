"""In-process NotesStore for demo mode and tests. Data resets on restart."""
import itertools
import threading
from datetime import datetime

from backpack import search
from backpack.store import DuplicateEmail, Note, NotesStore, SearchHit, User

TITLE_WEIGHT = 3


class MemoryNotesStore(NotesStore):

    def __init__(self, clock=datetime.utcnow):
        self._clock = clock
        self._lock = threading.Lock()
        self._user_ids = itertools.count(1)
        self._note_ids = itertools.count(1)
        self._users = {}
        self._notes = {}

    def create_user(self, name, email, password_hash):
        with self._lock:
            if any(user.email == email for user in self._users.values()):
                raise DuplicateEmail(email)
            user = User(next(self._user_ids), name, email, password_hash)
            self._users[user.id] = user
            return user

    def find_user_by_email(self, email):
        with self._lock:
            for user in self._users.values():
                if user.email == email:
                    return user
            return None

    def find_user(self, user_id):
        with self._lock:
            return self._users.get(user_id)

    def list_notes(self, owner_id):
        with self._lock:
            return self._newest_first(n for n in self._notes.values() if n.owner_id == owner_id)

    def get_note(self, owner_id, note_id):
        with self._lock:
            note = self._notes.get(note_id)
            return note if note is not None and note.owner_id == owner_id else None

    def add_note(self, owner_id, title, body):
        with self._lock:
            now = self._clock()
            note = Note(next(self._note_ids), owner_id, title, body, now, now)
            self._notes[note.id] = note
            return note

    def update_note(self, owner_id, note_id, title, body):
        with self._lock:
            note = self._notes.get(note_id)
            if note is None or note.owner_id != owner_id:
                return False
            self._notes[note_id] = note._replace(title=title, body=body, updated_at=self._clock())
            return True

    def delete_note(self, owner_id, note_id):
        with self._lock:
            note = self._notes.get(note_id)
            if note is None or note.owner_id != owner_id:
                return False
            del self._notes[note_id]
            return True

    def search_notes(self, owner_id, terms, limit=50):
        if not terms:
            return []
        hits = []
        for note in self.list_notes(owner_id):
            counts = [(search.count_matches(note.title, t), search.count_matches(note.body, t)) for t in terms]
            if all(title + body > 0 for title, body in counts):
                score = sum(TITLE_WEIGHT * title + body for title, body in counts)
                hits.append(SearchHit(note, float(score)))
        hits.sort(key=lambda hit: (-hit.score, _recency_key(hit.note)))
        return hits[:limit]

    @staticmethod
    def _newest_first(notes):
        return sorted(notes, key=_recency_key)


def _recency_key(note):
    return (-_timestamp(note.updated_at), -note.id)


def _timestamp(moment):
    return (moment - datetime(1970, 1, 1)).total_seconds()
