from conftest import add_note, sign_up, text


def test_anonymous_visitors_are_sent_to_sign_in(client):
    for path in ('/notes', '/notes/new', '/notes/1', '/notes/1/edit', '/notes/1/delete'):
        response = client.get(path)
        assert response.status_code == 302
        assert '/signin' in response.headers['Location']


def test_empty_state(client):
    sign_up(client)
    assert 'Your backpack is empty' in text(client.get('/notes'))


def test_create_view_edit_delete(client):
    sign_up(client)
    note_id = add_note(client, 'Lecture 1', 'Intro to graphs')
    assert 'Intro to graphs' in text(client.get('/notes/%d' % note_id))

    response = client.post('/notes/%d/edit' % note_id, data={'title': 'Lecture 1 (revised)', 'body': 'Trees too'})
    assert response.status_code == 302
    page = text(client.get('/notes'))
    assert 'Lecture 1 (revised)' in page

    assert 'cannot be undone' in text(client.get('/notes/%d/delete' % note_id))
    assert client.post('/notes/%d/delete' % note_id).status_code == 302
    assert client.get('/notes/%d' % note_id).status_code == 404


def test_validation_keeps_the_draft(client):
    sign_up(client)
    response = client.post('/notes/new', data={'title': '', 'body': 'unsaved thought'})
    assert response.status_code == 400
    assert 'Give the note a title' in text(response)
    assert 'unsaved thought' in text(response)
    too_long = client.post('/notes/new', data={'title': 't', 'body': 'x' * 10001})
    assert too_long.status_code == 400


def test_note_text_is_escaped(client):
    sign_up(client)
    note_id = add_note(client, '<b>bold</b>', '<script>alert(1)</script>')
    page = text(client.get('/notes/%d' % note_id))
    assert '<script>alert(1)</script>' not in page
    assert '&lt;script&gt;' in page


def test_list_is_newest_first(client):
    sign_up(client)
    first = add_note(client, 'First')
    add_note(client, 'Second')
    client.post('/notes/%d/edit' % first, data={'title': 'First, edited', 'body': ''})
    page = text(client.get('/notes'))
    assert page.index('First, edited') < page.index('Second')
