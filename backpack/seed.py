"""Deterministic demo account and notes.

The memory store is seeded automatically at startup. For MySQL run
`python -m backpack.seed`; it does nothing if the demo account already exists.
"""
import sys

from backpack.security import hash_password

DEMO_EMAIL = 'demo@example.com'
DEMO_PASSWORD = 'backpack-demo'
DEMO_NAME = 'Demo Student'

DEMO_NOTES = [
    ('Organic chemistry: reaction types',
     'Substitution, elimination, addition and rearrangement. SN1 proceeds through a carbocation '
     'intermediate; SN2 is a single concerted step with inversion of configuration.'),
    ('Reading list for the semester',
     'Finish the history survey chapters before midterms. Library hold on the economics '
     'textbook expires Friday.'),
    ('Linear algebra study notes',
     'Eigenvectors keep their direction under a linear transformation. The determinant is the '
     'product of the eigenvalues; a zero determinant means the matrix is not invertible.'),
    ('Project ideas',
     'A flashcard app with spaced repetition. A budget tracker that reads bank exports. '
     'A study timer that logs which subjects get the most focus.'),
    ('Groceries', 'Coffee, oats, bananas, spinach, rice, lentils.'),
]


def seed(store):
    """Creates the demo account and notes unless the account already exists."""
    if store.find_user_by_email(DEMO_EMAIL) is not None:
        return False
    user = store.create_user(DEMO_NAME, DEMO_EMAIL, hash_password(DEMO_PASSWORD))
    for title, body in DEMO_NOTES:
        store.add_note(user.id, title, body)
    return True


def main():
    from backpack.config import ConfigError, load_config
    from backpack.store import create_store
    try:
        config = load_config()
    except ConfigError as error:
        sys.exit('Configuration error: %s' % error)
    created = seed(create_store(config))
    print('Demo data created.' if created else 'Demo account already exists; nothing to do.')


if __name__ == '__main__':
    main()
