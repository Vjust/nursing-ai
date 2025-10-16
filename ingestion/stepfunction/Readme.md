
## 🛠️ Installation & Setup

The pipeline is installed via terraform, which deploys the
required Step-Function, and Lambdas.

## Step Function definition
`step-functions-definition.json` contains the flow

### Lambdas

In the `stepfunction/src` subfolder, the following lambdas make up the stepfunction ingestion flow:

- `s3_download.py` - Handles S3 object downloads and checksum calculations
- `document_extraction.py` - Extracts text from various file types with semantic and syntactic chunking
- `duplicate_check.py` - Checks for duplicate files using checksum validation
- `dynamodb_logger.py` - Logs metadata to DynamoDB for tracking
- `opensearch_manager.py` - Admin OpenSearch (index-management, checking, etc)
- `opensearch_upload.py` - Uploads processed text chunks to OpenSearch for indexing and search


## Helper functions
- `text_chunk_embedder.py` - Creates embeddings for text chunks using AWS Bedrock models
- `utils.py` - Helper functions for the stepfunction ingestion flow

## misc-scripts
Utility scripts for testing/research purposes
