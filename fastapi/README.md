# FastAPI Service

A FastAPI-based backend service for the Nursing Policy Assistant application.

## Overview

This service provides REST API endpoints for policy management and AI-powered assistance functionality.

## Quick Start

### Local Development

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the application:
   ```bash
   python main.py
   ```

The service will start on `http://localhost:8000` by default.

### Docker Deployment

- `fastapi/docker/Dockerfile` - Dockerfile for building the service image

Use the provided build scripts to create and deploy Docker images:

- `build_local.sh` - Build and run locally for testing
- `build_ecr_dev.sh` - Build and push to ECR development environment
- `build_ecr_qa.sh` - Build and push to ECR QA environment

These scripts handle Docker image creation, container management, and deployment to different environments.

## Mock Services

The `/src/mock_services/` folder contains mock implementations for external dependencies during development and testing:

- `mock_opensearch_service.py` - Simulates OpenSearch functionality for document retrieval
- `mock_oss_return.py` - Provides mock data responses
- `mock_oss_return_code_blue.py` - Contains specific mock responses for code blue scenarios

These mock services allow development and testing without requiring live external services.

## AI Configuration

The `ai_models.py` file contains AI model configuration and parameters:

- Defines available AI models (GPT, Claude, Nova, embedding models)
- Manages model selection and switching
- Provides utilities for AI service integration
- Contains service classes for testing different AI providers (Bedrock, OpenAI, etc.)

## Project Structure

```
src/
├── api.py            # API route end points
├── mock_services/    # Mock implementations for testing
├── models/           # Pydantic models for data validation/serialization
└── services/         # Core services
```
