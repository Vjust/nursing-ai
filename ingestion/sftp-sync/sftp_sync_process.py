import os
import boto3
import paramiko
import hashlib
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from enum import Enum
import logging


logger = logging.getLogger()
logger.setLevel(logging.INFO)

class SyncAction(Enum):
    UPLOAD = "upload"
    UPDATE = "update"
    DELETE = "delete"
    SKIP = "skip"

@dataclass
class FileInfo:
    """Information about a file for sync comparison"""
    name: str
    size: int
    modified_time: datetime
    etag: Optional[str] = None  # For S3 files
    checksum: Optional[str] = None  # For SFTP files

class SFTPToS3Syncer:
    def __init__(self, sftp_client, s3_client, s3_bucket: str, s3_prefix: str = ""):
        self.sftp = sftp_client
        self.s3 = s3_client
        self.s3_bucket = s3_bucket
        self.s3_prefix = s3_prefix.rstrip('/') + '/' if s3_prefix else ''

    def sync_directory(self, sftp_path: str, delete_orphaned: bool = False) -> Dict[str, Any]:
        """
        Main sync algorithm - compares SFTP directory with S3 and syncs changes

        Args:
            sftp_path: Path on SFTP server to sync
            delete_orphaned: Whether to delete files in S3 that don't exist on SFTP

        Returns:
            Dictionary with counts of each action taken
        """
        logger.info(f"Starting sync: {sftp_path} -> s3://{self.s3_bucket}/{self.s3_prefix}")

        # Step 1: Get file inventories
        sftp_files = self._get_sftp_inventory(sftp_path)
        s3_files = self._get_s3_inventory()

        results = {
            'sftp_files': sftp_files,
            's3_files': s3_files,
            'uploaded': 0,
            'updated': 0,
            'deleted': 0,
            'skipped': 0
        }

        logger.info(f"Found {len(sftp_files)} files on SFTP, {len(s3_files)} files in S3")

        # Step 2: Determine sync actions needed
        # sync_plan = self._create_sync_plan(sftp_files, s3_files, delete_orphaned)

        # Step 3: Execute sync plan
        # results = self._execute_sync_plan(sync_plan, sftp_path)

        return results

    def _get_sftp_inventory(self, sftp_path: str) -> Dict[str, FileInfo]:
        """Get inventory of .zip files inside the /manuals folder on SFTP server"""
        inventory = {}
        try:
            file_list = self.sftp.listdir_attr(sftp_path)
            for file_attr in file_list:
                # Only process .zip files
                if not file_attr.filename.lower().endswith('.zip'):
                    continue
                # Include the /manuals/ folder in the name/path
                file_full_path = os.path.join(sftp_path, file_attr.filename)
                file_info = FileInfo(
                    name=file_full_path,
                    size=file_attr.st_size,
                    modified_time=datetime.fromtimestamp(file_attr.st_mtime)
                )
                inventory[file_full_path] = file_info
        except Exception as e:
            print(f"Error getting SFTP inventory: {e}")
        return inventory

    def _get_s3_inventory(self) -> Dict[str, FileInfo]:
        """Get inventory of files in S3 bucket"""
        inventory = {}

        try:
            paginator = self.s3.get_paginator('list_objects_v2')

            for page in paginator.paginate(Bucket=self.s3_bucket, Prefix=self.s3_prefix):
                if 'Contents' not in page:
                    continue

                for obj in page['Contents']:
                    # Extract filename from key
                    filename = obj['Key'].replace(self.s3_prefix, '')

                    # Skip directories and non-zip files
                    if not filename or not filename.lower().endswith('.zip'):
                        continue

                    file_info = FileInfo(
                        name=filename,
                        size=obj['Size'],
                        modified_time=obj['LastModified'].replace(tzinfo=None),
                        etag=obj['ETag'].strip('"')
                    )

                    inventory[filename] = file_info

        except Exception as e:
            print(f"Error getting S3 inventory: {e}")

        return inventory
