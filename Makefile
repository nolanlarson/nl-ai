# CI runs these same targets, so a passing `make check` predicts a passing build.

# The oldest and newest Python versions the package supports.
PYTHON_MIN := 3.12
PYTHON_MAX := 3.15

RUN := uv run --all-extras
EXTRAS := gemini,google-cloud,llm,observability,security,web

.PHONY: help setup format lint typecheck test test-newest-python test-lowest \
	build package-check audit check clean

help: ## Show this list
	@grep -E '^[a-z-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  %-20s %s\n", $$1, $$2}'

setup: ## Create .venv with every extra and development tool
	uv sync --all-extras

format: ## Format and apply safe fixes
	$(RUN) ruff format .
	$(RUN) ruff check --fix .

lint: ## Check formatting, code, and workflow security
	$(RUN) ruff format --check .
	$(RUN) ruff check .
	$(RUN) zizmor .github

typecheck: ## Run mypy in strict mode
	$(RUN) mypy

test: ## Run tests on the Python in .python-version, or UV_PYTHON
	$(RUN) pytest

test-newest-python: ## Run tests on the newest supported Python
	uv run --isolated --all-extras --python $(PYTHON_MAX) pytest

test-lowest: ## Check each extra, and run the tests, at the minimum dependency versions
	$(RUN) python scripts/check_package.py --lowest --python $(PYTHON_MIN)
	uv venv --quiet --clear --python $(PYTHON_MIN) .venv-lowest
	uv pip install --quiet --python .venv-lowest --resolution lowest-direct \
		--group test -e '.[$(EXTRAS)]'
	.venv-lowest/bin/python -m pytest

build: ## Build the wheel and source archive
	rm -rf dist
	uv build

package-check: build ## Install the wheel with each extra, as an application would
	$(RUN) python scripts/check_package.py dist/*.whl --python $(PYTHON_MIN) --python $(PYTHON_MAX)

audit: ## Look for known vulnerabilities in the locked and declared minimum versions
	uv audit --locked --preview-features audit-command
	$(RUN) python scripts/audit_minimums.py

check: lint typecheck test test-newest-python test-lowest package-check audit ## Everything CI runs

clean: ## Remove build output and caches
	rm -rf dist .venv .venv-lowest .mypy_cache .pytest_cache .ruff_cache
