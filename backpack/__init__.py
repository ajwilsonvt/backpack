"""Backpack: a private notes journal. create_app is the composition root."""
import logging

from flask import Flask, g, redirect, render_template, session, url_for
from flask.typing import ResponseReturnValue
from flask_wtf.csrf import CSRFProtect

from backpack import auth, notes, security
from backpack.config import Config
from backpack.ratelimit import MemoryRateLimiter
from backpack.services import Services, install
from backpack.store import NotesStore, StoreError, create_store

log = logging.getLogger(__name__)


def create_app(config: Config, store: NotesStore | None = None, testing: bool = False) -> Flask:
    """Builds the app from a validated Config; tests may inject a store."""
    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config.update(
        SECRET_KEY=config.secret_key,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=config.secure_cookies,
        MAX_CONTENT_LENGTH=64 * 1024,
        TESTING=testing,
        WTF_CSRF_TIME_LIMIT=None,
    )
    active_store = store if store is not None else create_store(config)
    install(app, Services(
        store=active_store,
        # Per account from one address, and a wider cap per address across accounts.
        account_limiter=MemoryRateLimiter(limit=5, window_seconds=300),
        address_limiter=MemoryRateLimiter(limit=30, window_seconds=300),
    ))

    demo_account: tuple[str, str] | None = None
    if config.store == 'memory' and store is None:
        from backpack import seed
        seed.seed(active_store)
        demo_account = (seed.DEMO_EMAIL, seed.DEMO_PASSWORD)

    CSRFProtect(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(notes.bp)

    @app.before_request
    def load_user() -> None:
        user_id = session.get('user_id')
        g.user = active_store.find_user(user_id) if user_id is not None else None

    @app.context_processor
    def globals_for_templates() -> dict[str, tuple[str, str] | None]:
        return {'demo_account': demo_account}

    @app.route('/')
    def home() -> ResponseReturnValue:
        if g.user is not None:
            return redirect(url_for('notes.index'))
        return render_template('index.html')

    app.after_request(security.harden_response)
    _register_error_pages(app)
    return app


def _register_error_pages(app: Flask) -> None:
    messages = {
        400: ('Something was wrong with that request', 'The form may have expired. Go back, reload and try again.'),
        403: ('Not allowed', 'You do not have access to that page.'),
        404: ('Not found', 'That page or note does not exist.'),
        413: ('Too large', 'That submission is larger than Backpack accepts.'),
        500: ('Something went wrong', 'The problem has been logged. Please try again in a moment.'),
        503: ('Temporarily unavailable', 'Backpack cannot reach its database right now. Please try again shortly.'),
    }

    def render(code: int) -> ResponseReturnValue:
        title, detail = messages[code]
        return render_template('error.html', title=title, detail=detail), code

    for code in (400, 403, 404, 413, 500):
        app.register_error_handler(code, lambda error, code=code: render(code))

    @app.errorhandler(StoreError)
    def store_unavailable(error: StoreError) -> ResponseReturnValue:
        log.error('store error: %s', error)
        return render(503)
