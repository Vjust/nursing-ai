# AWS Step Functions Data Ingestion Pipeline Makefile
.PHONY: help install test test-unit test-integration test-coverage test-manual clean build deploy run

# Default target
help:
	@echo "AWS Step Functions Data Ingestion Pipeline"
	@echo "=========================================="
	@echo ""
	@echo "🚀 QUICK START COMMANDS:"
	@echo "  make setup                    - Initial setup (install deps, create .env)"
	@echo "  make test                     - Run all tests"
	@echo "  make test-bucket BUCKET=name  - Test with your S3 bucket"
	@echo "  make build                    - Build Docker image"
	@echo "  make deploy                   - Deploy to AWS"
	@echo "  make run BUCKET=name          - Run pipeline locally"
	@echo ""
	@echo "�� DETAILED COMMANDS:"
	@echo ""
	@echo "Setup Commands:"
	@echo "  install     - Install Python dependencies"
	@echo "  setup       - Setup development environment"
	@echo ""
	@echo "Test Commands:"
	@echo "  test        - Run all tests"
	@echo "  test-unit   - Run unit tests only"
	@echo "  test-int    - Run integration tests only"
	@echo "  test-cov    - Run tests with coverage"
	@echo "  test-manual - Run manual integration test"
	@echo "  test-file   - Test specific file type extraction"
	@echo "  test-stepfuncs - Test Step Functions workflow"
	@echo ""
	@echo "Build & Deploy Commands:"
	@echo "  build       - Build Docker image"
	@echo "  deploy      - Deploy to AWS"
	@echo "  run         - Run pipeline locally"
	@echo ""
	@echo "Utility Commands:"
	@echo "  clean       - Clean up artifacts"
	@echo "  status      - Show project status"
	@echo ""
	@echo "💡 EXAMPLES:"
	@echo "  make setup"
	@echo "  make test-bucket BUCKET=my-pdf-bucket"
	@echo "  make test-file TYPE=pdf"
	@echo "  make test-formats"
	@echo "  make test-stepfuncs"
	@echo "  make build && make deploy"

# =============================================================================
# SETUP COMMANDS
# =============================================================================

install:
	@echo "Installing Python dependencies..."
	pip install -r requirements.txt
	@echo "Installing spaCy language model..."
	python -m spacy download en_core_web_sm

setup: install
	@echo "Setting up development environment..."
	@if [ ! -f .env ]; then \
		echo "Creating .env file from template..."; \
		cp .env.template .env; \
		echo "✅ .env file created. Please update with your AWS configuration."; \
	else \
		echo "✅ .env file already exists"; \
	@mkdir -p tests/integration tests/unit tests/fixtures tests/mocks
	@echo "✅ Development environment setup complete!"

# =============================================================================
# TEST COMMANDS
# =============================================================================

test:
	@echo "Running all tests..."	.venv/bin/pytest

test-unit:
	@echo "Running unit tests..."
	.venv/bin/pytest tests/unit/ -v

test-int:
	@echo "Running integration tests..."
	.venv/bin/pytest tests/integration/ -v

test-cov:
	@echo "Running tests with coverage..."
	.venv/bin/pytest --cov=src --cov-report=html --cov-report=term-missing

test-manual:
	@echo "Manual integration test runner"
	@echo "Usage: make test-manual BUCKET=your-bucket-name"
	@if [ -z "$(BUCKET)" ]; then \
		echo "❌ Please specify BUCKET parameter"; \
		echo "Example: make test-manual BUCKET=my-pdf-bucket"; \
		exit 1; \
	@echo "Running integration test with bucket: $(BUCKET)"
	.venv/bin/python tests/integration/test_step_functions_runner.py --bucket $(BUCKET) --max-files 1 --mode both

test-file:
	@echo "Test specific file type extraction"
	@echo "Usage: make test-file TYPE=pdf|docx|txt|json|csv"
	@if [ -z "$(TYPE)" ]; then \
		echo "❌ Please specify TYPE parameter"; \
		echo "Example: make test-file TYPE=pdf"; \
		exit 1; \
	fi
	@echo "Running file type tests for: $(TYPE)"
	.venv/bin/pytest tests/unit/test_document_extraction_unit.py -k "$(TYPE)" -v

# =============================================================================
# BUILD & DEPLOY COMMANDS
# =============================================================================

build:
	@echo "Building Docker image..."
	docker build -t ingestion-stepfuncs .

deploy: validate-aws
	@echo "Deploying to AWS..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make setup' first"; \
		exit 1; \
	fi
	./deploy.sh

run: validate-env
	@echo "Running pipeline locally..."
	@if [ -z "$(BUCKET)" ]; then \
		echo "❌ Please specify BUCKET parameter"; \
		echo "Example: make run BUCKET=my-pdf-bucket"; \
		exit 1; \
	fi
	@echo "Running pipeline with bucket: $(BUCKET)"
	@if [ -f .env ]; then \
		echo "Loading environment variables from .env file..."; \
		export $$(cat .env | grep -v '^#' | xargs) && .venv/bin/python tests/integration/test_step_functions_runner.py --bucket $(BUCKET) --max-files 5 --mode direct; \
	else \
		echo "⚠️  No .env file found, running without environment variables"; \
		.venv/bin/python tests/integration/test_step_functions_runner.py --bucket $(BUCKET) --max-files 5 --mode direct; \

run-logs: validate-env
	@echo "Running pipeline with detailed logs..."
	@if [ -z "$(BUCKET)" ]; then \
		echo "❌ Please specify BUCKET parameter"; \
		echo "Example: make run-logs BUCKET=my-pdf-bucket [PREFIX=Procedures/]"; \
		exit 1; \
	fi
	@if [ -n "$(PREFIX)" ]; then \
		echo "Running pipeline with bucket: $(BUCKET), prefix: $(PREFIX), and detailed logging"; \
	else \
		echo "Running pipeline with bucket: $(BUCKET) (no prefix), and detailed logging"; \
	fi
	@if [ -f .env ]; then \
		echo "Loading environment variables from .env file..."; \
		export $$(cat .env | grep -v '^#' | xargs) && PYTHONPATH=/Users/anitha/projects/ingestion-stepfuncs/src .venv/bin/python -c "import logging; import sys; logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', force=True); sys.path.insert(0, 'tests/integration'); from test_step_functions_runner import test_direct_pipeline_execution; result = test_direct_pipeline_execution('$(BUCKET)', '$(PREFIX)', 1); print('=== FINAL RESULT ==='); print(result)"; \
	else \
		echo "⚠️  No .env file found, running without environment variables"; \
		PYTHONPATH=/Users/anitha/projects/ingestion-stepfuncs/src .venv/bin/python -c "import logging; import sys; logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', force=True); sys.path.insert(0, 'tests/integration'); from test_step_functions_runner import test_direct_pipeline_execution; result = test_direct_pipeline_execution('$(BUCKET)', '$(PREFIX)', 1); print('=== FINAL RESULT ==='); print(result)"; \
	fi

# =============================================================================
# UTILITY COMMANDS
# =============================================================================

clean:
	@echo "Cleaning up artifacts..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache 2>/dev/null || true
	rm -rf htmlcov 2>/dev/null || true
	rm -rf .coverage 2>/dev/null || true
	rm -rf dist/ 2>/dev/null || true
	rm -rf build/ 2>/dev/null || true
	rm -rf *.egg-info/ 2>/dev/null || true
	@echo "✅ Cleanup complete"

status:
	@echo "Project Status:"
	@echo "==============="
	@echo "Python: $(shell python --version 2>/dev/null || echo '❌ Not found')"
	@echo "AWS CLI: $(shell aws --version 2>/dev/null || echo '❌ Not found')"
	@echo "Docker: $(shell docker --version 2>/dev/null || echo '❌ Not found')"
	@echo "Environment: $(shell [ -f .env ] && echo '✅ Configured' || echo '❌ Missing')"
	@echo "Tests: $(shell [ -d tests ] && echo '✅ Available' || echo '❌ Missing')"
	@echo "  Unit Tests: $(shell find tests/unit -name '*.py' 2>/dev/null | wc -l) files"
	@echo "  Integration Tests: $(shell find tests/integration -name '*.py' 2>/dev/null | wc -l) files"
	@echo "Source: $(shell find src -name '*.py' 2>/dev/null | wc -l) Python files"
	@echo "Dependencies: $(shell python -c 'import spacy, fitz, docx, sentence_transformers' 2>/dev/null && echo '✅ All installed' || echo '❌ Missing packages')"
	@echo "spaCy Model: $(shell python -c 'import en_core_web_sm' 2>/dev/null && echo '✅ Installed' || echo '❌ Missing')"

# =============================================================================
# VALIDATION COMMANDS
# =============================================================================

validate-env:
	@echo "Validating environment..."
	@if [ ! -f .env ]; then \
		echo "❌ .env file not found. Run 'make setup'"; \
		exit 1; \
	fi
	@if ! command -v .venv/bin/python >/dev/null 2>&1; then \
		echo "❌ Python virtual environment not found. Run 'make setup' first"; \
		exit 1; \
	fi
	@echo "Validating Python packages..."
	@.venv/bin/python -c "import spacy, fitz, docx, sentence_transformers, langchain" 2>/dev/null || { \
		echo "❌ Missing required Python packages. Run 'make install'"; \
		exit 1; \
	}
	@.venv/bin/python -c "import en_core_web_sm" 2>/dev/null || { \
		echo "❌ spaCy language model not found. Run 'make install'"; \
		exit 1; \
	}
	@echo "✅ Environment validation passed"

validate-aws: validate-env
	@echo "Validating AWS configuration..."
	@if ! command -v aws >/dev/null 2>&1; then \
		echo "❌ AWS CLI not installed"; \
		exit 1; \
	fi
	@if ! aws sts get-caller-identity >/dev/null 2>&1; then \
		echo "❌ AWS credentials not configured"; \
		exit 1; \
	fi
	@if ! command -v docker >/dev/null 2>&1; then \
		echo "❌ Docker not installed"; \
		exit 1; \
	fi
	@echo "✅ AWS validation passed"

# =============================================================================
# QUICK COMMANDS
# =============================================================================

# Quick test with your bucket
test-bucket:
	@echo "Quick bucket test"
	@if [ -z "$(BUCKET)" ]; then \
		echo "❌ Please specify BUCKET parameter"; \
		echo "Example: make test-bucket BUCKET=my-pdf-bucket"; \
		exit 1; \
	fi
	@echo "Testing with bucket: $(BUCKET)"
	@if [ -f .env ]; then \
		echo "Loading environment variables from .env file..."; \
		export $$(cat .env | grep -v '^#' | xargs) && .venv/bin/python tests/integration/test_step_functions_runner.py --bucket $(BUCKET) --max-files 1 --mode both; \
	else \
		echo "⚠️  No .env file found, running without environment variables"; \
		.venv/bin/python tests/integration/test_step_functions_runner.py --bucket $(BUCKET) --max-files 1 --mode both; \
	fi

# Quick deployment
quick-deploy: build deploy
	@echo "✅ Quick deployment complete"

# Full setup and test
full-test: setup test
	@echo "✅ Full test suite complete"

# Test multi-format extraction
test-formats:
	@echo "Testing multi-format text extraction..."
	.venv/bin/pytest tests/integration/test_document_extraction_integration.py::TestDocumentExtractionIntegration::test_mixed_file_types_extraction -v
	.venv/bin/pytest tests/unit/test_document_extraction_unit.py -k "extract_text_from" -v

# Test Step Functions workflow
test-stepfuncs:
	@echo "Testing Step Functions workflow..."
	.venv/bin/pytest tests/unit/test_step_functions_unit.py -v
	.venv/bin/pytest tests/integration/test_step_functions_workflow.py -v
	.venv/bin/pytest tests/integration/test_step_functions_integration.py -v

# Default target
.DEFAULT_GOAL := help
