.PHONY: install scrape test lint format clean help

# Default target
help:
	@echo "Available targets:"
	@echo "  install  - Install all dependencies via UV"
	@echo "  scrape   - Execute the web scraping spider"
	@echo "  test     - Execute the complete test suite"
	@echo "  lint     - Run ruff checks"
	@echo "  format   - Automatically format code using ruff"
	@echo "  clean    - Clean up generated files and caches"
	@echo "  help     - Show this help message"

# Install dependencies using UV
install:
	@echo "Installing dependencies with UV..."
	uv sync --dev
	@echo "Dependencies installed successfully!"

# Execute the web scraping spider
scrape:
	@echo "Starting wool scraping process..."
	uv run python -m wool_scraper.main
	@echo "Scraping completed!"

# Execute the complete test suite
test:
	@echo "Running test suite..."
	uv run pytest -v --no-cov
	@echo "Tests completed!"

# Run ruff checks
lint:
	@echo "Running code quality checks..."
	@echo "Running ruff linter..."
	uv run ruff check .
	@echo "Linting completed!"

# Automatically format code using ruff
format:
	@echo "Formatting code with ruff..."
	uv run ruff format .
	uv run ruff check --fix .
	@echo "Code formatting completed!"

# Clean up generated files and caches
clean:
	@echo "Cleaning up generated files..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".coverage" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	rm -f wool_data.xlsx 2>/dev/null || true
	rm -f wool_scraper.log 2>/dev/null || true
	@echo "Cleanup completed!"

# Development setup (install + format + lint)
dev-setup: install format lint
	@echo "Development environment setup completed!"

# Run tests with coverage report
test-cov:
	@echo "Running tests with coverage..."
	uv run pytest --cov=wool_scraper --cov-report=html --cov-report=term-missing
	@echo "Coverage report generated in htmlcov/"

# Quick check (format + lint + test)
check: format lint test
	@echo "All checks passed!"