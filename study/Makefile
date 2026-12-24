# ===================================================================
# Development
# ===================================================================

install:
	uv sync --all-groups

run:
	uv run --directory backend python run.py

# ===================================================================
# Linting
# ===================================================================

lint:
	uv run ruff check .
	uv run ruff format --check .

ruff-fix:
	uv run ruff check --fix .
	uv run ruff format .

# ===================================================================
# Testing
# ===================================================================

test:
	uv run pytest

tests-%:
	uv run pytest -m $*

.PHONY: install run lint ruff-fix test
