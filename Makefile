# Makefile for PDT Ingest - Reproducible Build System

# Variables
PYTHON_VERSION := 3.10
VENV := .venv
POETRY := poetry
PROJECT_NAME := pdt-ingest
VERSION := $(shell $(POETRY) version --short)
IMAGE_NAME := pdt-ingest
REGISTRY := us-central1-docker.pkg.dev
PROJECT_ID := $(shell gcloud config get-value project 2>/dev/null)
REPO_NAME := pdt-ingest

# Colors for output
GREEN := \033[0;32m
YELLOW := \033[1;33m
NC := \033[0m # No Color

.PHONY: help setup clean lint test build-wheel build-image push-image scan-image docker-run repro-check

help: ## Show this help message
	@echo "$(GREEN)PDT Ingest Build System$(NC)"
	@echo "Available targets:"
	@awk 'BEGIN {FS = ":.*##"} /^[a-zA-Z_-]+:.*##/ {printf "  $(YELLOW)%-20s$(NC) %s\n", $$1, $$2}' $(MAKEFILE_LIST)

setup: ## Setup development environment
	@echo "$(GREEN)Setting up development environment...$(NC)"
	@if ! command -v poetry >/dev/null 2>&1; then \
		echo "Poetry not found. Installing..."; \
		curl -sSL https://install.python-poetry.org | python3 -; \
	fi
	$(POETRY) install --with dev
	$(POETRY) run pre-commit install
	@echo "$(GREEN)Setup complete!$(NC)"

clean: ## Clean build artifacts
	@echo "$(GREEN)Cleaning build artifacts...$(NC)"
	rm -rf dist/
	rm -rf build/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf .coverage
	rm -rf .mypy_cache/
	rm -rf .ruff_cache/
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	docker image prune -f 2>/dev/null || true

export-requirements: ## Export requirements with hashes
	@echo "$(GREEN)Exporting requirements with hashes...$(NC)"
	$(POETRY) export --format requirements.txt --with-hashes --output requirements.txt
	@echo "Requirements exported to requirements.txt"

lint: ## Run linters
	@echo "$(GREEN)Running linters...$(NC)"
	$(POETRY) run ruff check src tests
	$(POETRY) run black --check src tests
	$(POETRY) run isort --check-only src tests

lint-fix: ## Fix linting issues
	@echo "$(GREEN)Fixing linting issues...$(NC)"
	$(POETRY) run ruff check --fix src tests
	$(POETRY) run black src tests
	$(POETRY) run isort src tests

type-check: ## Run type checking
	@echo "$(GREEN)Running type checking...$(NC)"
	$(POETRY) run mypy src

security-scan: ## Run security scanning
	@echo "$(GREEN)Running security scan...$(NC)"
	$(POETRY) run bandit -r src

test: ## Run unit tests
	@echo "$(GREEN)Running unit tests...$(NC)"
	$(POETRY) run pytest -v --cov=pdt_ingest --cov-report=term-missing

test-ci: ## Run tests in CI mode
	@echo "$(GREEN)Running tests in CI mode...$(NC)"
	$(POETRY) run pytest -v --cov=pdt_ingest --cov-report=xml --junitxml=junit.xml

build-wheel: export-requirements ## Build Python wheel
	@echo "$(GREEN)Building Python wheel...$(NC)"
	$(POETRY) build
	@echo "$(GREEN)Wheel built successfully!$(NC)"
	@ls -la dist/
	@sha256sum dist/*.whl dist/*.tar.gz > dist/sha256sums.txt
	@echo "$(GREEN)SHA256 checksums saved to dist/sha256sums.txt$(NC)"

build-image: export-requirements ## Build Docker image locally
	@echo "$(GREEN)Building Docker image...$(NC)"
	docker build \
		--build-arg VERSION=$(VERSION) \
		-t $(IMAGE_NAME):$(VERSION) \
		-t $(IMAGE_NAME):latest \
		.
	@echo "$(GREEN)Docker image built: $(IMAGE_NAME):$(VERSION)$(NC)"

push-image: ## Push Docker image to registry
	@echo "$(GREEN)Pushing Docker image to registry...$(NC)"
	@if [ -z "$(PROJECT_ID)" ]; then \
		echo "Error: PROJECT_ID not set. Run 'gcloud config set project YOUR_PROJECT_ID'"; \
		exit 1; \
	fi
	docker tag $(IMAGE_NAME):$(VERSION) $(REGISTRY)/$(PROJECT_ID)/$(REPO_NAME)/$(IMAGE_NAME):$(VERSION)
	docker tag $(IMAGE_NAME):$(VERSION) $(REGISTRY)/$(PROJECT_ID)/$(REPO_NAME)/$(IMAGE_NAME):latest
	docker push $(REGISTRY)/$(PROJECT_ID)/$(REPO_NAME)/$(IMAGE_NAME):$(VERSION)
	docker push $(REGISTRY)/$(PROJECT_ID)/$(REPO_NAME)/$(IMAGE_NAME):latest

scan-image: ## Scan Docker image for vulnerabilities
	@echo "$(GREEN)Scanning Docker image for vulnerabilities...$(NC)"
	@if ! command -v trivy >/dev/null 2>&1; then \
		echo "Trivy not found. Please install trivy for vulnerability scanning."; \
		exit 1; \
	fi
	trivy image --exit-code 1 --severity CRITICAL,HIGH $(IMAGE_NAME):$(VERSION)

docker-run: ## Run Docker container locally
	@echo "$(GREEN)Running Docker container locally...$(NC)"
	docker run --rm -p 8080:8080 $(IMAGE_NAME):$(VERSION)

sbom: ## Generate Software Bill of Materials
	@echo "$(GREEN)Generating SBOM...$(NC)"
	@if ! command -v syft >/dev/null 2>&1; then \
		echo "Syft not found. Please install syft for SBOM generation."; \
		exit 1; \
	fi
	mkdir -p sbom/
	syft $(IMAGE_NAME):$(VERSION) -o spdx-json > sbom/$(PROJECT_NAME)-$(VERSION).json
	@echo "$(GREEN)SBOM saved to sbom/$(PROJECT_NAME)-$(VERSION).json$(NC)"

repro-check: ## Reproducibility check
	@echo "$(GREEN)Running reproducibility check...$(NC)"
	@./scripts/repro_check.sh

all-checks: lint type-check security-scan test ## Run all checks

ci-pipeline: all-checks build-wheel build-image scan-image sbom ## Full CI pipeline

release: ## Prepare release (bump version, tag, and build)
	@echo "$(GREEN)Preparing release...$(NC)"
	@echo "Current version: $(VERSION)"
	@read -p "Enter new version: " new_version; \
	$(POETRY) version $$new_version; \
	git add pyproject.toml; \
	git commit -m "Bump version to $$new_version"; \
	git tag "v$$new_version"; \
	echo "$(GREEN)Version bumped to $$new_version and tagged$(NC)"
	@echo "$(YELLOW)Run 'git push && git push --tags' to trigger CI pipeline$(NC)"

dev-install: ## Install package in development mode
	@echo "$(GREEN)Installing package in development mode...$(NC)"
	$(POETRY) install -E dev

# Development helpers
format: ## Format code
	@echo "$(GREEN)Formatting code...$(NC)"
	$(POETRY) run black src tests
	$(POETRY) run isort src tests

check-poetry: ## Check poetry lock file is up to date
	@echo "$(GREEN)Checking poetry lock file...$(NC)"
	$(POETRY) check --lock

update-deps: ## Update dependencies
	@echo "$(GREEN)Updating dependencies...$(NC)"
	$(POETRY) update
	$(POETRY) export --format requirements.txt --with-hashes --output requirements.txt

# Docker development
docker-shell: ## Run shell in Docker container
	docker run --rm -it --entrypoint /bin/bash $(IMAGE_NAME):$(VERSION)

docker-logs: ## Show Docker container logs
	docker logs -f $(shell docker ps -q --filter ancestor=$(IMAGE_NAME):$(VERSION))

# GCS helpers (requires gcloud CLI)
upload-wheel: build-wheel ## Upload wheel to GCS
	@if [ -z "$(PROJECT_ID)" ]; then \
		echo "Error: PROJECT_ID not set. Run 'gcloud config set project YOUR_PROJECT_ID'"; \
		exit 1; \
	fi
	gsutil cp dist/*.whl gs://pdt-artifacts-$(PROJECT_ID)/python-wheels/$(VERSION)/
	gsutil cp dist/*.tar.gz gs://pdt-artifacts-$(PROJECT_ID)/python-wheels/$(VERSION)/
	gsutil cp dist/sha256sums.txt gs://pdt-artifacts-$(PROJECT_ID)/python-wheels/$(VERSION)/

# Info
info: ## Show build information
	@echo "$(GREEN)Build Information:$(NC)"
	@echo "Project: $(PROJECT_NAME)"
	@echo "Version: $(VERSION)"
	@echo "Python: $(PYTHON_VERSION)"
	@echo "Project ID: $(PROJECT_ID)"
	@echo "Registry: $(REGISTRY)"
	@echo "Image: $(IMAGE_NAME):$(VERSION)"
	@git log -1 --pretty=format:"Commit: %H%nAuthor: %an <%ae>%nDate: %ad%nMessage: %s%n"