# Backpack

**Python · Flask · MySQL · Bootstrap 3**

A private notes journal. Users sign up, write notes, and search them with ranked, highlighted full-text results. Every query is scoped to the signed-in owner.

## Requirements

- Python 3.5 (a `conda` environment is provided)
- MySQL 5.7+ for persistent storage. Optional: by default the app runs on a seeded in-memory store.

## Run

```sh
conda env create -f environment.yml && conda activate backpack
make dev          # demo mode: no database needed, opens http://127.0.0.1:5000
```

The demo account appears on the landing page. To use MySQL, copy `.env.example` to `.env`, set `BACKPACK_STORE=mysql` and the `BACKPACK_MYSQL_*` values, then run:

```sh
make migrate      # tables, FULLTEXT index, stored procedures
make seed         # optional demo account
make dev
```

## Test

```sh
make test         # auth, owner isolation, CRUD, search, config, store contract
make lint
```

## Layout

```
backpack/          app factory, config, auth and notes blueprints, search
backpack/store/    NotesStore interface with memory and MySQL implementations
migrations/        numbered SQL: schema and stored procedures
templates/         server-rendered Jinja pages
```

[How it works](docs/DEEP_DIVE.md)
