# Backpack

**Python 3.13 · Flask 3.1 · MySQL · server-rendered HTML**

A private notes journal. Users sign up, write notes, and search them with ranked, highlighted full-text results, and see which notes relate to each other and why. Every query is scoped to the signed-in owner.

## Requirements

- Python 3.13 (a `conda` environment is provided). The demo needs nothing else.
- A MySQL 8 install for persistent storage. No packaged path removes that requirement.

## Run

```sh
conda env create -f environment.yml && conda activate backpack
make dev          # demo mode: no database needed, opens http://127.0.0.1:8000
```

The demo account appears on the landing page. To use MySQL, copy `.env.example` to `.env`, set `BACKPACK_STORE=mysql` and the `BACKPACK_MYSQL_*` values, then run:

```sh
make migrate      # tables, indexes, stored procedures, related-notes backfill
make seed         # optional demo account
make dev
```

## Test

```sh
make test         # auth, rate limit, isolation, CRUD, search, related notes, store contract
make lint
make typecheck    # strict mypy
```

## Layout

```
backpack/          app factory, config, auth and notes blueprints, search
backpack/store/    NotesStore interface with memory and MySQL implementations
migrations/        numbered SQL: schema and stored procedures
templates/         server-rendered Jinja pages
```

[How it works](docs/DEEP_DIVE.md)
