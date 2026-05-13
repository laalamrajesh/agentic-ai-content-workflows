.PHONY: help install install-dev run-api run-worker migrate revision downgrade test lint format typecheck clean

help:
	@echo "Available targets:"
	@echo "  install       Install runtime dependencies"
	@echo "  install-dev   Install runtime + dev dependencies"
	@echo "  run-api       Run the FastAPI trigger API (uvicorn, reload)"
	@echo "  run-worker    Run the SQS execution worker"
	@echo "  migrate       Apply Alembic migrations to head"
	@echo "  revision m=.. Create a new Alembic autogenerate revision (m=\"message\")"
	@echo "  downgrade     Downgrade one Alembic revision"
	@echo "  test          Run pytest"
	@echo "  lint          Run ruff"
	@echo "  format        Run ruff format"
	@echo "  typecheck     Run mypy"
	@echo "  clean         Remove caches"

install:
	pip install -r requirements.txt

install-dev:
	pip install -r requirements-dev.txt

run-api:
	uvicorn apps.api.main:app --reload --host 0.0.0.0 --port 8000

run-worker:
	python -m apps.worker.worker

migrate:
	alembic upgrade head

revision:
	alembic revision --autogenerate -m "$(m)"

downgrade:
	alembic downgrade -1

test:
	pytest

lint:
	ruff check .

format:
	ruff format .

typecheck:
	mypy platform_core apps workflows

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	rm -rf .pytest_cache .mypy_cache .ruff_cache
