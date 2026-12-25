.DEFAULT_GOAL := help

.PHONY: help sync lock format lint test check lint-llm test-llm check-llm docs build clean

help:
	@echo "make sync       install the locked dependencies"
	@echo "make lock       upgrade the locked dependencies"
	@echo "make format     fix and format the code"
	@echo "make lint       ruff, mypy and changelog checks"
	@echo "make test       all tests (compiles C, about two minutes)"
	@echo "make check      lint and test"
	@echo "make check-llm  terse lint and the tests that need no compiler (seconds)"
	@echo "make docs       build the documentation into site/"
	@echo "make build      build the wheel and sdist"
	@echo "make clean      remove caches, builds and recython run evidence"

sync:
	uv sync

lock:
	uv lock --upgrade

format:
	uv run ruff check --fix .
	uv run ruff format .

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy
	uv run kaclm validate

test:
	uv run pytest

check: lint test

lint-llm:
	uv run ruff check --quiet .
	uv run mypy --no-error-summary

test-llm:
	uv run pytest -q -m "not compiler"

check-llm: lint-llm test-llm

docs:
	cp CHANGELOG.md docs/changelog.md
	uv run --with-requirements docs/requirements.txt mkdocs build --strict

build:
	uv build --no-sources

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache .recython dist build site docs/changelog.md
