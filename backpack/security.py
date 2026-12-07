"""Password hashing, the signed-in user, and response hardening."""
from collections.abc import Callable
from functools import wraps

from flask import Response, g, redirect, request, session, url_for
from flask.typing import ResponseReturnValue
from werkzeug.security import check_password_hash, generate_password_hash

from backpack.store import User

# scrypt with a per-password random salt. The method and cost are stored inside
# each hash, so accounts created with an earlier method still sign in.
PASSWORD_METHOD = 'scrypt'
SALT_LENGTH = 16

CONTENT_SECURITY_POLICY = ("default-src 'self'; object-src 'none'; base-uri 'none'; "
                           "form-action 'self'; frame-ancestors 'none'")

# Compared against when an email is unknown, so a wrong email takes as long
# to reject as a wrong password and response timing cannot reveal accounts.
_DUMMY_HASH = generate_password_hash('timing-equalizer', method=PASSWORD_METHOD, salt_length=SALT_LENGTH)


def hash_password(password: str) -> str:
    return generate_password_hash(password, method=PASSWORD_METHOD, salt_length=SALT_LENGTH)


def verify_password(user: User | None, password: str) -> bool:
    """Checks a password, spending the same work whether or not the user exists."""
    if user is None:
        check_password_hash(_DUMMY_HASH, password)
        return False
    return check_password_hash(user.password_hash, password)


def sign_in(user_id: int) -> None:
    # Clearing first discards anything a visitor carried in before signing in.
    session.clear()
    session['user_id'] = user_id


def sign_out() -> None:
    session.clear()


def login_required[**P](view: Callable[P, ResponseReturnValue]) -> Callable[P, ResponseReturnValue]:
    """Redirects anonymous visitors to sign in; exposes the user as g.user."""
    @wraps(view)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> ResponseReturnValue:
        if g.user is None:
            return redirect(url_for('auth.signin', next=request.path))
        return view(*args, **kwargs)
    return wrapped


def safe_next_path(candidate: str | None) -> str | None:
    """Allows only same-site relative paths as post-login redirects."""
    if candidate and candidate.startswith('/') and not candidate.startswith('//') and '\\' not in candidate:
        return candidate
    return None


def harden_response(response: Response) -> Response:
    response.headers.setdefault('Content-Security-Policy', CONTENT_SECURITY_POLICY)
    response.headers.setdefault('X-Frame-Options', 'DENY')
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('Referrer-Policy', 'same-origin')
    response.headers.setdefault('Cache-Control', 'no-store')
    return response
