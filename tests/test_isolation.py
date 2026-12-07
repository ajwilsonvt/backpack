"""One account must never see or change another account's notes, by any route."""
from conftest import add_note, sign_in, sign_up, text


def test_other_users_notes_are_invisible_and_immutable(app, store):
    alice = app.test_client()
    sign_up(alice, email='alice@example.com')
    secret_id = add_note(alice, 'Alice private plans', 'surprise party for Bob')

    bob = app.test_client()
    sign_up(bob, email='bob@example.com')

    assert 'Alice private plans' not in text(bob.get('/notes'))
    for path in ('/notes/%d', '/notes/%d/edit', '/notes/%d/delete'):
        assert bob.get(path % secret_id).status_code == 404
    assert bob.post('/notes/%d/edit' % secret_id, data={'title': 'hacked', 'body': ''}).status_code == 404
    assert bob.post('/notes/%d/delete' % secret_id).status_code == 404
    assert 'Alice private plans' not in text(bob.get('/notes?q=surprise party'))

    alice_user = store.find_user_by_email('alice@example.com')
    note = store.get_note(alice_user.id, secret_id)
    assert note.title == 'Alice private plans'
    assert sign_in(alice, email='alice@example.com').status_code == 302
