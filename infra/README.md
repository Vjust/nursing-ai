# Infrastructure

Terraform infrastructure for the Nursing Policy Assistant application. NOTE : This will be moved to the infra repo, and made part of the pipeline.

## Overview

This directory contains Terraform configurations for deploying AWS resources across different environments.

## Structure

```
tf/
├── tf-ingestion/     # DEV Document ingestion pipeline
└── tf-ingestion-qa/  # QA environment for ingestion
```

## tf-ingestion

The main ingestion infrastructure includes:

- **3-main.tf** - Primary resources (S3 buckets, Lambda functions, Step Functions)
- **5-data.tf** - Data sources and Lambda function packaging

Key components:
- S3 buckets for PDF input and processing
- Lambda functions for document processing
- Step Functions for orchestrating the ingestion workflow
- OpenSearch for document indexing and search

## Deployment

Each Terraform module can be deployed independently:

```bash
cd tf/tf-ingestion
terraform init
terraform plan
terraform apply
```

## Environments

- **tf-ingestion** - Production ingestion pipeline
- **tf-ingestion-qa** - QA environment with isolated resources
