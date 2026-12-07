"""Form validation. Each function returns (clean_values, errors) where errors
maps a field name to a message; an empty dict means the input is valid."""
import re

EMAIL = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
NAME_MAX = 80
EMAIL_MAX = 254
PASSWORD_MIN = 10
PASSWORD_MAX = 128
TITLE_MAX = 120
BODY_MAX = 10000


def normalize_email(raw):
    return (raw or '').strip().lower()


def signup(form):
    name = (form.get('name') or '').strip()
    email = normalize_email(form.get('email'))
    password = form.get('password') or ''
    errors = {}
    if not name:
        errors['name'] = 'Enter your name.'
    elif len(name) > NAME_MAX:
        errors['name'] = 'Names are limited to %d characters.' % NAME_MAX
    if not EMAIL.match(email) or len(email) > EMAIL_MAX:
        errors['email'] = 'Enter a valid email address.'
    if len(password) < PASSWORD_MIN:
        errors['password'] = 'Use at least %d characters.' % PASSWORD_MIN
    elif len(password) > PASSWORD_MAX:
        errors['password'] = 'Passwords are limited to %d characters.' % PASSWORD_MAX
    return {'name': name, 'email': email, 'password': password}, errors


def note(form):
    title = (form.get('title') or '').strip()
    body = (form.get('body') or '').replace('\r\n', '\n').strip()
    errors = {}
    if not title:
        errors['title'] = 'Give the note a title.'
    elif len(title) > TITLE_MAX:
        errors['title'] = 'Titles are limited to %d characters.' % TITLE_MAX
    if len(body) > BODY_MAX:
        errors['body'] = 'Notes are limited to %s characters.' % format(BODY_MAX, ',')
    return {'title': title, 'body': body}, errors
