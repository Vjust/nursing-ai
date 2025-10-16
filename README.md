# Nursing AI Policy Assistant

A Nursing-AI-Chatbot application that provides intelligent assistance for nursing policies and procedures.

## Project Structure

```
├── chatbot-frontend/    # React frontend application
├── fastapi/            # FastAPI REST backend service
├── ingestion/          # Data ingestion pipeline
└── infra/             # Terraform infrastructure
```

## Components

### Frontend (`chatbot-frontend/`)
React-based user interface for the nursing chatbot.

### Backend (`fastapi/`)
FastAPI REST service providing API endpoints and AI integration.

### Ingestion (`ingestion/`)
Data pipeline for processing and indexing nursing policy documents using AWS Step Functions and Lambda.

### Infrastructure (`infra/`)
Terraform configurations for AWS deployment

## Quick Start

1. **Frontend**: Navigate to `chatbot-frontend/` and follow the React setup instructions
2. **Backend**: Navigate to `fastapi/` and run the FastAPI service
3. **Ingestion**: Deploy the ingestion pipeline via Terraform in `infra/`

Each component has its own README with detailed setup instructions.
