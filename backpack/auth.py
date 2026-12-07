"""Sign up, sign in, and sign out."""
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for

from backpack import security, validation
from backpack.store import DuplicateEmail

bp = Blueprint('auth', __name__)


@bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if g.user is not None:
        return redirect(url_for('notes.index'))
    values, errors = {}, {}
    if request.method == 'POST':
        values, errors = validation.signup(request.form)
        if not errors:
            try:
                user = current_app.store.create_user(
                    values['name'], values['email'], security.hash_password(values['password']))
            except DuplicateEmail:
                errors['email'] = 'An account with this email already exists. Try signing in.'
            else:
                security.sign_in(user.id)
                flash('Welcome to Backpack, %s.' % user.name, 'success')
                return redirect(url_for('notes.index'))
    values.pop('password', None)
    status = 400 if errors else 200
    return render_template('signup.html', values=values, errors=errors), status


@bp.route('/signin', methods=['GET', 'POST'])
def signin():
    if g.user is not None:
        return redirect(url_for('notes.index'))
    email = ''
    error = None
    if request.method == 'POST':
        email = validation.normalize_email(request.form.get('email'))
        user = current_app.store.find_user_by_email(email)
        if security.verify_password(user, request.form.get('password') or ''):
            security.sign_in(user.id)
            target = security.safe_next_path(request.args.get('next'))
            return redirect(target or url_for('notes.index'))
        error = 'That email and password do not match an account.'
    return render_template('signin.html', email=email, error=error), (401 if error else 200)


@bp.route('/signout', methods=['POST'])
def signout():
    security.sign_out()
    flash('You have signed out.', 'info')
    return redirect(url_for('home'))
