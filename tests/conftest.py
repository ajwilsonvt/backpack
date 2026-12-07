import re

import pytest

from backpack import create_app, security
from backpack.config import load_config
from backpack.store.memory import MemoryNotesStore

PASSWORD = 'correct horse battery'


@pytest.fixture(autouse=True)
def fast_hashing(monkeypatch):
    # Production uses 600k PBKDF2 iterations; tests only need a valid hash.
    monkeypatch.setattr(security, 'PASSWORD_METHOD', 'pbkdf2:sha256:1000')


@pytest.fixture
def store():
    return MemoryNotesStore()


@pytest.fixture
def app(store):
    config = load_config({'BACKPACK_SECRET_KEY': 'x' * 40})
    app = create_app(config, store=store, testing=True)
    app.config['WTF_CSRF_ENABLED'] = False
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def sign_up(client, email='ada@example.com', name='Ada', password=PASSWORD):
    return client.post('/signup', data={'name': name, 'email': email, 'password': password})


def sign_in(client, email='ada@example.com', password=PASSWORD):
    return client.post('/signin', data={'email': email, 'password': password})


def add_note(client, title, body=''):
    response = client.post('/notes/new', data={'title': title, 'body': body})
    assert response.status_code == 302
    return int(re.search(r'/notes/(\d+)$', response.headers['Location']).group(1))


def text(response):
    return response.get_data(as_text=True)
