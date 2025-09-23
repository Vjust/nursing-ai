import os
import json
import boto3
import logging
from botocore.exceptions import ClientError
from typing import Dict, List, Tuple, Optional, Any

from sftp_utils import get_ssh_client
from sftp_sync_process import SFTPToS3Syncer



logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):
    sftp_hostname_secretid = os.getenv('SFTP_HOSTNAME_SECRETID')
    sftp_private_key_secretid = os.getenv('SFTP_PRIVATE_KEY_SECRETID')
    sftp_username_secretid = os.getenv('SFTP_USERNAME_SECRETID')

    try:
        result_json  = get_ssh_client(  sftp_hostname_secretid,
                                        sftp_username_secretid,
                                        sftp_private_key_secretid)
        if result_json['statusCode'] != 200:
            logger.error(f"Failed to establish SSH connection: {result_json['body']}")
            return result_json
        else:
            ssh_client = result_json['ssh_client']


        sftp_client = ssh_client.open_sftp()
        remote_path = "/"
        files = sftp_client.listdir(remote_path)

        import time
        logger.info(f"Running sync")
        sync_start = time.time()
        results = sync_sftp_to_s3(sftp_client, boto3.client('s3'))
        sync_end = time.time()
        sync_duration = sync_end - sync_start
        logger.info(f"Sync results: {results}")
        logger.info(f"Sync duration: {sync_duration:.2f} seconds")

        sftp_client.close()
        ssh_client.close()

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'SFTP connection successful',
                'sync_duration_seconds': sync_duration
            })
        }

    except Exception as e:
        print(f"Error during SFTP operation: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Failed to perform SFTP operations'})
        }


def sync_sftp_to_s3(sftp_client, s3_client) -> Dict[str, Any]:

    try:

        input_bucket_name = os.getenv('S3_BUCKET_NAME')
        input_bucket_prefix = os.getenv('S3_BUCKET_PREFIX', '/')
        sftp_folder_name = os.getenv('SFTP_FOLDER_NAME', 'manuals/')
        sftp_private_key_secretid = os.getenv('SFTP_PRIVATE_KEY_SECRETID')        # Create syncer and run sync
        syncer = SFTPToS3Syncer(
            sftp_client=sftp_client,
            s3_client=s3_client,
            s3_bucket=input_bucket_name,
            s3_prefix=input_bucket_prefix
        )

        logger.info(f"Starting sync: {sftp_folder_name} -> s3://{input_bucket_name}/{input_bucket_prefix}")
        results = syncer.sync_directory(
            sftp_path=sftp_folder_name
        )

        logger.info(f"Sync completed: {results}")

        return results

    finally:
        if 'sftp_client' in locals():
            sftp_client.close()
        if 'ssh_client' in locals():
            ssh_client.close()
