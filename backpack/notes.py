"""Note pages. Every store call passes g.user.id, so a note id alone never
grants access: another user's note is indistinguishable from a missing one."""
from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for

from backpack import search, validation
from backpack.security import login_required

bp = Blueprint('notes', __name__, url_prefix='/notes')


def _owned_note_or_404(note_id):
    note = current_app.store.get_note(g.user.id, note_id)
    if note is None:
        abort(404)
    return note


@bp.route('')
@login_required
def index():
    raw_query = (request.args.get('q') or '').strip()
    if not raw_query:
        return render_template('notes/list.html', notes=current_app.store.list_notes(g.user.id))
    query = search.parse_query(raw_query)
    hits = current_app.store.search_notes(g.user.id, query.terms)
    results = [{
        'note': hit.note,
        'score': hit.score,
        'matched': search.matched_terms(hit.note, query.terms),
        'title': search.highlight(hit.note.title, query.terms),
        'snippet': search.snippet(hit.note.body, query.terms),
    } for hit in hits]
    return render_template('notes/search.html', raw_query=raw_query, query=query, results=results)


@bp.route('/new', methods=['GET', 'POST'])
@login_required
def create():
    values, errors = {'title': '', 'body': ''}, {}
    if request.method == 'POST':
        values, errors = validation.note(request.form)
        if not errors:
            note = current_app.store.add_note(g.user.id, values['title'], values['body'])
            flash('Note saved.', 'success')
            return redirect(url_for('notes.view', note_id=note.id))
    return render_template('notes/form.html', values=values, errors=errors, note=None), (400 if errors else 200)


@bp.route('/<int:note_id>')
@login_required
def view(note_id):
    return render_template('notes/view.html', note=_owned_note_or_404(note_id))


@bp.route('/<int:note_id>/edit', methods=['GET', 'POST'])
@login_required
def edit(note_id):
    note = _owned_note_or_404(note_id)
    values, errors = {'title': note.title, 'body': note.body}, {}
    if request.method == 'POST':
        values, errors = validation.note(request.form)
        if not errors:
            if not current_app.store.update_note(g.user.id, note_id, values['title'], values['body']):
                abort(404)
            flash('Changes saved.', 'success')
            return redirect(url_for('notes.view', note_id=note_id))
    return render_template('notes/form.html', values=values, errors=errors, note=note), (400 if errors else 200)


@bp.route('/<int:note_id>/delete', methods=['GET', 'POST'])
@login_required
def delete(note_id):
    note = _owned_note_or_404(note_id)
    if request.method == 'POST':
        current_app.store.delete_note(g.user.id, note_id)
        flash('Deleted “%s”.' % note.title, 'info')
        return redirect(url_for('notes.index'))
    return render_template('notes/delete.html', note=note)
