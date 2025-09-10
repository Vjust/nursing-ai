# Step Functions Integration Tests

This directory contains comprehensive integration tests for the AWS Step Functions workflow that orchestrates the data ingestion pipeline.

## Test Files

### 1. `test_step_functions_integration.py`
**Full Step Functions Integration Tests**
- Tests complete Step Functions workflow execution
- Uses moto to mock AWS services (Step Functions, S3, DynamoDB)
- Tests all workflow states and transitions
- Includes error handling and retry logic testing

**Key Test Cases:**
- ✅ Successful workflow execution with all steps
- ✅ No files found scenario
- ✅ All files are duplicates scenario
- ✅ Document extraction failure scenario
- ✅ State machine creation and validation
- ✅ Execution history tracking
- ✅ Error handling and retry logic

### 2. `test_step_functions_workflow.py`
**Step Functions Workflow Management Tests**
- Tests the main lambda function's Step Functions integration
- Tests workflow triggering and execution monitoring
- Tests parameter construction and ARN management

**Key Test Cases:**
- ✅ Step Functions workflow triggering
- ✅ Environment variable handling
- ✅ Error handling and exception management
- ✅ Execution status monitoring
- ✅ Parameter construction and validation
- ✅ Execution naming conventions

### 3. `test_step_functions_runner.py`
**Command-Line Test Runner**
- Interactive tool for testing Step Functions workflow
- Supports both Step Functions triggering and direct execution
- Includes execution monitoring capabilities
- Can be used for manual testing and debugging

## Running the Tests

### Using Make Commands

```bash
# Test all Step Functions functionality
make test-stepfuncs

# Test only unit tests
pytest tests/unit/test_step_functions_unit.py -v

# Test only integration tests
pytest tests/integration/test_step_functions_workflow.py -v
pytest tests/integration/test_step_functions_integration.py -v
```

### Using the Test Runner

```bash
# Test Step Functions trigger only
python tests/integration/test_step_functions_runner.py --bucket my-bucket --mode trigger

# Test direct pipeline execution only
python tests/integration/test_step_functions_runner.py --bucket my-bucket --mode direct

# Test both modes with monitoring
python tests/integration/test_step_functions_runner.py --bucket my-bucket --mode both --monitor

# Test with specific parameters
python tests/integration/test_step_functions_runner.py \
  --bucket my-bucket \
  --prefix documents/2024/ \
  --max-files 10 \
  --mode both \
  --monitor \
  --monitor-timeout 600
```

## Test Scenarios

### 1. Successful Workflow Execution
Tests the complete pipeline from S3 download to OpenSearch upload:
- Downloads files from S3
- Checks for duplicates
- Extracts text from multiple file types
- Uploads processed chunks to OpenSearch
- Logs success to DynamoDB

### 2. No Files Found
Tests workflow behavior when no files are available:
- S3 download returns empty file list
- Workflow transitions to "LogNoFilesToProcess" state
- Appropriate logging occurs

### 3. All Files Are Duplicates
Tests workflow when all downloaded files are duplicates:
- Duplicate check returns no unique files
- Workflow transitions to "LogNoFilesToProcess" state
- Appropriate logging occurs

### 4. Document Extraction Failure
Tests workflow when text extraction fails:
- Document extraction returns no processed files
- Workflow transitions to "LogNoExtractedFiles" state
- Appropriate logging occurs

### 5. Error Handling
Tests workflow error handling and retry logic:
- Lambda function failures
- Retry mechanisms
- Error logging to DynamoDB

## Mocking Strategy

The tests use comprehensive mocking to avoid external dependencies:

### AWS Services (moto)
- **Step Functions**: Complete state machine execution simulation
- **S3**: Bucket and object operations
- **DynamoDB**: Table operations and logging

### Lambda Functions
- **S3 Download**: Mocked with realistic file data
- **Duplicate Check**: Mocked with checksum validation
- **Document Extraction**: Mocked with text extraction results
- **OpenSearch Upload**: Mocked with upload success responses
- **DynamoDB Logger**: Mocked with logging success responses

### External Libraries
- **spaCy**: Mocked NLP processing
- **Sentence Transformers**: Mocked embedding generation
- **PyMuPDF**: Mocked PDF text extraction
- **python-docx**: Mocked DOCX text extraction

## Test Data

The tests use realistic test data:

### Sample Files
- **PDF**: Minimal valid PDF with "Hello World" text
- **TXT**: Plain text document
- **JSON**: Structured JSON data
- **DOCX**: Minimal DOCX document structure

### Sample Responses
- **File Metadata**: Realistic file sizes, checksums, content types
- **Processing Results**: Chunk data with embeddings and metadata
- **Logging Data**: Complete log entries with timestamps and TTL

## Environment Setup

### Required Environment Variables
```bash
export AWS_DEFAULT_REGION=us-east-1
export S3_BUCKET_NAME=test-bucket
export OPENSEARCH_ENDPOINT=https://test-domain.us-east-1.es.amazonaws.com
export DYNAMODB_TABLE_NAME=test-ingestion-logs
```

### Dependencies
All required dependencies are included in `requirements.txt`:
- `moto` for AWS service mocking
- `pytest` for test framework
- `boto3` for AWS SDK
- `unittest.mock` for function mocking

## Debugging

### Enable Debug Logging
```bash
export PYTHONPATH=$PYTHONPATH:$(pwd)/src
python -m pytest tests/integration/test_step_functions_integration.py -v -s --log-cli-level=DEBUG
```

### Test Specific Scenarios
```bash
# Test only successful execution
pytest tests/integration/test_step_functions_integration.py::TestStepFunctionsIntegration::test_step_functions_successful_execution -v

# Test only error handling
pytest tests/integration/test_step_functions_integration.py::TestStepFunctionsIntegration::test_step_functions_error_handling -v
```

### Monitor Real Executions
```bash
# Use the test runner to monitor real Step Functions executions
python tests/integration/test_step_functions_runner.py \
  --bucket your-real-bucket \
  --mode trigger \
  --monitor \
  --monitor-timeout 1800
```

## Best Practices

1. **Isolation**: Each test is isolated and doesn't depend on external state
2. **Realistic Data**: Tests use realistic file sizes, content, and metadata
3. **Error Coverage**: Tests cover both success and failure scenarios
4. **Performance**: Tests run quickly using mocks instead of real AWS services
5. **Maintainability**: Clear test structure and comprehensive documentation

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure `src` directory is in Python path
2. **Mock Failures**: Check that all external dependencies are properly mocked
3. **Timeout Issues**: Increase monitor timeout for long-running executions
4. **Permission Errors**: Ensure AWS credentials are configured for real testing

### Getting Help

- Check test output for detailed error messages
- Use `--log-cli-level=DEBUG` for verbose logging
- Review the Step Functions definition in `step-functions-definition.json`
- Check AWS CloudWatch logs for real execution issues
