.PHONY: install install-cuda dev run test clean

# Install with uv (CPU)
install:
	uv sync

# Install with CUDA support
install-cuda:
	uv sync
	uv pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121

# Development mode
dev:
	uv sync --dev

# Run transcriber
run:
	cd cli && ../.venv/bin/python -m src.cli $(ARGS)

# Run tests
test:
	uv run pytest tests/ -v

# Run tests with coverage
test-cov:
	uv run pytest cli/tests/ -v --cov=cli/src --cov-report=term-missing

# Clean cache
clean:
	rm -rf .venv __pycache__ .pytest_cache
	find cli -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find cli -type f -name "*.pyc" -delete
