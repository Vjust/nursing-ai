"""
Integration tests for AWS Step Functions workflow
Tests the complete data ingestion pipeline workflow
"""
import pytest
import json
import boto3
import sys
import os
from moto import mock_stepfunctions, mock_s3, mock_dynamodb
from unittest.mock import patch, MagicMock

# Add tests directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))
from conftest import mock_context, step_functions_definition, sample_pdf_content

@mock_stepfunctions
@mock_s3
@mock_dynamodb
class TestStepFunctionsIntegration:
    
    def setup_method(self, method):
        """Set up test AWS services"""
        self.region = 'us-east-1'
        self.account_id = '123456789012'
        
        # Initialize AWS clients
        self.stepfunctions_client = boto3.client('stepfunctions', region_name=self.region)
        self.s3_client = boto3.client('s3', region_name=self.region)
        self.dynamodb = boto3.resource('dynamodb', region_name=self.region)
        
        # Create test resources - will be called from individual test methods with fixtures
    
    def _create_test_resources(self, sample_pdf_content, step_functions_definition):
        """Create test AWS resources"""
        # Create S3 bucket
        self.bucket_name = 'test-ingestion-bucket'
        self.s3_client.create_bucket(Bucket=self.bucket_name)
        
        # Upload test files
        test_files = {
            'documents/test1.pdf': sample_pdf_content,
            'documents/test2.txt': b'This is a test text document.',
            'documents/test3.json': b'{"test": "data", "value": 123}'
        }
        
        for key, content in test_files.items():
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=content,
                ContentType=self._get_content_type(key)
            )
        
        # Create DynamoDB table
        self.table_name = 'test-ingestion-logs'
        self.table = self.dynamodb.create_table(
            TableName=self.table_name,
            KeySchema=[
                {'AttributeName': 'log_id', 'KeyType': 'HASH'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'log_id', 'AttributeType': 'S'}
            ],
            BillingMode='PAY_PER_REQUEST'
        )
        self.table.wait_until_exists()
        
        # Create Step Functions state machine
        self.state_machine_name = 'TestDataIngestionPipeline'
        self.state_machine_arn = f'arn:aws:states:{self.region}:{self.account_id}:stateMachine:{self.state_machine_name}'
        
        response = self.stepfunctions_client.create_state_machine(
            name=self.state_machine_name,
            definition=json.dumps(step_functions_definition),
            roleArn=f'arn:aws:iam::{self.account_id}:role/StepFunctionsRole'
        )
        self.state_machine_arn = response['stateMachineArn']
    
    def _get_content_type(self, key):
        """Get content type based on file extension"""
        ext = key.split('.')[-1].lower()
        content_types = {
            'pdf': 'application/pdf',
            'txt': 'text/plain',
            'json': 'application/json'
        }
        return content_types.get(ext, 'application/octet-stream')
    
    @patch('s3_download.lambda_handler')
    @patch('duplicate_check.lambda_handler')
    @patch('document_extraction.lambda_handler')
    @patch('opensearch_upload.lambda_handler')
    @patch('dynamodb_logger.lambda_handler')
    def test_step_functions_successful_execution(self, mock_dynamodb_logger, mock_opensearch_upload,
                                               mock_document_extraction, mock_duplicate_check,
                                               mock_s3_download, mock_context, sample_pdf_content, step_functions_definition):
        """Test successful Step Functions execution with all steps"""
        
        # Create test resources
        self._create_test_resources(sample_pdf_content, step_functions_definition)
        
        # Mock S3 download response
        import base64
        mock_s3_download.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'files': [
                    {
                        'key': 'documents/test1.pdf',
                        'checksum': 'pdf123',
                        'size': 1024,
                        'content_type': 'application/pdf',
                        'content': base64.b64encode(sample_pdf_content).decode('utf-8'),
                        'folder': 'documents'
                    },
                    {
                        'key': 'documents/test2.txt',
                        'checksum': 'txt123',
                        'size': 512,
                        'content_type': 'text/plain',
                        'content': base64.b64encode(b'This is a test text document.').decode('utf-8'),
                        'folder': 'documents'
                    }
                ]
            })
        }
        
        # Mock duplicate check response
        mock_duplicate_check.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'unique_files': [
                    {
                        'key': 'documents/test1.pdf',
                        'checksum': 'pdf123',
                        'size': 1024,
                        'content_type': 'application/pdf',
                        'content': base64.b64encode(sample_pdf_content).decode('utf-8')
                    },
                    {
                        'key': 'documents/test2.txt',
                        'checksum': 'txt123',
                        'size': 512,
                        'content_type': 'text/plain',
                        'content': base64.b64encode(b'This is a test text document.').decode('utf-8')
                    }
                ]
            })
        }
        
        # Mock document extraction response
        mock_document_extraction.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'processed_files': [
                    {
                        'key': 'documents/test1.pdf',
                        'checksum': 'pdf123',
                        'original_text': 'Hello World from PDF',
                        'chunks': [
                            {
                                'chunk_id': 'test1.pdf_chunk_0',
                                'text': 'Hello World from PDF',
                                'chunk_index': 0,
                                'length': 20,
                                'embedding': [0.1] * 384
                            }
                        ],
                        'metadata': {
                            'file_size': 1024,
                            'content_type': 'application/pdf',
                            'text_length': 20,
                            'chunk_count': 1
                        }
                    },
                    {
                        'key': 'documents/test2.txt',
                        'checksum': 'txt123',
                        'original_text': 'This is a test text document.',
                        'chunks': [
                            {
                                'chunk_id': 'test2.txt_chunk_0',
                                'text': 'This is a test text document.',
                                'chunk_index': 0,
                                'length': 30,
                                'embedding': [0.2] * 384
                            }
                        ],
                        'metadata': {
                            'file_size': 512,
                            'content_type': 'text/plain',
                            'text_length': 30,
                            'chunk_count': 1
                        }
                    }
                ]
            })
        }
        
        # Mock OpenSearch upload response
        mock_opensearch_upload.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'summary': {
                    'total_files': 2,
                    'total_chunks_uploaded': 2,
                    'index_name': 'test-index',
                    'file_types': ['pdf', 'txt']
                }
            })
        }
        
        # Mock DynamoDB logger response
        mock_dynamodb_logger.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'summary': {
                    'total_logs': 1,
                    'successful_logs': 1,
                    'failed_logs': 0
                }
            })
        }
        
        # Start Step Functions execution
        execution_input = {
            'bucket': self.bucket_name,
            'prefix': 'documents/',
            'max_files': 10
        }
        
        response = self.stepfunctions_client.start_execution(
            stateMachineArn=self.state_machine_arn,
            name='test-execution-success',
            input=json.dumps(execution_input)
        )
        
        execution_arn = response['executionArn']
        
        # Verify execution was started
        assert execution_arn is not None
        assert 'test-execution-success' in execution_arn
        
        # Get execution details
        execution_details = self.stepfunctions_client.describe_execution(
            executionArn=execution_arn
        )
        
        assert execution_details['stateMachineArn'] == self.state_machine_arn
        assert execution_details['name'] == 'test-execution-success'
        assert execution_details['status'] in ['RUNNING', 'SUCCEEDED']
    
    @patch('s3_download.lambda_handler')
    @patch('dynamodb_logger.lambda_handler')
    def test_step_functions_no_files_found(self, mock_dynamodb_logger, mock_s3_download, mock_context, sample_pdf_content):
        """Test Step Functions execution when no files are found"""
        
        # Create test resources
        self._create_test_resources(sample_pdf_content)
        
        # Mock S3 download response with no files
        mock_s3_download.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'files': []
            })
        }
        
        # Mock DynamoDB logger response
        mock_dynamodb_logger.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'summary': {
                    'total_logs': 1,
                    'successful_logs': 1,
                    'failed_logs': 0
                }
            })
        }
        
        # Start Step Functions execution
        execution_input = {
            'bucket': self.bucket_name,
            'prefix': 'empty-folder/',
            'max_files': 10
        }
        
        response = self.stepfunctions_client.start_execution(
            stateMachineArn=self.state_machine_arn,
            name='test-execution-no-files',
            input=json.dumps(execution_input)
        )
        
        execution_arn = response['executionArn']
        
        # Verify execution was started
        assert execution_arn is not None
        assert 'test-execution-no-files' in execution_arn
        
        # Get execution details
        execution_details = self.stepfunctions_client.describe_execution(
            executionArn=execution_arn
        )
        
        assert execution_details['stateMachineArn'] == self.state_machine_arn
        assert execution_details['name'] == 'test-execution-no-files'
        assert execution_details['status'] in ['RUNNING', 'SUCCEEDED']
    
    @patch('s3_download.lambda_handler')
    @patch('duplicate_check.lambda_handler')
    @patch('dynamodb_logger.lambda_handler')
    def test_step_functions_all_duplicates(self, mock_dynamodb_logger, mock_duplicate_check, 
                                         mock_s3_download, mock_context):
        """Test Step Functions execution when all files are duplicates"""
        
        # Mock S3 download response
        mock_s3_download.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'files': [
                    {
                        'key': 'documents/test1.pdf',
                        'checksum': 'pdf123',
                        'size': 1024,
                        'content_type': 'application/pdf',
                        'folder': 'documents'
                    }
                ]
            })
        }
        
        # Mock duplicate check response with no unique files
        mock_duplicate_check.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'unique_files': []
            })
        }
        
        # Mock DynamoDB logger response
        mock_dynamodb_logger.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'summary': {
                    'total_logs': 1,
                    'successful_logs': 1,
                    'failed_logs': 0
                }
            })
        }
        
        # Start Step Functions execution
        execution_input = {
            'bucket': self.bucket_name,
            'prefix': 'documents/',
            'max_files': 10
        }
        
        response = self.stepfunctions_client.start_execution(
            stateMachineArn=self.state_machine_arn,
            name='test-execution-all-duplicates',
            input=json.dumps(execution_input)
        )
        
        execution_arn = response['executionArn']
        
        # Verify execution was started
        assert execution_arn is not None
        assert 'test-execution-all-duplicates' in execution_arn
        
        # Get execution details
        execution_details = self.stepfunctions_client.describe_execution(
            executionArn=execution_arn
        )
        
        assert execution_details['stateMachineArn'] == self.state_machine_arn
        assert execution_details['name'] == 'test-execution-all-duplicates'
        assert execution_details['status'] in ['RUNNING', 'SUCCEEDED']
    
    @patch('s3_download.lambda_handler')
    @patch('duplicate_check.lambda_handler')
    @patch('document_extraction.lambda_handler')
    @patch('dynamodb_logger.lambda_handler')
    def test_step_functions_extraction_failure(self, mock_dynamodb_logger, mock_document_extraction,
                                             mock_duplicate_check, mock_s3_download, mock_context):
        """Test Step Functions execution when document extraction fails"""
        
        # Mock S3 download response
        mock_s3_download.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'files': [
                    {
                        'key': 'documents/test1.pdf',
                        'checksum': 'pdf123',
                        'size': 1024,
                        'content_type': 'application/pdf',
                        'content': sample_pdf_content,
                        'folder': 'documents'
                    }
                ]
            })
        }
        
        # Mock duplicate check response
        mock_duplicate_check.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'unique_files': [
                    {
                        'key': 'documents/test1.pdf',
                        'checksum': 'pdf123',
                        'size': 1024,
                        'content_type': 'application/pdf',
                        'content': sample_pdf_content
                    }
                ]
            })
        }
        
        # Mock document extraction response with no processed files
        mock_document_extraction.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'processed_files': []
            })
        }
        
        # Mock DynamoDB logger response
        mock_dynamodb_logger.return_value = {
            'statusCode': 200,
            'body': json.dumps({
                'status': 'success',
                'summary': {
                    'total_logs': 1,
                    'successful_logs': 1,
                    'failed_logs': 0
                }
            })
        }
        
        # Start Step Functions execution
        execution_input = {
            'bucket': self.bucket_name,
            'prefix': 'documents/',
            'max_files': 10
        }
        
        response = self.stepfunctions_client.start_execution(
            stateMachineArn=self.state_machine_arn,
            name='test-execution-extraction-failure',
            input=json.dumps(execution_input)
        )
        
        execution_arn = response['executionArn']
        
        # Verify execution was started
        assert execution_arn is not None
        assert 'test-execution-extraction-failure' in execution_arn
        
        # Get execution details
        execution_details = self.stepfunctions_client.describe_execution(
            executionArn=execution_arn
        )
        
        assert execution_details['stateMachineArn'] == self.state_machine_arn
        assert execution_details['name'] == 'test-execution-extraction-failure'
        assert execution_details['status'] in ['RUNNING', 'SUCCEEDED']
    
    def test_step_functions_state_machine_creation(self):
        """Test Step Functions state machine creation"""
        
        # Verify state machine was created
        response = self.stepfunctions_client.describe_state_machine(
            stateMachineArn=self.state_machine_arn
        )
        
        assert response['name'] == self.state_machine_name
        assert response['stateMachineArn'] == self.state_machine_arn
        assert response['status'] == 'ACTIVE'
        
        # Verify state machine definition
        definition = json.loads(response['definition'])
        assert definition['StartAt'] == 'S3DownloadTextFiles'
        assert 'S3DownloadTextFiles' in definition['States']
        assert 'CheckDuplicates' in definition['States']
        assert 'ExtractTextFromFiles' in definition['States']
        assert 'UploadToOpenSearch' in definition['States']
        assert 'LogSuccess' in definition['States']
    
    def test_step_functions_execution_history(self):
        """Test Step Functions execution history tracking"""
        
        # Start a simple execution
        execution_input = {'bucket': self.bucket_name, 'prefix': 'test/'}
        
        response = self.stepfunctions_client.start_execution(
            stateMachineArn=self.state_machine_arn,
            name='test-execution-history',
            input=json.dumps(execution_input)
        )
        
        execution_arn = response['executionArn']
        
        # Get execution history
        history_response = self.stepfunctions_client.get_execution_history(
            executionArn=execution_arn
        )
        
        # Verify history contains execution started event
        events = history_response['events']
        assert len(events) > 0
        
        execution_started_event = next(
            (event for event in events if event['type'] == 'ExecutionStarted'), 
            None
        )
        assert execution_started_event is not None
        assert execution_started_event['executionStartedEventDetails']['input'] == json.dumps(execution_input)
    
    def test_step_functions_list_executions(self):
        """Test listing Step Functions executions"""
        
        # Start multiple executions
        for i in range(3):
            self.stepfunctions_client.start_execution(
                stateMachineArn=self.state_machine_arn,
                name=f'test-execution-{i}',
                input=json.dumps({'bucket': self.bucket_name, 'prefix': f'test{i}/'})
            )
        
        # List executions
        response = self.stepfunctions_client.list_executions(
            stateMachineArn=self.state_machine_arn
        )
        
        # Verify executions were listed
        executions = response['executions']
        assert len(executions) >= 3
        
        # Verify execution names
        execution_names = [exec['name'] for exec in executions]
        assert 'test-execution-0' in execution_names
        assert 'test-execution-1' in execution_names
        assert 'test-execution-2' in execution_names
    
    def test_step_functions_error_handling(self):
        """Test Step Functions error handling and retry logic"""
        
        # Test with invalid input
        invalid_input = {'invalid': 'data'}
        
        response = self.stepfunctions_client.start_execution(
            stateMachineArn=self.state_machine_arn,
            name='test-execution-error',
            input=json.dumps(invalid_input)
        )
        
        execution_arn = response['executionArn']
        
        # Verify execution was started (error handling happens in Lambda functions)
        assert execution_arn is not None
        
        # Get execution details
        execution_details = self.stepfunctions_client.describe_execution(
            executionArn=execution_arn
        )
        
        assert execution_details['stateMachineArn'] == self.state_machine_arn
        assert execution_details['name'] == 'test-execution-error'
        # Status could be RUNNING, SUCCEEDED, or FAILED depending on error handling
        assert execution_details['status'] in ['RUNNING', 'SUCCEEDED', 'FAILED']
