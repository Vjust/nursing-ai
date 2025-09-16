"""
Utility functions for the data ingestion pipeline
"""
import boto3
import hashlib
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import os
import uuid

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
opensearch_client = boto3.client('opensearchserverless')

def get_environment_variables() -> Dict[str, str]:
    """Get environment variables with defaults"""
    return {
        'S3_BUCKET_NAME': os.environ.get('S3_BUCKET_NAME', 'nursing-policy-input-docs'),
        'OPENSEARCH_ENDPOINT': os.environ.get('OPENSEARCH_ENDPOINT', 'https://vpc-nursing-ai-vector-search-01-tkjrpz6y4odiycwx3aqqcqm2dy.us-east-1.es.amazonaws.com'),
        'DYNAMODB_TABLE_NAME': os.environ.get('DYNAMODB_TABLE_NAME', 'nursing-policy-input-docs'),
        'AWS_REGION': os.environ.get('AWS_REGION', 'us-east-1'),
        'AWS_ACCOUNT_ID': os.environ.get('AWS_ACCOUNT_ID', '123456789012'),
        'STEP_FUNCTION_ARN': os.environ.get('STEP_FUNCTION_ARN', '')
    }

def calculate_file_checksum(file_content: bytes) -> str:
    """Calculate SHA256 checksum of file content"""
    return hashlib.sha256(file_content).hexdigest()

def log_to_dynamodb(
    table_name: str,
    event_type: str,
    status: str,
    file_key: str,
    checksum: str,
    metadata: Dict[str, Any],
    error_message: Optional[str] = None
) -> None:
    """Log events to DynamoDB table"""
    # Temporarily disable logging to avoid DynamoDB errors
    # logger.info(f"Would log {event_type} event to DynamoDB for file: {file_key}")
    # return
    try:
        table = dynamodb.Table(table_name)
                
        log_entry = {
            'ingestion_id': str(uuid.uuid4()),
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': event_type,
            'status': status,
            'file_key': file_key,
            'checksum': checksum,
            'metadata': metadata,
            'error_message': error_message,
            'ttl': int((datetime.utcnow().timestamp() + (365 * 24 * 60 * 60)))  # 1 year TTL
        }
        
        table.put_item(Item=log_entry)
        logger.info(f"Logged {event_type} event to DynamoDB for file: {file_key}")
        
    except Exception as e:
        logger.error(f"Failed to log to DynamoDB: {str(e)}")

def check_duplicate_file(table_name: str, checksum: str) -> bool:
    """Check if file with given checksum already exists and was successfully processed"""
    try:
        table = dynamodb.Table(table_name)
        
        # Only check for files that were successfully processed (not just logged)
        # Use ExpressionAttributeNames to handle reserved keywords
        response = table.scan(
            FilterExpression='checksum = :checksum AND event_type = :event_type AND #status = :status',
            ExpressionAttributeNames={
                '#status': 'status'
            },
            ExpressionAttributeValues={
                ':checksum': checksum,
                ':event_type': 'doc_extraction',
                ':status': 'success'
            }
        )
        
        return len(response['Items']) > 0
        
    except Exception as e:
        logger.error(f"Failed to check for duplicate file: {str(e)}")
        return False

def create_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Create standardized Lambda response"""
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*'
        },
        'body': json.dumps(body)
    }
