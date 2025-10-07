"""
Utility functions for the data ingestion pipeline
"""

import os
import json
import hashlib
from datetime import datetime
import uuid
import re
import boto3
import logging

from typing import Dict, Any, Optional

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
s3_client = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
opensearch_client = boto3.client("opensearchserverless")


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
    error_message: Optional[str] = None,
) -> None:
    """Log events to DynamoDB table"""
    # Temporarily disable logging to avoid DynamoDB errors
    # logger.info(f"Would log {event_type} event to DynamoDB for file: {file_key}")
    # return
    try:
        table = dynamodb.Table(table_name)

        log_entry = {
            "ingestion_id": str(uuid.uuid4()),
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "status": status,
            "file_name": file_key,
            "file_key": file_key,
            "checksum": checksum,
            "metadata": metadata,
            "error_message": error_message,
            "ttl": int(
                (datetime.utcnow().timestamp() + (365 * 24 * 60 * 60))
            ),  # 1 year TTL
        }

        table.put_item(Item=log_entry)
        logger.info(f"Logged {event_type} event to DynamoDB for file: {file_key}")

    except Exception as e:
        logger.error(f"Failed to log to DynamoDB: {str(e)}")


def create_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Create standardized Lambda response"""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }


def parse_filename(filepath: str) -> Dict[str, Any]:
    """
    Parse filename to extract base filename, document-id, and version number.

    Expected format: "path/to/Base Filename.document_id.version_no.pdf"
    Example: "test-02/test-02/Procedure – Proper Placement o.17240.29600.pdf"

    Args:
        filepath (str): Full filepath including nested directories

    Returns:
        Dict containing:
        - base_filename: The main part of the filename (without document-id, version, and extension)
        - document_id: The first number before the extension
        - version_no: The second number before the extension
        - extension: File extension (.pdf, .docx, etc.)
    """

    # Extract just the filename from the full path
    filename = os.path.basename(filepath)

    # Match pattern: filename.document_id.version_no.extension
    # The pattern looks for two numbers separated by dots at the end before the extension
    pattern = r"^(.+?)\.(\d+)\.(\d+)\.([^.]+)$"
    match = re.match(pattern, filename)

    if not match:
        raise ValueError(
            f"Filename '{filename}' does not match expected format: 'basename.document_id.version_no.extension'"
        )

    base_filename, document_id, version_no, extension = match.groups()

    return {
        "base_filename": base_filename,
        "document_id": int(document_id),
        "version_no": int(version_no),
        "extension": extension,
    }
