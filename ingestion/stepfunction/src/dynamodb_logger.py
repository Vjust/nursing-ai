"""
DynamoDB Logging Lambda Function
Centralized logging service for the ingestion pipeline
"""
import json
import logging
import boto3
from datetime import datetime
from typing import Dict, Any, List, Optional
from utils import get_environment_variables, create_response

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize DynamoDB client
dynamodb = boto3.resource('dynamodb')

def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for centralized logging to DynamoDB
    
    Expected event structure:
    {
        "logs": [
            {
                "event_type": "s3_download",
                "status": "success",
                "file_key": "document1.pdf",
                "checksum": "abc123...",
                "metadata": {...},
                "error_message": null
            }
        ]
    }
    """
    try:
        env_vars = get_environment_variables()
        logs = event.get('logs', [])
        
        logger.info(f"Starting DynamoDB logging for {len(logs)} log entries")
        
        table_name = env_vars['DYNAMODB_TABLE_NAME']
        table = dynamodb.Table(table_name)
        
        # Ensure table exists
        ensure_table_exists(table_name)
        
        successful_logs = 0
        failed_logs = 0
        
        for log_entry in logs:
            try:
                # Prepare log entry with timestamp and unique ID
                formatted_log = format_log_entry(log_entry)
                
                # Write to DynamoDB
                table.put_item(Item=formatted_log)
                successful_logs += 1
                
                logger.debug(f"Logged {log_entry.get('event_type', 'unknown')} event for {log_entry.get('file_key', 'unknown')}")
                
            except Exception as e:
                failed_logs += 1
                logger.error(f"Failed to log entry: {str(e)}")
        
        logger.info(f"DynamoDB logging completed: {successful_logs} successful, {failed_logs} failed")
        
        return create_response(200, {
            'status': 'success',
            'message': f'Logged {successful_logs} entries to DynamoDB',
            'summary': {
                'total_logs': len(logs),
                'successful_logs': successful_logs,
                'failed_logs': failed_logs
            }
        })
        
    except Exception as e:
        logger.error(f"Error in DynamoDB logging handler: {str(e)}")
        return create_response(500, {
            'status': 'error',
            'message': str(e)
        })

def format_log_entry(log_entry: Dict[str, Any]) -> Dict[str, Any]:
    """Format log entry for DynamoDB storage"""
    timestamp = datetime.utcnow().isoformat()
    
    # Create unique ID for the log entry
    log_id = f"{log_entry.get('event_type', 'unknown')}_{log_entry.get('file_key', 'unknown')}_{timestamp}"
    
    formatted_entry = {
        'log_id': log_id,
        'timestamp': timestamp,
        'event_type': log_entry.get('event_type', 'unknown'),
        'status': log_entry.get('status', 'unknown'),
        'file_key': log_entry.get('file_key', ''),
        'checksum': log_entry.get('checksum', ''),
        'metadata': log_entry.get('metadata', {}),
        'error_message': log_entry.get('error_message'),
        'ttl': int((datetime.utcnow().timestamp() + (365 * 24 * 60 * 60)))  # 1 year TTL
    }
    
    return formatted_entry

def ensure_table_exists(table_name: str) -> None:
    """Ensure DynamoDB table exists with proper schema"""
    try:
        dynamodb_client = boto3.client('dynamodb')
        
        # Check if table exists
        try:
            dynamodb_client.describe_table(TableName=table_name)
            logger.info(f"DynamoDB table {table_name} already exists")
            return
        except dynamodb_client.exceptions.ResourceNotFoundException:
            pass
        
        # Create table if it doesn't exist
        table_schema = {
            'TableName': table_name,
            'KeySchema': [
                {'AttributeName': 'log_id', 'KeyType': 'HASH'}
            ],
            'AttributeDefinitions': [
                {'AttributeName': 'log_id', 'AttributeType': 'S'},
                {'AttributeName': 'timestamp', 'AttributeType': 'S'},
                {'AttributeName': 'event_type', 'AttributeType': 'S'},
                {'AttributeName': 'status', 'AttributeType': 'S'},
                {'AttributeName': 'file_key', 'AttributeType': 'S'},
                {'AttributeName': 'checksum', 'AttributeType': 'S'}
            ],
            'BillingMode': 'PAY_PER_REQUEST',
            'GlobalSecondaryIndexes': [
                {
                    'IndexName': 'timestamp-index',
                    'KeySchema': [
                        {'AttributeName': 'timestamp', 'KeyType': 'HASH'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'}
                },
                {
                    'IndexName': 'event-type-index',
                    'KeySchema': [
                        {'AttributeName': 'event_type', 'KeyType': 'HASH'},
                        {'AttributeName': 'timestamp', 'KeyType': 'RANGE'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'}
                },
                {
                    'IndexName': 'status-index',
                    'KeySchema': [
                        {'AttributeName': 'status', 'KeyType': 'HASH'},
                        {'AttributeName': 'timestamp', 'KeyType': 'RANGE'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'}
                },
                {
                    'IndexName': 'file-key-index',
                    'KeySchema': [
                        {'AttributeName': 'file_key', 'KeyType': 'HASH'},
                        {'AttributeName': 'timestamp', 'KeyType': 'RANGE'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'}
                },
                {
                    'IndexName': 'checksum-index',
                    'KeySchema': [
                        {'AttributeName': 'checksum', 'KeyType': 'HASH'}
                    ],
                    'Projection': {'ProjectionType': 'ALL'}
                }
            ],
            'TimeToLiveSpecification': {
                'AttributeName': 'ttl',
                'Enabled': True
            }
        }
        
        dynamodb_client.create_table(**table_schema)
        logger.info(f"Created DynamoDB table: {table_name}")
        
    except Exception as e:
        logger.error(f"Failed to ensure DynamoDB table exists: {str(e)}")
        raise

def query_logs_by_file(file_key: str, table_name: str) -> List[Dict[str, Any]]:
    """Query logs for a specific file"""
    try:
        table = dynamodb.Table(table_name)
        
        response = table.query(
            IndexName='file-key-index',
            KeyConditionExpression='file_key = :file_key',
            ExpressionAttributeValues={':file_key': file_key}
        )
        
        return response['Items']
        
    except Exception as e:
        logger.error(f"Failed to query logs by file: {str(e)}")
        return []

def query_logs_by_event_type(event_type: str, table_name: str, limit: int = 100) -> List[Dict[str, Any]]:
    """Query logs by event type"""
    try:
        table = dynamodb.Table(table_name)
        
        response = table.query(
            IndexName='event-type-index',
            KeyConditionExpression='event_type = :event_type',
            ExpressionAttributeValues={':event_type': event_type},
            ScanIndexForward=False,  # Most recent first
            Limit=limit
        )
        
        return response['Items']
        
    except Exception as e:
        logger.error(f"Failed to query logs by event type: {str(e)}")
        return []

def get_processing_summary(table_name: str, time_range_hours: int = 24) -> Dict[str, Any]:
    """Get processing summary for the last N hours"""
    try:
        table = dynamodb.Table(table_name)
        
        # Calculate timestamp threshold
        from datetime import timedelta
        threshold = (datetime.utcnow() - timedelta(hours=time_range_hours)).isoformat()
        
        # Scan for recent logs
        response = table.scan(
            FilterExpression='timestamp >= :threshold',
            ExpressionAttributeValues={':threshold': threshold}
        )
        
        logs = response['Items']
        
        # Calculate summary statistics
        summary = {
            'total_logs': len(logs),
            'by_event_type': {},
            'by_status': {},
            'by_file': {},
            'error_count': 0,
            'success_count': 0
        }
        
        for log in logs:
            event_type = log.get('event_type', 'unknown')
            status = log.get('status', 'unknown')
            file_key = log.get('file_key', 'unknown')
            
            # Count by event type
            summary['by_event_type'][event_type] = summary['by_event_type'].get(event_type, 0) + 1
            
            # Count by status
            summary['by_status'][status] = summary['by_status'].get(status, 0) + 1
            
            # Count by file
            summary['by_file'][file_key] = summary['by_file'].get(file_key, 0) + 1
            
            # Count errors and successes
            if status == 'error':
                summary['error_count'] += 1
            elif status == 'success':
                summary['success_count'] += 1
        
        return summary
        
    except Exception as e:
        logger.error(f"Failed to get processing summary: {str(e)}")
        return {}
