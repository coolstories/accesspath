# AccessPath shortcuts. Run from the repository root.
.PHONY: help setup build serve test test-backend test-frontend bench explore-bench

help:
	@echo "make setup          install backend (uv), Chromium and frontend dependencies, build the UI"
	@echo "make serve          start API + UI (http://127.0.0.1:8765) and benchmark sites (:8766)"
	@echo "make test           run all automated tests (backend incl. browser/e2e, frontend)"
	@echo "make bench          scenario benchmark vs axe-core (no AI, free)"
	@echo "make explore-bench  AI exploration benchmark on dev portals (paid model calls, about \$$0.01)"

setup:
	cd backend && uv sync && uv run playwright install chromium
	cd frontend && npm ci && npm run build

build:
	cd frontend && npm run build

serve:
	cd backend && uv run python -m accesspath.cli serve

test: test-frontend test-backend

test-backend:
	cd backend && uv run pytest -q

test-frontend:
	cd frontend && npm test && npx tsc -b

bench:
	cd backend && uv run python -m accesspath.cli bench --repeat 3

explore-bench:
	cd backend && uv run python -m accesspath.cli explore-bench --split dev --repeat 3
