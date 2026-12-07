"""Sign up, sign in, and sign out."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from flask.typing import ResponseReturnValue

from backpack import security, validation
from backpack.services import services
from backpack.store import DuplicateEmail

bp = Blueprint('auth', __name__)


@bp.route('/signup', methods=['GET', 'POST'])
def signup() -> ResponseReturnValue:
    if g.user is not None:
        return redirect(url_for('notes.index'))
    values: dict[str, str] = {}
    errors: dict[str, str] = {}
    if request.method == 'POST':
        values, errors = validation.signup(request.form)
        if not errors:
            try:
                user = services().store.create_user(
                    values['name'], values['email'], security.hash_password(values['password']))
            except DuplicateEmail:
                errors['email'] = 'An account with this email already exists. Try signing in.'
            else:
                security.sign_in(user.id)
                flash(f'Welcome to Backpack, {user.name}.', 'success')
                return redirect(url_for('notes.index'))
    values.pop('password', None)
    status = 400 if errors else 200
    return render_template('signup.html', values=values, errors=errors), status


@bp.route('/signin', methods=['GET', 'POST'])
def signin() -> ResponseReturnValue:
    if g.user is not None:
        return redirect(url_for('notes.index'))
    email = ''
    error: str | None = None
    if request.method == 'POST':
        email = validation.normalize_email(request.form.get('email'))
        address = request.remote_addr or ''
        key = f'{address}|{email}'
        found = services()
        wait = found.address_limiter.attempt(address) or found.account_limiter.attempt(key)
        if wait:
            error = 'Too many attempts. Wait a few minutes and try again.'
            return render_template('signin.html', email=email, error=error), 429, {'Retry-After': str(wait)}
        user = found.store.find_user_by_email(email)
        # Verify first: it spends equal work for unknown emails, so timing never reveals accounts.
        if security.verify_password(user, request.form.get('password') or '') and user is not None:
            found.account_limiter.reset(key)
            security.sign_in(user.id)
            target = security.safe_next_path(request.args.get('next'))
            return redirect(target or url_for('notes.index'))
        error = 'That email and password do not match an account.'
    return render_template('signin.html', email=email, error=error), (401 if error else 200)


@bp.route('/signout', methods=['POST'])
def signout() -> ResponseReturnValue:
    security.sign_out()
    flash('You have signed out.', 'info')
    return redirect(url_for('home'))
