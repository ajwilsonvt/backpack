from conftest import PASSWORD, sign_in, sign_up, text


def test_sign_up_signs_in_and_hashes_the_password(client, store):
    response = sign_up(client, email='  Ada@Example.COM ')
    assert response.status_code == 302
    user = store.find_user_by_email('ada@example.com')
    assert user is not None
    assert PASSWORD not in user.password_hash
    assert user.password_hash.startswith('pbkdf2:sha256:')  # the test method
    assert client.get('/notes').status_code == 200


def test_duplicate_email_is_rejected(client):
    sign_up(client)
    client.post('/signout')
    response = sign_up(client, email='ADA@example.com')
    assert response.status_code == 400
    assert 'already exists' in text(response)


def test_signup_validation_messages(client):
    response = client.post('/signup', data={'name': '', 'email': 'nope', 'password': 'short'})
    body = text(response)
    assert response.status_code == 400
    assert 'Enter your name' in body
    assert 'valid email' in body
    assert 'at least 10' in body


def test_sign_in_and_out(client):
    sign_up(client)
    client.post('/signout')
    assert client.get('/notes').status_code == 302
    assert sign_in(client).status_code == 302
    assert client.get('/notes').status_code == 200


def test_wrong_password_and_unknown_email_look_identical(client):
    sign_up(client)
    client.post('/signout')
    wrong_password = sign_in(client, password='not the password')
    unknown_email = sign_in(client, email='nobody@example.com')
    assert wrong_password.status_code == unknown_email.status_code == 401
    assert 'do not match' in text(wrong_password)
    assert 'do not match' in text(unknown_email)


def test_next_redirect_is_limited_to_this_site(client):
    sign_up(client)
    client.post('/signout')
    local = client.post('/signin?next=/notes/new', data={'email': 'ada@example.com', 'password': PASSWORD})
    assert local.headers['Location'].endswith('/notes/new')
    client.post('/signout')
    external = client.post('/signin?next=//evil.example/', data={'email': 'ada@example.com', 'password': PASSWORD})
    assert external.headers['Location'].endswith('/notes')


def test_signout_requires_post(client):
    assert client.get('/signout').status_code == 405


def test_session_cookie_is_hardened(client):
    response = sign_up(client)
    cookie = response.headers['Set-Cookie']
    assert 'HttpOnly' in cookie
    assert 'SameSite=Lax' in cookie
    assert response.headers['X-Frame-Options'] == 'DENY'


def test_repeated_failures_are_rate_limited(client):
    sign_up(client)
    client.post('/signout')
    for _ in range(5):
        assert sign_in(client, password='wrong password!').status_code == 401
    blocked = sign_in(client)
    assert blocked.status_code == 429
    assert int(blocked.headers['Retry-After']) > 0


def test_pages_forbid_inline_script(client):
    policy = client.get('/signin').headers['Content-Security-Policy']
    assert "default-src 'self'" in policy and 'unsafe-inline' not in policy
