# ICE TRACK demo helpers.
#
# `make demo` is the one command to reset the database and load the six-month
# demo dataset. It is destructive by design: it drops and recreates the public
# schema, applies every migration in backend/db/init/, then seeds fresh data.
# Run it again to get back to the same known-good state during a presentation.

SHELL := /bin/bash
COMPOSE ?= docker compose
PYTHON ?= python

.PHONY: help demo demo-reset-volume check-docker

help: ## Show the available demo commands
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z_-]+:.*## / {printf "  %-22s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

check-docker:
	@docker info >/dev/null 2>&1 || { \
		echo "Docker is not running. Start Docker Desktop, then run 'make demo' again."; \
		exit 1; \
	}

demo: check-docker ## Reset the database and load the demo dataset
	$(COMPOSE) up -d --wait db
	$(COMPOSE) run --rm --build backend $(PYTHON) db/seed_demo.py

demo-reset-volume: check-docker ## Drop the Postgres volume, then reset and seed
	$(COMPOSE) down -v
	$(MAKE) demo