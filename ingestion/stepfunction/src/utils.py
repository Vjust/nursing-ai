"""
Utility functions for the data ingestion pipeline
"""
import boto3
import hashlib
import json
import logging
from datetime import datetime
import os
import uuid

from typing import Dict, Any, Optional

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')
opensearch_client = boto3.client('opensearchserverless')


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
