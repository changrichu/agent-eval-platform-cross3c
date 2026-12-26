.PHONY: install test lint eval eval-live

install:
	pip install -e ".[dev]"

test:
	python -m pytest -q

lint:
	python -m ruff check src tests

eval:
	python -m agent_eval_platform run --offline --gate

eval-live:
	python -m agent_eval_platform run --live --gate
