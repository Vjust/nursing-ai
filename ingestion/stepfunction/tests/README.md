
## 🛠️ Installation & Setup

### 1. Configure Environment Variables

Create a `.env` file with your AWS configuration:

```bash
# AWS Configuration
AWS_REGION=us-east-1
AWS_ACCOUNT_ID=123456789012

# S3 Configuration
S3_BUCKET_NAME=your-pdf-bucket

# OpenSearch Configuration
OPENSEARCH_ENDPOINT=https://your-opensearch-domain.region.es.amazonaws.com

# DynamoDB Configuration
DYNAMODB_TABLE_NAME=ingestion_logs
```

### 2. Build and Deploy

```bash
# Make scripts executable
chmod +x build.sh deploy.sh

# Build Docker image and push to ECR
./build.sh

# Deploy infrastructure
./deploy.sh
```

## �� Usage

### Triggering the Pipeline

```bash
aws stepfunctions start-execution \
  --state-machine-arn arn:aws:states:us-east-1:123456789012:stateMachine:DataIngestionPipeline \
  --input '{
    "bucket": "your-pdf-bucket",
    "prefix": "documents/",
    "max_files": 10
  }'
```

## �� Data Flow

1. **S3 Download**: Lists and downloads PDF files, calculates checksums
2. **Duplicate Detection**: Checks DynamoDB for existing checksums
3. **PDF Extraction**: Extracts text, performs semantic analysis, creates chunks
4. **OpenSearch Upload**: Uploads chunks with embeddings to searchable index
5. **Logging**: Records all events with metadata to DynamoDB

## �� Configuration

### Lambda Function Settings
- **Memory**: 1024 MB
- **Timeout**: 15 minutes
- **Runtime**: Python 3.11

### OpenSearch Index
- Dense vector embeddings (384 dimensions)
- Full-text search capabilities
- Entity extraction and noun phrase indexing

### DynamoDB Logs
- TTL: 1 year
- Multiple GSI for querying by timestamp, event type, status, file key, and checksum

## 🐳 Docker Support

```bash
# Local development
docker-compose up --build

# Production deployment
./build.sh  # Builds and pushes to ECR
```

## 📈 Monitoring

- CloudWatch logs for each Lambda function
- DynamoDB logs for comprehensive audit trail
- Step Functions execution history
- OpenSearch index statistics

## �� Security

Required IAM permissions:
- S3: `s3:GetObject`, `s3:ListBucket`
- DynamoDB: `dynamodb:PutItem`, `dynamodb:Query`, `dynamodb:Scan`
- OpenSearch: `es:ESHttpPost`, `es:ESHttpPut`, `es:ESHttpGet`
- Step Functions: `states:StartExecution`, `states:DescribeExecution`

## �� Testing

```bash
# Test individual functions
python -m pytest tests/

# Test full pipeline
python test_pipeline.py --bucket test-bucket --max-files 1
```

## �� API Reference

### Step Functions Input
```json
{
  "bucket": "your-bucket",
  "prefix": "documents/",
  "max_files": 10
}
```

### Lambda Function Outputs
Each function returns structured JSON with status, message, and relevant data.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License

## 🆘 Support

For issues:
1. Check CloudWatch logs
2. Review DynamoDB logs
3. Check troubleshooting section
4. Open GitHub issue

---

**Note**: Test thoroughly in your environment before processing sensitive data.
This comprehensive integration test suite covers:
S3 Download: Tests PDF file discovery and download
Duplicate Detection: Tests checksum-based duplicate detection
PDF Extraction: Tests text extraction and chunking
OpenSearch Upload: Tests chunk upload to search index
DynamoDB Logging: Tests comprehensive logging
Full Pipeline: Tests end-to-end workflow
Error Handling: Tests various failure scenarios
Manual Testing: Provides tools for real AWS testing
The tests use moto for mocking AWS services and provide both unit and integration test coverage.
