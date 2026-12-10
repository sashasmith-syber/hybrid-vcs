# Makefile for Hybrid VCS project

.PHONY: help init install install-dev test test-cov lint format clean build upload docs serve-docs serve-slides status

# Default target
help:
	@echo "Available targets:"
	@echo "  init          - Set up development environment (venv + dependencies)"
	@echo "  run           - Start backend server in development mode"
	@echo "  run-local     - Start backend server with hot reload"
	@echo "  test          - Run tests"
	@echo "  test-cov      - Run tests with coverage"
	@echo "  lint          - Run linting (flake8, mypy)"
	@echo "  format        - Format code (black, isort)"
	@echo "  status        - Show production readiness dashboard"
	@echo "  reset-db      - Reset development database"
	@echo "  serve-slides  - Serve Reveal.js slides locally"
	@echo "  clean         - Clean build artifacts"
	@echo "  build         - Build distribution packages"
	@echo "  upload        - Upload to PyPI (requires credentials)"

# Development environment setup
init:
	@echo "Setting up development environment..."
	@if [ ! -d ".venv" ]; then \
		python3 -m venv .venv; \
	fi
	@. .venv/bin/activate && \
	pip install --upgrade pip && \
	pip install -r requirements.txt && \
	pip install -e ".[dev,docs]"
	@echo "✅ Development environment ready!"
	@echo "Run: source .venv/bin/activate"

# Server startup
run:
	@echo "Starting Hybrid VCS server..."
	@. .venv/bin/activate && python app.py

run-local: run

# Status dashboard
status:
	python show_status.py

# Testing
test:
	. .venv/bin/activate && pytest tests/ -v

test-cov:
	. .venv/bin/activate && pytest tests/ -v --cov=hybrid_vcs --cov-report=html --cov-report=term

# Code quality
lint:
	. .venv/bin/activate && flake8 hybrid_vcs/ tests/
	. .venv/bin/activate && mypy hybrid_vcs/

format:
	. .venv/bin/activate && black hybrid_vcs/ tests/ examples/
	. .venv/bin/activate && isort hybrid_vcs/ tests/ examples/

# Database management
reset-db:
	@echo "Resetting development database..."
	@rm -f data/hybrid_vcs.db
	@mkdir -p data
	@echo "✅ Database reset complete"

# Slides hosting
serve-slides:
	@echo "Serving Reveal.js slides on http://localhost:4173"
	@cd slides && python -m http.server 4173

# Build and distribution
clean:
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build: clean
	python -m build

upload: build
	python -m twine upload dist/*