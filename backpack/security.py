"""Password hashing, the signed-in user, and response hardening."""
from functools import wraps

from flask import g, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

# PBKDF2-HMAC-SHA256 with a per-password random salt. The iteration count
# follows current OWASP guidance and is stored inside each hash, so it can be
# raised later without breaking existing accounts.
PASSWORD_METHOD = 'pbkdf2:sha256:600000'
SALT_LENGTH = 16

# Compared against when an email is unknown, so a wrong email takes as long
# to reject as a wrong password and response timing cannot reveal accounts.
_DUMMY_HASH = generate_password_hash('timing-equalizer', method=PASSWORD_METHOD, salt_length=SALT_LENGTH)


def hash_password(password):
    return generate_password_hash(password, method=PASSWORD_METHOD, salt_length=SALT_LENGTH)


def verify_password(user, password):
    """Checks a password, spending the same work whether or not the user exists."""
    if user is None:
        check_password_hash(_DUMMY_HASH, password)
        return False
    return check_password_hash(user.password_hash, password)


def sign_in(user_id):
    # Clearing first discards anything a visitor carried in before signing in.
    session.clear()
    session['user_id'] = user_id


def sign_out():
    session.clear()


def login_required(view):
    """Redirects anonymous visitors to sign in; exposes the user as g.user."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for('auth.signin', next=request.path))
        return view(*args, **kwargs)
    return wrapped


def safe_next_path(candidate):
    """Allows only same-site relative paths as post-login redirects."""
    if candidate and candidate.startswith('/') and not candidate.startswith('//') and '\\' not in candidate:
        return candidate
    return None


def harden_response(response):
    response.headers.setdefault('X-Frame-Options', 'DENY')
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('Referrer-Policy', 'same-origin')
    response.headers.setdefault('Cache-Control', 'no-store')
    _add_same_site(response)
    return response


def _add_same_site(response):
    """Adds SameSite=Lax to cookies; this Flask release has no setting for it."""
    cookies = response.headers.getlist('Set-Cookie')
    if not cookies:
        return
    response.headers.pop('Set-Cookie')
    for cookie in cookies:
        if 'samesite=' not in cookie.lower():
            cookie += '; SameSite=Lax'
        response.headers.add('Set-Cookie', cookie)
