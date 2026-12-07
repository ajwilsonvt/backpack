"""Reads and validates every setting from environment variables, exactly once.

No other module reads the environment. Missing or malformed values fail at
startup with a ConfigError that names the variable.
"""
import binascii
import os
from collections.abc import Mapping
from typing import NamedTuple


class MysqlSettings(NamedTuple):
    host: str
    port: int
    user: str
    password: str
    database: str


class Config(NamedTuple):
    store: str                  # 'memory' (demo data, resets on restart) or 'mysql'
    secret_key: str             # signs session cookies
    secret_is_ephemeral: bool
    mysql: MysqlSettings | None  # None for the memory store
    secure_cookies: bool        # mark cookies Secure (enable behind HTTPS)
    port: int


STORES = ('memory', 'mysql')
MIN_SECRET_LENGTH = 32


class ConfigError(Exception):
    """A required setting is missing or invalid."""


def load_config(environ: Mapping[str, str] | None = None) -> Config:
    """Builds the immutable Config from a mapping (defaults to os.environ)."""
    env = os.environ if environ is None else environ

    store = env.get('BACKPACK_STORE', 'memory')
    if store not in STORES:
        raise ConfigError(f"BACKPACK_STORE must be one of: {', '.join(STORES)}")

    secret_key = env.get('BACKPACK_SECRET_KEY', '')
    secret_is_ephemeral = False
    if secret_key:
        if len(secret_key) < MIN_SECRET_LENGTH:
            raise ConfigError(f'BACKPACK_SECRET_KEY must be at least {MIN_SECRET_LENGTH} characters')
        # The .env.example value is long enough to pass the length check, so refuse it by name.
        if 'replace-me' in secret_key:
            raise ConfigError('BACKPACK_SECRET_KEY still holds the .env.example placeholder')
    elif store == 'mysql':
        raise ConfigError('BACKPACK_SECRET_KEY is required when BACKPACK_STORE=mysql')
    else:
        # Demo data vanishes on restart anyway, so its sessions may too.
        secret_key = binascii.hexlify(os.urandom(32)).decode('ascii')
        secret_is_ephemeral = True

    mysql = _mysql_settings(env) if store == 'mysql' else None

    return Config(
        store=store,
        secret_key=secret_key,
        secret_is_ephemeral=secret_is_ephemeral,
        mysql=mysql,
        secure_cookies=_flag(env, 'BACKPACK_SECURE_COOKIES', False),
        port=_port(env, 'BACKPACK_PORT', 8000),
    )


def _mysql_settings(env: Mapping[str, str]) -> MysqlSettings:
    return MysqlSettings(
        host=_required(env, 'BACKPACK_MYSQL_HOST'),
        port=_port(env, 'BACKPACK_MYSQL_PORT', 3306),
        user=_required(env, 'BACKPACK_MYSQL_USER'),
        password=_required(env, 'BACKPACK_MYSQL_PASSWORD'),
        database=_required(env, 'BACKPACK_MYSQL_DATABASE'),
    )


def _required(env: Mapping[str, str], name: str) -> str:
    value = env.get(name, '')
    if not value:
        raise ConfigError(f'{name} is required when BACKPACK_STORE=mysql')
    return value


def _flag(env: Mapping[str, str], name: str, default: bool) -> bool:
    raw = env.get(name)
    if raw is None or raw == '':
        return default
    if raw.lower() in ('1', 'true', 'yes'):
        return True
    if raw.lower() in ('0', 'false', 'no'):
        return False
    raise ConfigError(f'{name} must be true or false')


def _port(env: Mapping[str, str], name: str, default: int) -> int:
    raw = env.get(name)
    if raw is None or raw == '':
        return default
    if not raw.isdigit() or not 0 < int(raw) < 65536:
        raise ConfigError(f'{name} must be a port number between 1 and 65535')
    return int(raw)
