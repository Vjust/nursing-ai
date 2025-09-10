"""
Main Lambda Function - Entry point for the data ingestion pipeline
This function can be used to trigger the Step Functions workflow
"""
import json
import logging
import boto3
from typing import Dict, Any
from utils import get_environment_variables, create_response

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
stepfunctions_client = boto3.client('stepfunctions')

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler that can trigger the Step Functions workflow
    
    Expected event structure:
    {
        "bucket": "my-bucket",
        "prefix": "documents/",
        "max_files": 10,
        "trigger_step_function": true
    }
    """
    try:
        env_vars = get_environment_variables()
        
        # Check if we should trigger Step Functions
        trigger_step_function = event.get('trigger_step_function', True)
        
        if trigger_step_function:
            # Trigger Step Functions workflow
            execution_arn = trigger_step_functions_workflow(event, env_vars, context)
            
            return create_response(200, {
                'status': 'success',
                'message': 'Step Functions workflow triggered',
                'execution_arn': execution_arn
            })
        else:
            # Run pipeline directly (for testing)
            return run_pipeline_directly(event, env_vars)
            
    except Exception as e:
        logger.error(f"Error in main Lambda handler: {str(e)}")
        return create_response(500, {
            'status': 'error',
            'message': str(e)
        })

def trigger_step_functions_workflow(event: Dict[str, Any], env_vars: Dict[str, str], context: Any) -> str:
    """Trigger the Step Functions workflow"""
    try:
        # Get Step Functions ARN from environment or construct it
        step_function_arn = env_vars.get('STEP_FUNCTION_ARN', 
            f"arn:aws:states:{env_vars['AWS_REGION']}:{env_vars.get('AWS_ACCOUNT_ID', '')}:stateMachine:DataIngestionPipeline")
        
        # Prepare input for Step Functions
        step_input = {
            'bucket': event.get('bucket', env_vars['S3_BUCKET_NAME']),
            'prefix': event.get('prefix', ''),
            'max_files': event.get('max_files', 10)
        }
        
        # Start execution
        response = stepfunctions_client.start_execution(
            stateMachineArn=step_function_arn,
            name=f"ingestion-{context.aws_request_id}",
            input=json.dumps(step_input)
        )
        
        execution_arn = response['executionArn']
        logger.info(f"Started Step Functions execution: {execution_arn}")
        
        return execution_arn
        
    except Exception as e:
        logger.error(f"Failed to trigger Step Functions workflow: {str(e)}")
        raise

def run_pipeline_directly(event: Dict[str, Any], env_vars: Dict[str, str]) -> Dict[str, Any]:
    """Run the pipeline directly without Step Functions (for testing)"""
    try:
        # Import the individual Lambda functions
        from s3_download import lambda_handler as s3_download_handler
        from duplicate_check import lambda_handler as duplicate_check_handler
        from document_extraction import lambda_handler as document_extraction_handler
        from opensearch_upload import lambda_handler as opensearch_upload_handler
        from dynamodb_logger import lambda_handler as dynamodb_logger_handler
        
        # Step 1: Download documents from S3 (with content for processing)
        logger.info("Step 1: Downloading Documents from S3")
        download_result = s3_download_handler({
            **event,
            'include_content': True  # Add this flag
        }, None)
        
        if download_result['statusCode'] != 200:
            return download_result
        
        download_data = json.loads(download_result['body'])
        if not download_data.get('files'):
            return create_response(200, {
                'status': 'success',
                'message': 'No files found to process'
            })
        
        # Step 2: Check for duplicates (without content)
        logger.info("Step 2: Checking for duplicates")
        duplicate_check_result = duplicate_check_handler({
            'files': [
                {
                    'key': f['key'],
                    'checksum': f['checksum'],
                    'size': f['size'],
                    'content_type': f['content_type'],
                    'folder': f.get('folder', '')
                }
                for f in download_data['files']
            ]
        }, None)
        
        if duplicate_check_result['statusCode'] != 200:
            return duplicate_check_result
        
        duplicate_data = json.loads(duplicate_check_result['body'])
        if not duplicate_data.get('unique_files'):
            return create_response(200, {
                'status': 'success',
                'message': 'No unique files to process (all duplicates)'
            })
        
        # Step 3: Extract text from Documents
        logger.info("Step 3: Extracting text from Documents")
        
        # Reconstruct unique files with content from original download
        unique_files_with_content = []
        for unique_file in duplicate_data['unique_files']:
            # Find the original file data with content
            original_file = next((f for f in download_data['files'] if f['key'] == unique_file['key']), None)
            if original_file and 'content' in original_file:
                # Decode base64 content back to bytes
                import base64
                unique_file['content'] = base64.b64decode(original_file['content'])
            unique_files_with_content.append(unique_file)
        
        extraction_result = document_extraction_handler({
            'unique_files': unique_files_with_content
        }, None)
        
        if extraction_result['statusCode'] != 200:
            return extraction_result
        
        extraction_data = json.loads(extraction_result['body'])
        if not extraction_data.get('processed_files'):
            return create_response(200, {
                'status': 'success',
                'message': 'No files were successfully processed'
            })
        
        # Step 4: Upload to OpenSearch
        logger.info("Step 4: Uploading to OpenSearch")
        upload_result = opensearch_upload_handler({
            'processed_files': extraction_data['processed_files']
        }, None)
        
        if upload_result['statusCode'] != 200:
            return upload_result
        
        upload_data = json.loads(upload_result['body'])
        
        # Step 5: Log success
        logger.info("Step 5: Logging success")
        log_result = dynamodb_logger_handler({
            'logs': [{
                'event_type': 'pipeline_completion',
                'status': 'success',
                'file_key': 'pipeline',
                'checksum': 'pipeline_success',
                'metadata': {
                    'total_files_processed': upload_data['summary']['total_files'],
                    'total_chunks_uploaded': upload_data['summary']['total_chunks_uploaded'],
                    'index_name': upload_data['summary']['index_name']
                }
            }]
        }, None)
        
        return create_response(200, {
            'status': 'success',
            'message': 'Pipeline completed successfully',
            'summary': upload_data['summary']
        })
        
    except Exception as e:
        logger.error(f"Error running pipeline directly: {str(e)}")
        return create_response(500, {
            'status': 'error',
            'message': str(e)
        })

def get_execution_status(execution_arn: str) -> Dict[str, Any]:
    """Get the status of a Step Functions execution"""
    try:
        response = stepfunctions_client.describe_execution(
            executionArn=execution_arn
        )
        
        return {
            'status': response['status'],
            'startDate': response['startDate'].isoformat(),
            'endDate': response.get('endDate', '').isoformat() if response.get('endDate') else None,
            'input': json.loads(response['input']),
            'output': json.loads(response['output']) if response.get('output') else None,
            'error': response.get('error', ''),
            'cause': response.get('cause', '')
        }
        
    except Exception as e:
        logger.error(f"Failed to get execution status: {str(e)}")
        return {'error': str(e)}
