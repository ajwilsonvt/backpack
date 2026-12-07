PYTHON ?= python
# Exports variables from .env (if present) into each recipe's environment.
WITH_ENV = set -a; if [ -f .env ]; then . ./.env; fi; set +a;

.PHONY: dev start test lint typecheck migrate seed install

dev:            ## run locally and open the browser
	@$(WITH_ENV) $(PYTHON) run.py

start:          ## run without opening a browser
	@$(WITH_ENV) $(PYTHON) run.py --no-browser

test:
	@$(WITH_ENV) $(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check backpack tests run.py

typecheck:      ## strict mypy over the app (settings in mypy.ini)
	$(PYTHON) -m mypy

migrate:        ## apply SQL migrations (BACKPACK_STORE=mysql)
	@$(WITH_ENV) $(PYTHON) -m backpack.migrate && $(PYTHON) -m backpack.reindex

seed:           ## create the demo account in MySQL
	@$(WITH_ENV) $(PYTHON) -m backpack.seed

install:
	$(PYTHON) -m pip install -r requirements-dev.txt
