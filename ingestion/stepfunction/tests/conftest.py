"""
Pytest configuration and shared fixtures for integration tests
"""
import pytest
import boto3
import os
import json
from moto import mock_s3, mock_dynamodb, mock_stepfunctions
from unittest.mock import patch, MagicMock
import tempfile
import shutil

# Set test environment variables
os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'
os.environ['S3_BUCKET_NAME'] = 'test-bucket'
os.environ['OPENSEARCH_ENDPOINT'] = 'https://test-domain.us-east-1.es.amazonaws.com'
os.environ['DYNAMODB_TABLE_NAME'] = 'test-ingestion-logs'

@pytest.fixture(scope="session")
def test_region():
    return 'us-east-1'

@pytest.fixture(scope="session")
def test_bucket_name():
    return 'test-pdf-bucket'

@pytest.fixture(scope="session")
def test_table_name():
    return 'test-ingestion-logs'

@pytest.fixture(scope="session")
def test_opensearch_endpoint():
    return 'https://test-domain.us-east-1.es.amazonaws.com'

@pytest.fixture
def mock_context():
    """Mock Lambda context"""
    context = MagicMock()
    context.aws_request_id = 'test-request-id'
    context.function_name = 'test-function'
    context.memory_limit_in_mb = 1024
    context.remaining_time_in_millis = lambda: 300000
    return context

@pytest.fixture
def sample_pdf_content():
    """Sample PDF content for testing"""
    return b"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj

2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj

3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
/Contents 4 0 R
>>
endobj

4 0 obj
<<
/Length 44
>>
stream
BT
/F1 12 Tf
72 720 Td
(Hello World) Tj
ET
endstream
endobj

xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000206 00000 n 
trailer
<<
/Size 5
/Root 1 0 R
>>
startxref
300
%%EOF"""

@pytest.fixture
def sample_event():
    """Sample event for testing"""
    return {
        "bucket": "test-pdf-bucket",
        "prefix": "test-documents/",
        "max_files": 5
    }

@pytest.fixture
def sample_file_data():
    """Sample file data structure"""
    return {
        "key": "test-document.pdf",
        "content": b"sample pdf content",
        "checksum": "abc123def456",
        "size": 1024,
        "content_type": "application/pdf"
    }

@pytest.fixture
def step_functions_definition():
    """Step Functions definition for testing"""
    return {
        "Comment": "Data Ingestion Pipeline for Text File Processing with OpenSearch",
        "StartAt": "S3DownloadTextFiles",
        "States": {
            "S3DownloadTextFiles": {
                "Type": "Task",
                "Resource": "arn:aws:lambda:us-east-1:123456789012:function:S3DownloadFunction",
                "Next": "CheckDuplicates"
            },
            "CheckDuplicates": {
                "Type": "Task", 
                "Resource": "arn:aws:lambda:us-east-1:123456789012:function:DuplicateCheckFunction",
                "Next": "CheckUniqueFiles"
            },
            "CheckUniqueFiles": {
                "Type": "Choice",
                "Choices": [
                    {
                        "Variable": "$.unique_files",
                        "IsPresent": True,
                        "Next": "ExtractTextFromFiles"
                    }
                ],
                "Default": "LogNoFilesToProcess"
            },
            "ExtractTextFromFiles": {
                "Type": "Task",
                "Resource": "arn:aws:lambda:us-east-1:123456789012:function:DocumentExtractionFunction",
                "Next": "CheckExtractedFiles"
            },
            "CheckExtractedFiles": {
                "Type": "Choice",
                "Choices": [
                    {
                        "Variable": "$.processed_files",
                        "IsPresent": True,
                        "Next": "UploadToOpenSearch"
                    }
                ],
                "Default": "LogNoExtractedFiles"
            },
            "UploadToOpenSearch": {
                "Type": "Task",
                "Resource": "arn:aws:lambda:us-east-1:123456789012:function:OpenSearchUploadFunction",
                "Next": "LogSuccess"
            },
            "LogSuccess": {
                "Type": "Task",
                "Resource": "arn:aws:lambda:us-east-1:123456789012:function:DynamoDBLoggerFunction",
                "End": True
            },
            "LogNoFilesToProcess": {
                "Type": "Task",
                "Resource": "arn:aws:lambda:us-east-1:123456789012:function:DynamoDBLoggerFunction",
                "End": True
            },
            "LogNoExtractedFiles": {
                "Type": "Task",
                "Resource": "arn:aws:lambda:us-east-1:123456789012:function:DynamoDBLoggerFunction",
                "End": True
            }
        }
    }
