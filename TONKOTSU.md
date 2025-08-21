# REPO CONTEXT
This file contains important context about this repo for [Tonkotsu](https://www.tonkotsu.ai) and helps it work faster and generate better code.

## Initial Setup

### Python/Poetry Environment
```bash
# Install poetry if not already installed
curl -sSL https://install.python-poetry.org | python3 -

# Setup development environment with dependencies
poetry install --with dev

# Install pre-commit hooks
poetry run pre-commit install
```

### Alternative Python Environment (using pip and venv)
```bash
# Create virtual environment (.venv is inferred from project structure)
python -m venv .venv

# Activate virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### Node.js/React Environment
```bash
# Install Node.js dependencies
npm install

# Note: This is for the dashboard frontend component
```

## Build Commands

### Python Build
```bash
# Using Poetry
poetry build

# Using Makefile
make build-wheel
```

### React Build
```bash
npm run build
```

## Lint Commands

### Python Linting
```bash
# Using Poetry
poetry run ruff check src tests
poetry run black --check src tests
poetry run isort --check-only src tests

# Using Makefile
make lint

# Fix linting issues automatically
make lint-fix
```

### JavaScript Linting
```bash
npm run lint
```

## Test Commands

### Python Tests
```bash
# Using Poetry
poetry run pytest -v --cov=pdt_ingest --cov-report=term-missing

# Using Makefile
make test

# CI mode tests
make test-ci
```

### React Tests
```bash
npm test
```

## Dev Server Commands

### Python Dev Server
```bash
# Using uvicorn directly
uvicorn main:app --reload

# Using the Makefile target (if available)
make dev-server

# Alternative: using FastAPI with gunicorn for production-like testing
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker
```

### React Dev Server
```bash
npm start
```

## Additional Commands

### Type Checking
```bash
poetry run mypy src
# or
make type-check
```

### Security Scanning
```bash
poetry run bandit -r src
# or  
make security-scan
```

### Docker Commands
```bash
# Build Docker image
make build-image

# Run Docker container
make docker-run
```

### Code Formatting
```bash
# Format Python code
make format
# or
poetry run black src tests
poetry run isort src tests
```

## Project Structure Notes

This is a hybrid Python/JavaScript project with:
- Python backend using Poetry for dependency management
- React frontend using npm
- FastAPI for the web API
- Both PyPI and npm package managers are used
- Virtual environment should be placed in `.venv` directory
- Uses pytest for Python testing and Jest (via react-scripts) for JavaScript testing