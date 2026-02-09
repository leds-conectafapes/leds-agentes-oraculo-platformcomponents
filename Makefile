.PHONY: setup test coverage test-e2e clean

# Variables
PYTHON = python3
VENV = .venv
VENV_BIN = $(VENV)/bin
PIP = $(VENV_BIN)/pip
PYTEST = $(VENV_BIN)/pytest
TEST_CMD = $(PYTEST)
COV_CMD = $(PYTEST) --cov=oraculo_events tests/ --cov-report=term-missing --cov-fail-under=80

setup:
	@echo "Setting up environment..."
	@if [ ! -d "$(VENV)" ]; then \
		echo "Creating virtual environment..."; \
		$(PYTHON) -m venv $(VENV); \
	fi
	@echo "Installing dependencies..."
	$(PIP) install -r libs/python/requirements.txt
	@echo "Installing oraculo_events package in editable mode..."
	$(PIP) install -e libs/python

test:
	@echo "Running tests..."
	cd libs/python && ../../$(TEST_CMD)

coverage:
	@echo "Checking coverage..."
	cd libs/python && ../../$(COV_CMD)

test-e2e:
	@echo "Running E2E tests..."
	@if [ -d "libs/python/tests/e2e" ]; then \
		cd libs/python && ../../$(PYTEST) tests/e2e/ -v; \
	else \
		echo "No E2E tests found. Create libs/python/tests/e2e/ directory to add E2E tests."; \
	fi


clean:
	@echo "Cleaning up..."
	-find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	-rm -f .coverage
	-rm -rf htmlcov
	-rm -rf $(VENV)
