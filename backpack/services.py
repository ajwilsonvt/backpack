"""The app's long-lived collaborators, kept in one typed record on the Flask app.

Routes reach them through services() instead of ad-hoc attributes on the app
object, so every use is visible to the type checker.
"""
from dataclasses import dataclass

from flask import Flask, current_app

from backpack.ratelimit import RateLimiter
from backpack.store import NotesStore

_KEY = 'backpack'


@dataclass(frozen=True)
class Services:
    store: NotesStore
    account_limiter: RateLimiter
    address_limiter: RateLimiter


def install(app: Flask, found: Services) -> None:
    app.extensions[_KEY] = found


def services() -> Services:
    """The Services of the app handling the current request."""
    found = current_app.extensions[_KEY]
    if not isinstance(found, Services):
        raise TypeError('create_app did not install Services')
    return found
