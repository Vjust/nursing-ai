"""
Integration tests for Step Functions workflow execution
Tests the main lambda function's ability to trigger and manage Step Functions
"""
import pytest
import json
import sys
import os
from unittest.mock import patch, MagicMock

# Add src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from lambda_function import lambda_handler

# Import conftest fixtures
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from conftest import mock_context

class TestStepFunctionsWorkflow:
    
    @patch('lambda_function.stepfunctions_client')
    def test_trigger_step_functions_success(self, mock_stepfunctions_client, mock_context):
        """Test successful Step Functions workflow triggering"""
        
        # Mock environment variables
        with patch.dict('os.environ', {
            'AWS_REGION': 'us-east-1',
            'AWS_ACCOUNT_ID': '123456789012',
            'S3_BUCKET_NAME': 'test-bucket'
        }):
            # Mock Step Functions client response
            mock_stepfunctions_client.start_execution.return_value = {
                'executionArn': 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test-execution-123'
            }
            
            # Test event
            event = {
                "bucket": "test-bucket",
                "prefix": "documents/",
                "max_files": 10,
                "trigger_step_function": True
            }
            
            response = lambda_handler(event, mock_context)
            
            # Verify response
            assert response['statusCode'] == 200
            body = json.loads(response['body'])
            assert body['status'] == 'success'
            assert body['message'] == 'Step Functions workflow triggered'
            assert 'execution_arn' in body
            assert 'test-execution-123' in body['execution_arn']
            
            # Verify Step Functions was called with correct parameters
            mock_stepfunctions_client.start_execution.assert_called_once()
            call_args = mock_stepfunctions_client.start_execution.call_args
            
            # Check state machine ARN
            assert 'stateMachineArn' in call_args.kwargs
            state_machine_arn = call_args.kwargs['stateMachineArn']
            assert state_machine_arn is not None
            # Check execution name
            assert 'name' in call_args.kwargs
            execution_name = call_args.kwargs['name']
            assert execution_name.startswith('ingestion-')
            
            # Check input
            assert 'input' in call_args.kwargs
            input_data = json.loads(call_args.kwargs['input'])
            assert input_data['bucket'] == 'test-bucket'
            assert input_data['prefix'] == 'documents/'
            assert input_data['max_files'] == 10
    
    @patch('lambda_function.stepfunctions_client')
    def test_trigger_step_functions_with_environment_variables(self, mock_stepfunctions_client, mock_context):
        """Test Step Functions triggering with environment variables"""
        
        # Mock environment variables
        with patch.dict('os.environ', {
            'S3_BUCKET_NAME': 'env-bucket',
            'AWS_REGION': 'us-west-2',
            'AWS_ACCOUNT_ID': '987654321098'
        }):
            # Mock Step Functions client response
            mock_stepfunctions_client.start_execution.return_value = {
                'executionArn': 'arn:aws:states:us-west-2:987654321098:execution:DataIngestionPipeline:test-execution-456'
            }
            
            # Test event with minimal parameters
            event = {
                "max_files": 5,
                "trigger_step_function": True
            }
            
            response = lambda_handler(event, mock_context)
            
            # Verify response
            assert response['statusCode'] == 200
            body = json.loads(response['body'])
            assert body['status'] == 'success'
            
            # Verify Step Functions was called with environment variables
            call_args = mock_stepfunctions_client.start_execution.call_args
            input_data = json.loads(call_args.kwargs['input'])
            assert input_data['bucket'] == 'env-bucket'
            assert input_data['max_files'] == 5
    
    @patch('lambda_function.stepfunctions_client')
    def test_trigger_step_functions_error_handling(self, mock_stepfunctions_client, mock_context):
        """Test Step Functions error handling"""
        
        # Mock Step Functions client to raise an exception
        mock_stepfunctions_client.start_execution.side_effect = Exception("Step Functions error")
        
        # Test event
        event = {
            "bucket": "test-bucket",
            "prefix": "documents/",
            "max_files": 10,
            "trigger_step_function": True
        }
        
        response = lambda_handler(event, mock_context)
        
        # Verify error response
        assert response['statusCode'] == 500
        body = json.loads(response['body'])
        assert body['status'] == 'error'
        assert 'Step Functions error' in body['message']
    
    @patch('lambda_function.stepfunctions_client')
    def test_get_execution_status(self, mock_stepfunctions_client, mock_context):
        """Test getting Step Functions execution status"""
        
        # Mock execution status response
        from datetime import datetime
        mock_stepfunctions_client.describe_execution.return_value = {
            'status': 'SUCCEEDED',
            'startDate': datetime(2024, 1, 1, 0, 0, 0),
            'endDate': datetime(2024, 1, 1, 0, 5, 0),
            'input': '{"bucket": "test-bucket", "prefix": "documents/", "max_files": 10}',
            'output': '{"status": "success", "summary": {"total_files": 5}}'
        }
        
        # Test getting execution status
        from lambda_function import get_execution_status
        
        execution_arn = 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test-execution-123'
        status = get_execution_status(execution_arn)
        
        # Verify status response
        assert status['status'] == 'SUCCEEDED'
        assert 'startDate' in status
        assert 'endDate' in status
        assert status['input']['bucket'] == 'test-bucket'
        assert status['output']['status'] == 'success'
        
        # Verify Step Functions was called
        mock_stepfunctions_client.describe_execution.assert_called_once_with(
            executionArn=execution_arn
        )
    
    @patch('lambda_function.stepfunctions_client')
    def test_get_execution_status_error(self, mock_stepfunctions_client, mock_context):
        """Test getting execution status with error"""
        
        # Mock execution status response with error
        from datetime import datetime
        mock_stepfunctions_client.describe_execution.return_value = {
            'status': 'FAILED',
            'startDate': datetime(2024, 1, 1, 0, 0, 0),
            'endDate': datetime(2024, 1, 1, 0, 5, 0),
            'input': '{"bucket": "test-bucket"}',
            'error': 'States.ALL',
            'cause': 'Lambda function failed'
        }
        
        # Test getting execution status
        from lambda_function import get_execution_status
        
        execution_arn = 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test-execution-123'
        status = get_execution_status(execution_arn)
        
        # Verify error status response
        assert status['status'] == 'FAILED'
        assert status['error'] == 'States.ALL'
        assert status['cause'] == 'Lambda function failed'
    
    @patch('lambda_function.stepfunctions_client')
    def test_get_execution_status_exception(self, mock_stepfunctions_client, mock_context):
        """Test getting execution status with exception"""
        
        # Mock Step Functions client to raise an exception
        mock_stepfunctions_client.describe_execution.side_effect = Exception("AWS error")
        
        # Test getting execution status
        from lambda_function import get_execution_status
        
        execution_arn = 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:test-execution-123'
        status = get_execution_status(execution_arn)
        
        # Verify error response
        assert 'error' in status
        assert 'AWS error' in status['error']
    
    def test_step_functions_workflow_parameters(self, mock_context):
        """Test Step Functions workflow parameter construction"""
        
        with patch('lambda_function.stepfunctions_client') as mock_stepfunctions_client:
            # Mock environment variables
            with patch.dict('os.environ', {
                'AWS_REGION': 'us-east-1',
                'AWS_ACCOUNT_ID': '123456789012',
                'STEP_FUNCTION_ARN': 'arn:aws:states:us-east-1:123456789012:stateMachine:CustomPipeline'
            }):
                # Mock Step Functions client response
                mock_stepfunctions_client.start_execution.return_value = {
                    'executionArn': 'arn:aws:states:us-east-1:123456789012:execution:CustomPipeline:test-execution'
                }
                
                # Test event
                event = {
                    "bucket": "custom-bucket",
                    "prefix": "custom-prefix/",
                    "max_files": 20,
                    "trigger_step_function": True
                }
                
                response = lambda_handler(event, mock_context)
                
                # Verify response
                assert response['statusCode'] == 200
                
                # Verify Step Functions was called with custom ARN
                call_args = mock_stepfunctions_client.start_execution.call_args
                assert call_args.kwargs['stateMachineArn'] == 'arn:aws:states:us-east-1:123456789012:stateMachine:CustomPipeline'
                
                # Verify input parameters
                input_data = json.loads(call_args.kwargs['input'])
                assert input_data['bucket'] == 'custom-bucket'
                assert input_data['prefix'] == 'custom-prefix/'
                assert input_data['max_files'] == 20
    
    def test_step_functions_execution_naming(self, mock_context):
        """Test Step Functions execution naming convention"""
        
        with patch('lambda_function.stepfunctions_client') as mock_stepfunctions_client:
            # Mock Step Functions client response
            mock_stepfunctions_client.start_execution.return_value = {
                'executionArn': 'arn:aws:states:us-east-1:123456789012:execution:DataIngestionPipeline:ingestion-test-request-id'
            }
            
            # Test event
            event = {
                "bucket": "test-bucket",
                "trigger_step_function": True
            }
            
            response = lambda_handler(event, mock_context)
            
            # Verify response
            assert response['statusCode'] == 200
            
            # Verify execution name format
            call_args = mock_stepfunctions_client.start_execution.call_args
            execution_name = call_args.kwargs['name']
            assert execution_name.startswith('ingestion-')
            assert 'test-request-id' in execution_name  # From mock_context.aws_request_id
