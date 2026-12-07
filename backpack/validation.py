"""Form validation. Each function returns (clean_values, errors) where errors
maps a field name to a message; an empty dict means the input is valid."""
import re
from collections.abc import Mapping

# Cleaned form values and per-field error messages.
type Checked = tuple[dict[str, str], dict[str, str]]

EMAIL = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
NAME_MAX = 80
EMAIL_MAX = 254
PASSWORD_MIN = 10
PASSWORD_MAX = 128
TITLE_MAX = 120
BODY_MAX = 10000


def normalize_email(raw: str | None) -> str:
    return (raw or '').strip().lower()


def signup(form: Mapping[str, str]) -> Checked:
    name = (form.get('name') or '').strip()
    email = normalize_email(form.get('email'))
    password = form.get('password') or ''
    errors: dict[str, str] = {}
    if not name:
        errors['name'] = 'Enter your name.'
    elif len(name) > NAME_MAX:
        errors['name'] = f'Names are limited to {NAME_MAX} characters.'
    if not EMAIL.match(email) or len(email) > EMAIL_MAX:
        errors['email'] = 'Enter a valid email address.'
    if len(password) < PASSWORD_MIN:
        errors['password'] = f'Use at least {PASSWORD_MIN} characters.'
    elif len(password) > PASSWORD_MAX:
        errors['password'] = f'Passwords are limited to {PASSWORD_MAX} characters.'
    return {'name': name, 'email': email, 'password': password}, errors


def note(form: Mapping[str, str]) -> Checked:
    title = (form.get('title') or '').strip()
    body = (form.get('body') or '').replace('\r\n', '\n').strip()
    errors: dict[str, str] = {}
    if not title:
        errors['title'] = 'Give the note a title.'
    elif len(title) > TITLE_MAX:
        errors['title'] = f'Titles are limited to {TITLE_MAX} characters.'
    if len(body) > BODY_MAX:
        errors['body'] = f'Notes are limited to {BODY_MAX:,} characters.'
    return {'title': title, 'body': body}, errors
