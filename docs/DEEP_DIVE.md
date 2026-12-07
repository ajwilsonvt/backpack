# How Backpack works

Backpack is a server-rendered Flask app for private notes: accounts, notes with create, read, update and delete, and ranked full-text search. Each feature is small. What makes the project worth reading is **how privacy and safety are built into its structure**: one place reads configuration, the data interface cannot express an unscoped query, demo mode swaps in a different store instead of branching on a flag, and search behaves the same in MySQL and in memory. This document covers each of those pieces.

## 1. Configuration: read once, validated, no secrets in code

`backpack/config.py` is the only module that reads environment variables. It returns an immutable `Config` namedtuple and raises `ConfigError`, naming the variable, for anything missing or malformed:

- `BACKPACK_STORE` must be `memory` or `mysql`.
- `BACKPACK_SECRET_KEY` signs session cookies. It must be at least 32 characters, and it is **required** for MySQL. In demo mode a random key is generated per process, which is harmless because demo data disappears on restart anyway.
- MySQL host, user, password and database have **no defaults**. A forgotten variable fails at startup instead of silently connecting somewhere unexpected.
- Ports and booleans are parsed strictly. `BACKPACK_PORT=eighty` is an error, not a fallback.

The tests call `load_config` with plain dictionaries, so configuration rules are verified without touching the real environment. `.env.example` lists every variable with fake values. `.env` is git-ignored, and the Makefile exports it into each command.

## 2. A store interface that cannot forget the owner

Persistence sits behind one abstract interface, `NotesStore`. Every note operation takes the owner's id:

```python
get_note(owner_id, note_id)
update_note(owner_id, note_id, title, body)
search_notes(owner_id, terms)
```

There is no `get_note(note_id)`. A route **cannot** fetch a note without naming whose note it is, so "forgot to check ownership", the most common authorization bug in CRUD apps, cannot be written. Routes always pass `g.user.id`. Another user's note is indistinguishable from a missing one, and both return 404, so the app does not even confirm that the id exists.

The MySQL implementation enforces the same rule a second time in the database. Every stored procedure filters on `note_user_id = p_user_id`. `tests/test_isolation.py` signs in as two users and tries every route, including edit, delete and search, against the other user's note.

## 3. Demo mode is a different store, not an `if`

`create_store(config)` is the only place that chooses an implementation:

- **`MemoryNotesStore`** keeps users and notes in dictionaries behind a lock. It is the default, and it is seeded with a demo account at startup.
- **`MysqlNotesStore`** calls stored procedures through PyMySQL.

Routes and templates import neither. They talk to `current_app.store`. Because no feature code checks "are we in demo mode?", the demo exercises the same routes, validation and security as production.

To keep the two stores honest, `tests/test_store_contract.py` runs **one suite against both**. It covers email uniqueness, owner-scoped create, read, update and delete, and search requiring every term. The MySQL run is skipped unless `BACKPACK_TEST_MYSQL=1` points it at a migrated database.

## 4. MySQL: schema, procedures, migrations

`migrations/001_schema.sql` creates two InnoDB tables in `utf8mb4`:

- `tbl_user` has a unique key on the lowercased email.
- `tbl_note` has a foreign key to its owner (`ON DELETE CASCADE`), a composite index on `(owner, updated)` for the newest-first list, and a `FULLTEXT` index on title and body.

`migrations/002_procedures.sql` defines one stored procedure per data operation, the data-access style the original prototype explored. Two details are easy to miss:

- **`ROW_COUNT()` counts changed rows, not matched rows.** Saving a note without changes would report "0 rows" and look like "not found". The connection sets `CLIENT.FOUND_ROWS`, so MySQL reports matched rows instead.
- **`DELIMITER` is not SQL.** Procedure bodies contain `;`, so scripts switch the delimiter to `$$`. That directive is interpreted by the `mysql` command-line client and never sent to the server. `backpack/migrate.py` splits statements the same way the client does. It applies each numbered file once, records it in a `schema_version` table, and supports `--dry-run`.

## 5. Full-text search that behaves the same everywhere

Search has to give the same answers from MySQL's `FULLTEXT` index and from the in-memory store. `backpack/search.py` makes the rules explicit and shared:

1. **Parse once.** The query is split into word tokens and lowercased. Words shorter than 3 characters and InnoDB's default stopwords (`the`, `of`, `about`, …) are dropped, because InnoDB would silently ignore them. The page lists them as *ignored* instead of returning a confusing empty result.
2. **Require every term, as a prefix.** For MySQL this becomes a boolean-mode query, `+entrop* +enthalp*`. The terms contain only word characters, so a user cannot inject full-text operators such as `-`, `"`, `@` or `~`. The memory store applies the same rule with a word-prefix regex.
3. **Rank.** MySQL returns its relevance score. The memory store weights title matches three times body matches. Both break ties by most recently updated.
4. **Explain.** Each result lists the terms it matched and its score. It shows a snippet centered on the first match.

**Snippets are an XSS trap.** They are built from user text and then marked up with `<mark>`. `highlight()` escapes every slice of the note **before** inserting tags, and builds the result as `Markup`, so Jinja won't escape the tags a second time. A test confirms that a note containing `<b>` produces `&lt;b&gt;<mark>…`, never raw HTML.

## 6. Accounts and sessions

- **Password hashing.** PBKDF2-HMAC-SHA256 with 600,000 iterations and a 16-byte random salt, via Werkzeug. The method and the iteration count are stored inside each hash, so the cost can be raised later without invalidating existing accounts. The tests lower the cost to keep the suite fast.
- **No account enumeration.** An unknown email still runs a full password check against a dummy hash. Response time and message are the same as for a wrong password.
- **Session fixation.** Signing in clears the session before storing the user id.
- **Cookies.** `HttpOnly` is on, `Secure` is set when configured, and there is no `Domain` attribute. This Flask release has no `SameSite` setting, so an `after_request` hook appends `SameSite=Lax` to every cookie.
- **CSRF.** Flask-WTF's `CsrfProtect` requires a token on every POST. That includes **sign out**, which is a POST, so a hostile page cannot log users out with an image tag.
- **Safe redirects.** The `?next=` target after sign-in must be a same-site relative path. `//evil.example` is refused.
- **Response headers.** `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, and `Cache-Control: no-store`, so private notes don't linger in shared caches.

Error pages never echo exception text. A database outage raises `StoreError`, which is logged and rendered as a friendly 503.

## 7. How it's tested

All tests use pytest and Flask's test client against the memory store:

| File | What it proves |
|---|---|
| `test_config.py` | demo mode needs no configuration; MySQL demands every variable; bad values name the variable |
| `test_auth.py` | hashing, duplicate emails, validation messages, identical failures for unknown email and wrong password, safe redirects, cookie flags |
| `test_notes.py` | login required everywhere, empty state, full create/read/update/delete, draft kept on validation errors, escaping, newest-first order |
| `test_isolation.py` | a second account cannot list, view, edit, delete or search the first account's note |
| `test_search.py` | query parsing, operator stripping, escaped highlighting, ranking, all-terms matching, ignored-word messages |
| `test_store_contract.py` | memory and MySQL stores behave identically |
