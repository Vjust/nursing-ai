#!/usr/bin/env python3
"""
Script to recursively upload files from local directory to S3
maintaining folder structure, excluding zip and html files.
export aws credentials in environment or use AWS config file.
"""

import os
import boto3
from pathlib import Path
import logging
from typing import Set

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class S3DirectoryUploader:
    def __init__(self, bucket_name: str, aws_profile: str = None):
        """
        Initialize S3 uploader

        Args:
            bucket_name: Target S3 bucket name
            aws_profile: AWS profile to use (optional)
        """
        self.bucket_name = bucket_name

        # Initialize S3 client
        session = boto3.Session(profile_name=aws_profile) if aws_profile else boto3.Session()
        self.s3_client = session.client('s3')

        # File extensions to exclude
        self.excluded_extensions: Set[str] = {'.zip', '.html', '.htm'}

        # Track statistics
        self.uploaded_count = 0
        self.skipped_count = 0
        self.error_count = 0

    def should_exclude_file(self, file_path: Path) -> bool:
        """
        Check if file should be excluded based on extension

        Args:
            file_path: Path to the file

        Returns:
            True if file should be excluded
        """
        return file_path.suffix.lower() in self.excluded_extensions

    def upload_file(self, local_path: Path, s3_key: str) -> bool:
        """
        Upload a single file to S3

        Args:
            local_path: Local file path
            s3_key: S3 object key (path in bucket)

        Returns:
            True if upload successful, False otherwise
        """
        try:
            logger.info(f"Uploading: {local_path} -> s3://{self.bucket_name}/{s3_key}")

            self.s3_client.upload_file(
                str(local_path),
                self.bucket_name,
                s3_key
            )

            self.uploaded_count += 1
            return True

        except Exception as e:
            logger.error(f"Failed to upload {local_path}: {str(e)}")
            self.error_count += 1
            return False

    def upload_directory(self, local_dir: str, s3_prefix: str = "") -> None:
        """
        Recursively upload directory contents to S3

        Args:
            local_dir: Local directory path to upload
            s3_prefix: S3 prefix to prepend to all keys
        """
        local_path = Path(local_dir)

        if not local_path.exists():
            logger.error(f"Directory does not exist: {local_dir}")
            return

        if not local_path.is_dir():
            logger.error(f"Path is not a directory: {local_dir}")
            return

        logger.info(f"Starting upload from: {local_dir}")
        logger.info(f"Target bucket: s3://{self.bucket_name}/{s3_prefix}")

        # Walk through all files and subdirectories
        for root, dirs, files in os.walk(local_path):
            root_path = Path(root)

            # Calculate relative path from the base directory
            relative_path = root_path.relative_to(local_path)

            # Create S3 prefix for this directory
            if str(relative_path) == '.':
                current_s3_prefix = s3_prefix
            else:
                current_s3_prefix = f"{s3_prefix}/{relative_path}".strip('/')

            # Process files in current directory
            for file_name in files:
                file_path = root_path / file_name

                # Skip excluded files
                if self.should_exclude_file(file_path):
                    logger.info(f"Skipping excluded file: {file_path}")
                    self.skipped_count += 1
                    continue

                # Create S3 key maintaining directory structure
                if current_s3_prefix:
                    s3_key = f"{current_s3_prefix}/{file_name}"
                else:
                    s3_key = file_name

                # Upload file
                self.upload_file(file_path, s3_key)

    def print_summary(self) -> None:
        """Print upload summary statistics"""
        total_processed = self.uploaded_count + self.skipped_count + self.error_count

        logger.info("=" * 50)
        logger.info("UPLOAD SUMMARY")
        logger.info("=" * 50)
        logger.info(f"Total files processed: {total_processed}")
        logger.info(f"Successfully uploaded: {self.uploaded_count}")
        logger.info(f"Skipped (excluded): {self.skipped_count}")
        logger.info(f"Errors: {self.error_count}")
        logger.info("=" * 50)


def main():
    """Main function"""
    # Configuration
    LOCAL_DIRECTORY = "/Users/anitha/Documents/temp-s3"
    BUCKET_NAME = "nursing-policy-ai-test-001"
    S3_PREFIX = "Patient_Care.129"  # Optional: prefix in S3 bucket
    AWS_PROFILE = None  # Set to your AWS profile name if needed

    # Create uploader instance
    uploader = S3DirectoryUploader(BUCKET_NAME, AWS_PROFILE)

    try:
        # Upload directory
        uploader.upload_directory(LOCAL_DIRECTORY, S3_PREFIX)

    except KeyboardInterrupt:
        logger.info("Upload interrupted by user")

    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")

    finally:
        # Print summary
        uploader.print_summary()


if __name__ == "__main__":
    main()
