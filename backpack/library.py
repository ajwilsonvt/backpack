"""Note use cases. Every write rebuilds the owner's related-notes index."""
from backpack import relations
from backpack.relations import Related
from backpack.store import Note, NotesStore


def reindex(store: NotesStore, owner_id: int) -> None:
    store.replace_index(owner_id, relations.build_index(store.list_notes(owner_id)))


def add_note(store: NotesStore, owner_id: int, title: str, body: str) -> Note:
    note = store.add_note(owner_id, title, body)
    reindex(store, owner_id)
    return note


def update_note(store: NotesStore, owner_id: int, note_id: int, title: str, body: str) -> bool:
    if not store.update_note(owner_id, note_id, title, body):
        return False
    reindex(store, owner_id)
    return True


def delete_note(store: NotesStore, owner_id: int, note_id: int) -> bool:
    if not store.delete_note(owner_id, note_id):
        return False
    reindex(store, owner_id)
    return True


def related_notes(store: NotesStore, owner_id: int, note_id: int) -> list[tuple[Note, Related]]:
    """Pairs of (note, Related) for the owner's notes most similar to this one."""
    suggestions: list[tuple[Note, Related]] = []
    for item in relations.rank(store.shared_terms(owner_id, note_id)):
        note = store.get_note(owner_id, item.note_id)
        if note is not None:
            suggestions.append((note, item))
    return suggestions
