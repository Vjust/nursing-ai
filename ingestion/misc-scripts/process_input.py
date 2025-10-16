"""
S3 PDF Download Lambda Function
Downloads PDF files from S3 bucket and validates file type
"""

import json
import logging
import boto3
from typing import Dict, Any, List
from utils import (
    get_environment_variables,
    calculate_file_checksum,
    log_to_dynamodb,
    create_response,
)

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client("s3")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for downloading PDF files from S3

    Expected event structure:
    {
        "bucket": "my-bucket",
        "prefix": "documents/",  # Optional: specific prefix to start from
        "max_files": 10,  # Optional: limit number of files (default: no limit)
        "scan_all_folders": true  # New: scan all folders in bucket
    }
    """
    try:
        env_vars = get_environment_variables()
        bucket_name = event.get("bucket", env_vars["S3_BUCKET_NAME"])
        prefix = event.get("prefix", "")
        max_files = event.get("max_files", None)  # No default limit
        scan_all_folders = event.get("scan_all_folders", True)

        logger.info(f"Starting S3 document download for bucket: {bucket_name}")
        logger.info(f"Scan all folders: {scan_all_folders}, prefix: {prefix}")
        logger.info(f"Max files: {max_files if max_files else 'No limit'}")

        # List document files from all folders or specific prefix
        if scan_all_folders and not prefix:
            document_files = list_document_files_from_all_folders(
                bucket_name, max_files
            )
        else:
            document_files = list_document_files(bucket_name, prefix, max_files)

        if not document_files:
            logger.info("No document files found in the bucket")
            return create_response(
                200,
                {
                    "status": "success",
                    "message": "No document files found",
                    "files": [],
                },
            )

        # Download and validate document files
        downloaded_files = []
        for file_key in document_files:
            try:
                file_data = download_and_validate_document(bucket_name, file_key)
                if file_data:
                    downloaded_files.append(file_data)

                    # Log successful download
                    log_to_dynamodb(
                        env_vars["DYNAMODB_TABLE_NAME"],
                        "s3_download",
                        "success",
                        file_key,
                        file_data["checksum"],
                        {
                            "bucket": bucket_name,
                            "file_size": file_data["size"],
                            "content_type": file_data["content_type"],
                            "folder": (
                                "/".join(file_key.split("/")[:-1])
                                if "/" in file_key
                                else "root"
                            ),
                        },
                    )

            except Exception as e:
                logger.error(f"Failed to download file {file_key}: {str(e)}")
                log_to_dynamodb(
                    env_vars["DYNAMODB_TABLE_NAME"],
                    "s3_download",
                    "error",
                    file_key,
                    "",
                    {"bucket": bucket_name},
                    str(e),
                )

        logger.info(
            f"Successfully downloaded {len(downloaded_files)} document files from {len(set('/'.join(f.split('/')[:-1]) for f in document_files if '/' in f))} folders"
        )

        # Check if content should be included
        include_content = event.get("include_content", False)

        # Prepare file data
        file_list = []
        for file_data in downloaded_files:
            file_info = {
                "key": file_data["key"],
                "checksum": file_data["checksum"],
                "size": file_data["size"],
                "content_type": file_data["content_type"],
                "folder": (
                    "/".join(file_data["key"].split("/")[:-1])
                    if "/" in file_data["key"]
                    else "root"
                ),
            }

            # Include content if requested (encode as base64 for JSON serialization)
            if include_content and "content" in file_data:
                import base64

                file_info["content"] = base64.b64encode(file_data["content"]).decode(
                    "utf-8"
                )

            file_list.append(file_info)

        return create_response(
            200,
            {
                "status": "success",
                "message": f"Downloaded {len(downloaded_files)} document files from all folders",
                "files": file_list,
                "summary": {
                    "total_files": len(downloaded_files),
                    "folders_scanned": len(
                        set(
                            "/".join(f.split("/")[:-1])
                            for f in document_files
                            if "/" in f
                        )
                    ),
                    "scan_all_folders": scan_all_folders,
                    "max_files_limit": max_files,
                },
            },
        )

    except Exception as e:
        logger.error(f"Error in S3 download handler: {str(e)}")
        return create_response(500, {"status": "error", "message": str(e)})


def list_document_files_from_all_folders(
    bucket_name: str, max_files: int = None
) -> List[str]:
    """List document files from all folders in S3 bucket"""
    try:
        document_files = []
        paginator = s3_client.get_paginator("list_objects_v2")

        # Supported document file extensions
        supported_extensions = {
            ".pdf",
            ".doc",
            ".docx",
            ".txt",
            ".rtf",
            ".html",
            ".htm",
            ".json",
            ".xml",
            ".csv",
        }

        # Use paginator to handle large buckets
        page_iterator = paginator.paginate(
            Bucket=bucket_name, PaginationConfig={"PageSize": 1000}
        )

        for page in page_iterator:
            if "Contents" not in page:
                continue

            for obj in page["Contents"]:
                key = obj["Key"]

                # Skip folders (keys ending with '/')
                if key.endswith("/"):
                    continue

                # Check if it's a supported document file
                file_extension = "." + key.lower().split(".")[-1] if "." in key else ""
                if file_extension in supported_extensions:
                    document_files.append(key)

                    # Stop if we've reached max_files (if specified)
                    if max_files and len(document_files) >= max_files:
                        logger.info(f"Reached max_files limit: {max_files}")
                        return document_files

        logger.info(f"Found {len(document_files)} document files across all folders")
        return document_files

    except Exception as e:
        logger.error(f"Failed to list objects from all folders in S3: {str(e)}")
        raise


def list_document_files(
    bucket_name: str, prefix: str, max_files: int = None
) -> List[str]:
    """List document files in S3 bucket with given prefix"""
    try:
        document_files = []
        paginator = s3_client.get_paginator("list_objects_v2")

        # Supported document file extensions
        supported_extensions = {
            ".pdf",
            ".doc",
            ".docx",
            ".txt",
            ".rtf",
            ".html",
            ".htm",
            ".json",
            ".xml",
            ".csv",
        }

        # Use paginator for better performance
        page_iterator = paginator.paginate(
            Bucket=bucket_name, Prefix=prefix, PaginationConfig={"PageSize": 1000}
        )

        for page in page_iterator:
            if "Contents" not in page:
                continue

            for obj in page["Contents"]:
                key = obj["Key"]

                # Skip folders
                if key.endswith("/"):
                    continue

                # Check if it's a supported document file
                file_extension = "." + key.lower().split(".")[-1] if "." in key else ""
                if file_extension in supported_extensions:
                    document_files.append(key)

                    # Stop if we've reached max_files (if specified)
                    if max_files and len(document_files) >= max_files:
                        logger.info(f"Reached max_files limit: {max_files}")
                        return document_files

        return document_files

    except Exception as e:
        logger.error(f"Failed to list objects in S3: {str(e)}")
        raise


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
