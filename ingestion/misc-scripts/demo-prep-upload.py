import os
import boto3

# Set your local folder, S3 bucket, and S3 folder
local_folder = '/Users/anitha/Documents/temp-s3'
bucket_name = 'nursing-ai-dev-input-002'
s3_folder = 'test-01'

# Initialize S3 client
s3 = boto3.client('s3')

for root, dirs, files in os.walk(local_folder):
    for file in files:
        if file.lower().endswith('.pdf'):
            local_path = os.path.join(root, file)
            # Create S3 key by joining s3_folder and relative path
            relative_path = os.path.relpath(local_path, local_folder)
            s3_key = os.path.join(s3_folder, relative_path)
            s3.upload_file(local_path, bucket_name, s3_key)
            print(f'Uploaded {local_path} to s3://{bucket_name}/{s3_key}')
