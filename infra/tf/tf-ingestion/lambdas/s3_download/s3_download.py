import json
from typing import Dict, Any, List
import logging
import boto3
from utils import (
    get_environment_variables,
    calculate_file_checksum,
    log_to_dynamodb,
    create_response,
)

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client("s3")


def lambda_handler(event, context):
    # Extract the S3 object key from the event
    try:

        if "input" in event:
            # Parse the JSON string in the input field
            s3_event = json.loads(event["input"])
        else:
            # Direct S3 event (if called directly, not through Step Functions)
            s3_event = event

        # Extract bucket name and object key from the S3 event
        bucket_name = s3_event["detail"]["bucket"]["name"]
        file_key = s3_event["detail"]["object"]["key"]

        logger.info(f" Input event: {file_key} in bucket {bucket_name}")

        file_data = download_and_validate_document(bucket_name, file_key)
        if file_data is None:
            logger.error(f"Validation failed for file: {file_key}")
            return {
                "statusCode": 400,
                "body": f"Validation failed for file: {file_key}",
            }

        file_info = {
            "key": file_key,
            "checksum": file_data["checksum"],
            "size": file_data["size"],
            "content_type": file_data["content_type"],
        }

        files = [file_info]

        logger.info(f"Processed file: {file_info['key']}")

        return {"files": files}
    except Exception as e:
        logger.error(f"Error processing event: {e}")
        return {"statusCode": 500, "body": str(e)}


def download_and_validate_document(bucket_name: str, file_key: str) -> Dict[str, Any]:
    """Download document file from S3 and validate it"""
    try:
        # Get object metadata
        head_response = s3_client.head_object(Bucket=bucket_name, Key=file_key)
        content_type = head_response.get("ContentType", "")
        file_size = head_response.get("ContentLength", 0)

        # Download file content
        response = s3_client.get_object(Bucket=bucket_name, Key=file_key)
        file_content = response["Body"].read()

        # Get file extension for validation
        file_extension = (
            "." + file_key.lower().split(".")[-1] if "." in file_key else ""
        )

        # Basic validation based on file type
        if file_extension == ".pdf":
            # Validate PDF header
            if not file_content.startswith(b"%PDF-"):
                logger.warning(f"File {file_key} does not have valid PDF header")
                return None
        elif file_extension in [".doc", ".docx"]:
            # Basic validation for Word documents
            if file_extension == ".docx" and not file_content.startswith(b"PK"):
                logger.warning(
                    f"File {file_key} does not appear to be a valid DOCX file"
                )
                return None
        elif file_extension in [".html", ".htm"]:
            # Basic validation for HTML files
            if b"<" not in file_content and b">" not in file_content:
                logger.warning(f"File {file_key} does not appear to be valid HTML")
                return None
        elif file_extension == ".json":
            # Basic validation for JSON files
            try:
                import json

                json.loads(file_content.decode("utf-8"))
            except:
                logger.warning(f"File {file_key} does not appear to be valid JSON")
                return None

        # Calculate checksum
        checksum = calculate_file_checksum(file_content)

        return {
            "key": file_key,
            "content": file_content,
            "checksum": checksum,
            "size": file_size,
            "content_type": content_type,
        }

    except Exception as e:
        logger.error(f"Failed to download and validate document {file_key}: {str(e)}")
        raise
