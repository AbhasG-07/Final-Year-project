SHELL := /bin/bash
PY := backend/.venv/bin/python
PIP := backend/.venv/bin/pip
PYTEST := backend/.venv/bin/pytest
NODE_BIN := $(HOME)/.local/node/bin

.PHONY: setup backend frontend build test test-api eval clean

setup:
	python3 -m venv backend/.venv
	$(PIP) install --upgrade pip
	$(PIP) install -r backend/requirements.txt
	cd frontend && PATH=$(NODE_BIN):$$PATH npm install
	cp -n .env.example .env || true

backend:
	cd backend && .venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

frontend:
	cd frontend && PATH=$(NODE_BIN):$$PATH npm run dev

build:
	cd frontend && PATH=$(NODE_BIN):$$PATH npm run build

test:
	cd backend && PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/pytest

test-api:
	cd backend && PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/pytest app/tests/test_api.py -v

eval:
	$(PY) scripts/evaluate_models.py --models gemini-4-argon,claude-haiku-5-5 --per-class 6

clean:
	rm -rf backend/data/uploads backend/data/fabricspec.db* frontend/dist
