"""In-process NotesStore for demo mode and tests. Data resets on restart."""
import itertools
import threading
from collections.abc import Callable, Iterable
from datetime import UTC, datetime

from backpack import search
from backpack.store import DuplicateEmail, IndexRow, Note, NotesStore, SearchHit, SharedTerm, User

TITLE_WEIGHT = 3


class MemoryNotesStore(NotesStore):

    def __init__(self, clock: Callable[[], datetime] = lambda: datetime.now(UTC).replace(tzinfo=None)) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._user_ids = itertools.count(1)
        self._note_ids = itertools.count(1)
        self._users: dict[int, User] = {}
        self._notes: dict[int, Note] = {}
        self._index: dict[int, dict[int, dict[str, float]]] = {}

    def create_user(self, name: str, email: str, password_hash: str) -> User:
        with self._lock:
            if any(user.email == email for user in self._users.values()):
                raise DuplicateEmail(email)
            user = User(next(self._user_ids), name, email, password_hash)
            self._users[user.id] = user
            return user

    def find_user_by_email(self, email: str) -> User | None:
        with self._lock:
            for user in self._users.values():
                if user.email == email:
                    return user
            return None

    def find_user(self, user_id: int) -> User | None:
        with self._lock:
            return self._users.get(user_id)

    def list_notes(self, owner_id: int) -> list[Note]:
        with self._lock:
            return self._newest_first(n for n in self._notes.values() if n.owner_id == owner_id)

    def get_note(self, owner_id: int, note_id: int) -> Note | None:
        with self._lock:
            note = self._notes.get(note_id)
            return note if note is not None and note.owner_id == owner_id else None

    def add_note(self, owner_id: int, title: str, body: str) -> Note:
        with self._lock:
            now = self._clock()
            note = Note(next(self._note_ids), owner_id, title, body, now, now)
            self._notes[note.id] = note
            return note

    def update_note(self, owner_id: int, note_id: int, title: str, body: str) -> bool:
        with self._lock:
            note = self._notes.get(note_id)
            if note is None or note.owner_id != owner_id:
                return False
            self._notes[note_id] = note._replace(title=title, body=body, updated_at=self._clock())
            return True

    def delete_note(self, owner_id: int, note_id: int) -> bool:
        with self._lock:
            note = self._notes.get(note_id)
            if note is None or note.owner_id != owner_id:
                return False
            del self._notes[note_id]
            return True

    def search_notes(self, owner_id: int, terms: list[str], limit: int = 50) -> list[SearchHit]:
        if not terms:
            return []
        hits: list[SearchHit] = []
        for note in self.list_notes(owner_id):
            counts = [(search.count_matches(note.title, t), search.count_matches(note.body, t)) for t in terms]
            if all(title + body > 0 for title, body in counts):
                score = sum(TITLE_WEIGHT * title + body for title, body in counts)
                hits.append(SearchHit(note, float(score)))
        hits.sort(key=lambda hit: (-hit.score, _recency_key(hit.note)))
        return hits[:limit]

    def replace_index(self, owner_id: int, rows: list[IndexRow]) -> None:
        with self._lock:
            weights: dict[int, dict[str, float]] = {}
            for note_id, term, weight in rows:
                note = self._notes.get(note_id)
                if note is not None and note.owner_id == owner_id:
                    weights.setdefault(note_id, {})[term] = weight
            self._index[owner_id] = weights

    def shared_terms(self, owner_id: int, note_id: int) -> list[SharedTerm]:
        with self._lock:
            weights = self._index.get(owner_id, {})
            mine = weights.get(note_id, {})
            return [(other_id, term, mine[term] * weight)
                    for other_id, terms in weights.items() if other_id != note_id
                    for term, weight in terms.items() if term in mine]

    def user_ids(self) -> list[int]:
        with self._lock:
            return sorted(self._users)

    @staticmethod
    def _newest_first(notes: Iterable[Note]) -> list[Note]:
        return sorted(notes, key=_recency_key)


def _recency_key(note: Note) -> tuple[float, int]:
    return (-_timestamp(note.updated_at), -note.id)


def _timestamp(moment: datetime) -> float:
    return (moment - datetime(1970, 1, 1)).total_seconds()
