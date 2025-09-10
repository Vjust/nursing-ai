"""
Unit tests for Step Functions functionality
"""
import pytest
import json
import sys
import os
from unittest.mock import patch, MagicMock

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

class TestStepFunctionsUnit:
    
    def test_step_functions_arn_construction(self):
        """Test Step Functions ARN construction"""
        from lambda_function import trigger_step_functions_workflow
        
        # Mock environment variables
        with patch.dict('os.environ', {
            'AWS_REGION': 'us-east-1',
            'AWS_ACCOUNT_ID': '123456789012'
        }):
            # Mock Step Functions client
            with patch('lambda_function.stepfunctions_client') as mock_client:
                mock_client.start_execution.return_value = {
                    'executionArn': 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test'
                }
                
                # Mock context
                context = MagicMock()
                context.aws_request_id = 'test-request-id'
                
                # Test event
                event = {
                    'bucket': 'test-bucket',
                    'prefix': 'test-prefix/',
                    'max_files': 10
                }
                
                # Call function
                env_vars = {'AWS_REGION': 'us-east-1', 'AWS_ACCOUNT_ID': '123456789012', 'S3_BUCKET_NAME': 'test-bucket'}
                result = trigger_step_functions_workflow(event, env_vars, context)
                
                # Verify ARN construction
                call_args = mock_client.start_execution.call_args
                state_machine_arn = call_args.kwargs['stateMachineArn']
                
                expected_arn = 'arn:aws:states:us-east-1:123456789012:stateMachine:DataIngestionPipeline'
                assert state_machine_arn == expected_arn
    
    def test_step_functions_input_parameters(self):
        """Test Step Functions input parameter construction"""
        from lambda_function import trigger_step_functions_workflow
        
        # Mock Step Functions client
        with patch('lambda_function.stepfunctions_client') as mock_client:
            mock_client.start_execution.return_value = {
                'executionArn': 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test'
            }
            
            # Mock context
            context = MagicMock()
            context.aws_request_id = 'test-request-id'
            
            # Test event with all parameters
            event = {
                'bucket': 'my-bucket',
                'prefix': 'documents/2024/',
                'max_files': 25
            }
            
            # Call function
            env_vars = {'AWS_REGION': 'us-east-1', 'AWS_ACCOUNT_ID': '123456789012', 'S3_BUCKET_NAME': 'my-bucket'}
            result = trigger_step_functions_workflow(event, env_vars, context)
            
            # Verify input parameters
            call_args = mock_client.start_execution.call_args
            input_data = json.loads(call_args.kwargs['input'])
            
            assert input_data['bucket'] == 'my-bucket'
            assert input_data['prefix'] == 'documents/2024/'
            assert input_data['max_files'] == 25
    
    def test_step_functions_execution_naming(self):
        """Test Step Functions execution naming"""
        from lambda_function import trigger_step_functions_workflow
        
        # Mock Step Functions client
        with patch('lambda_function.stepfunctions_client') as mock_client:
            mock_client.start_execution.return_value = {
                'executionArn': 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test'
            }
            
            # Mock context
            context = MagicMock()
            context.aws_request_id = 'unique-request-id-123'
            
            # Test event
            event = {
                'bucket': 'test-bucket',
                'max_files': 5
            }
            
            # Call function
            env_vars = {'AWS_REGION': 'us-east-1', 'AWS_ACCOUNT_ID': '123456789012', 'S3_BUCKET_NAME': 'test-bucket'}
            result = trigger_step_functions_workflow(event, env_vars, context)
            
            # Verify execution name
            call_args = mock_client.start_execution.call_args
            execution_name = call_args.kwargs['name']
            
            assert execution_name == 'ingestion-unique-request-id-123'
    
    def test_get_execution_status_success(self):
        """Test getting execution status for successful execution"""
        from lambda_function import get_execution_status
        
        # Mock Step Functions client
        with patch('lambda_function.stepfunctions_client') as mock_client:
            from datetime import datetime
            mock_client.describe_execution.return_value = {
                'status': 'SUCCEEDED',
                'startDate': datetime(2024, 1, 1, 0, 0, 0),
                'endDate': datetime(2024, 1, 1, 0, 5, 0),
                'input': '{"bucket": "test-bucket", "max_files": 10}',
                'output': '{"status": "success", "summary": {"total_files": 5}}'
            }
            
            execution_arn = 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test'
            result = get_execution_status(execution_arn)
            
            # Verify result
            assert result['status'] == 'SUCCEEDED'
            assert 'startDate' in result
            assert 'endDate' in result
            assert result['input']['bucket'] == 'test-bucket'
            assert result['output']['status'] == 'success'
    
    def test_get_execution_status_failed(self):
        """Test getting execution status for failed execution"""
        from lambda_function import get_execution_status
        
        # Mock Step Functions client
        with patch('lambda_function.stepfunctions_client') as mock_client:
            from datetime import datetime
            mock_client.describe_execution.return_value = {
                'status': 'FAILED',
                'startDate': datetime(2024, 1, 1, 0, 0, 0),
                'endDate': datetime(2024, 1, 1, 0, 5, 0),
                'input': '{"bucket": "test-bucket"}',
                'error': 'States.ALL',
                'cause': 'Lambda function failed'
            }
            
            execution_arn = 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test'
            result = get_execution_status(execution_arn)
            
            # Verify result
            assert result['status'] == 'FAILED'
            assert result['error'] == 'States.ALL'
            assert result['cause'] == 'Lambda function failed'
    
    def test_get_execution_status_exception(self):
        """Test getting execution status with exception"""
        from lambda_function import get_execution_status
        
        # Mock Step Functions client to raise exception
        with patch('lambda_function.stepfunctions_client') as mock_client:
            mock_client.describe_execution.side_effect = Exception("AWS error")
            
            execution_arn = 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test'
            result = get_execution_status(execution_arn)
            
            # Verify error result
            assert 'error' in result
            assert 'AWS error' in result['error']
    
    def test_lambda_handler_step_functions_mode(self):
        """Test lambda handler in Step Functions mode"""
        from lambda_function import lambda_handler
        
        # Mock Step Functions client
        with patch('lambda_function.stepfunctions_client') as mock_client:
            mock_client.start_execution.return_value = {
                'executionArn': 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test'
            }
            
            # Mock context
            context = MagicMock()
            context.aws_request_id = 'test-request-id'
            
            # Test event
            event = {
                'bucket': 'test-bucket',
                'trigger_step_function': True
            }
            
            response = lambda_handler(event, context)
            
            # Verify response
            assert response['statusCode'] == 200
            body = json.loads(response['body'])
            assert body['status'] == 'success'
            assert 'execution_arn' in body
    
    def test_lambda_handler_direct_mode(self):
        """Test lambda handler in direct execution mode"""
        from lambda_function import lambda_handler
        
        # Mock all the individual lambda functions
        with patch('s3_download.lambda_handler') as mock_s3, \
             patch('duplicate_check.lambda_handler') as mock_dup, \
             patch('document_extraction.lambda_handler') as mock_doc, \
             patch('opensearch_upload.lambda_handler') as mock_opensearch, \
             patch('dynamodb_logger.lambda_handler') as mock_dynamodb:
            
            # Mock responses
            mock_s3.return_value = {
                'statusCode': 200,
                'body': json.dumps({'status': 'success', 'files': []})
            }
            
            # Mock context
            context = MagicMock()
            context.aws_request_id = 'test-request-id'
            
            # Test event
            event = {
                'bucket': 'test-bucket',
                'trigger_step_function': False
            }
            
            response = lambda_handler(event, context)
            
            # Verify response
            assert response['statusCode'] == 200
            body = json.loads(response['body'])
            assert body['status'] == 'success'
            assert body['message'] == 'No PDF files found to process'
