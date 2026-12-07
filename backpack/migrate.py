"""Applies migrations/NNN_*.sql in order and records each in schema_version.

Usage: python -m backpack.migrate [--dry-run]

Migration files may use the mysql client's DELIMITER directive (needed for
stored procedures). The client handles DELIMITER itself rather than sending it
to the server, so this runner splits statements the same way.
"""
import os
import re
import sys

MIGRATIONS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'migrations')
FILE_PATTERN = re.compile(r'^(\d{3})_[a-z0-9_]+\.sql$')


def split_statements(sql: str) -> list[str]:
    """Splits a script into statements, honoring DELIMITER lines and skipping comments."""
    statements: list[str] = []
    delimiter = ';'
    buffer: list[str] = []
    for line in sql.splitlines():
        stripped = line.strip()
        directive = re.match(r'^DELIMITER\s+(\S+)\s*$', stripped, re.IGNORECASE)
        if directive:
            delimiter = directive.group(1)
            continue
        if not buffer and (not stripped or stripped.startswith('--')):
            continue
        buffer.append(line)
        if stripped.endswith(delimiter):
            statement = '\n'.join(buffer).rstrip()
            statements.append(statement[:-len(delimiter)].rstrip())
            buffer = []
    if ''.join(buffer).strip():
        statements.append('\n'.join(buffer).strip())
    return statements


def pending_migrations(applied: set[int]) -> list[tuple[int, str]]:
    """Returns (version, path) for every migration file not yet applied, in order."""
    found: list[tuple[int, str]] = []
    for name in sorted(os.listdir(MIGRATIONS_DIR)):
        match = FILE_PATTERN.match(name)
        if match and int(match.group(1)) not in applied:
            found.append((int(match.group(1)), os.path.join(MIGRATIONS_DIR, name)))
    return found


def main(argv: list[str]) -> None:
    import pymysql

    from backpack.config import ConfigError, load_config

    dry_run = '--dry-run' in argv
    try:
        config = load_config()
    except ConfigError as error:
        sys.exit(f'Configuration error: {error}')
    if config.store != 'mysql':
        sys.exit('Migrations target MySQL; set BACKPACK_STORE=mysql and the BACKPACK_MYSQL_* variables.')

    settings = config.mysql
    if settings is None:
        sys.exit('BACKPACK_MYSQL_* settings are missing.')
    connection = pymysql.connect(host=settings.host, port=settings.port, user=settings.user,
                                 password=settings.password, database=settings.database,
                                 charset='utf8mb4', autocommit=True)
    try:
        with connection.cursor() as cursor:
            cursor.execute('CREATE TABLE IF NOT EXISTS schema_version ('
                           ' version INT NOT NULL PRIMARY KEY,'
                           ' applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP)')
            cursor.execute('SELECT version FROM schema_version')
            applied = {row[0] for row in cursor.fetchall()}
            pending = pending_migrations(applied)
            if not pending:
                print('Database is up to date.')
            for version, path in pending:
                with open(path, encoding='utf-8') as handle:
                    statements = split_statements(handle.read())
                action = 'Would apply' if dry_run else 'Applying'
                print(f'{action} {os.path.basename(path)} ({len(statements)} statements)')
                if dry_run:
                    continue
                for statement in statements:
                    cursor.execute(statement)
                cursor.execute('INSERT INTO schema_version (version) VALUES (%s)', (version,))
    finally:
        connection.close()


if __name__ == '__main__':
    main(sys.argv[1:])
