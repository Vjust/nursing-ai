#!/bin/bash

# Deployment script for AWS Step Functions Data Ingestion Pipeline

set -e

# Configuration
AWS_REGION=${AWS_REGION:-us-east-1}
AWS_ACCOUNT_ID=${AWS_ACCOUNT_ID}
STACK_NAME=${STACK_NAME:-ingestion-stepfuncs-stack}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Deploying AWS Step Functions Data Ingestion Pipeline${NC}"

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI is not installed${NC}"
    exit 1
fi

# Check if AWS credentials are configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}Error: AWS credentials not configured${NC}"
    exit 1
fi

# Get AWS Account ID if not provided
if [ -z "$AWS_ACCOUNT_ID" ]; then
    AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
    echo -e "${YELLOW}AWS Account ID: $AWS_ACCOUNT_ID${NC}"
fi

# Load environment variables
if [ -f .env ]; then
    echo -e "${YELLOW}Loading environment variables from .env${NC}"
    export $(cat .env | grep -v '^#' | xargs)
else
    echo -e "${YELLOW}No .env file found, using default values${NC}"
fi

# Validate required environment variables
REQUIRED_VARS=("S3_BUCKET_NAME" "OPENSEARCH_ENDPOINT")
for var in "${REQUIRED_VARS[@]}"; do
    if [ -z "${!var}" ]; then
        echo -e "${RED}Error: Required environment variable $var is not set${NC}"
        exit 1
    fi
done

echo -e "${YELLOW}Creating IAM roles and policies...${NC}"

# Create IAM role for Lambda functions
LAMBDA_ROLE_NAME="ingestion-lambda-role"
aws iam create-role \
    --role-name $LAMBDA_ROLE_NAME \
    --assume-role-policy-document '{
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {
                    "Service": "lambda.amazonaws.com"
                },
                "Action": "sts:AssumeRole"
            }
        ]
    }' 2>/dev/null || echo "Role already exists"

# Attach basic execution policy
aws iam attach-role-policy \
    --role-name $LAMBDA_ROLE_NAME \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole

# Create custom policy for the pipeline
aws iam put-role-policy \
    --role-name $LAMBDA_ROLE_NAME \
    --policy-name IngestionPipelinePolicy \
    --policy-document "{
        \"Version\": \"2012-10-17\",
        \"Statement\": [
            {
                \"Effect\": \"Allow\",
                \"Action\": [
                    \"s3:GetObject\",
                    \"s3:ListBucket\"
                ],
                \"Resource\": [
                    \"arn:aws:s3:::${S3_BUCKET_NAME}\",
                    \"arn:aws:s3:::${S3_BUCKET_NAME}/*\"
                ]
            },
            {
                \"Effect\": \"Allow\",
                \"Action\": [
                    \"dynamodb:PutItem\",
                    \"dynamodb:GetItem\",
                    \"dynamodb:Query\",
                    \"dynamodb:Scan\",
                    \"dynamodb:CreateTable\",
                    \"dynamodb:DescribeTable\"
                ],
                \"Resource\": \"arn:aws:dynamodb:${AWS_REGION}:${AWS_ACCOUNT_ID}:table/${DYNAMODB_TABLE_NAME:-ingestion_logs}\"
            },
            {
                \"Effect\": \"Allow\",
                \"Action\": [
                    \"es:ESHttpPost\",
                    \"es:ESHttpPut\",
                    \"es:ESHttpGet\",
                    \"es:ESHttpDelete\"
                ],
                \"Resource\": \"${OPENSEARCH_ENDPOINT}/*\"
            },
            {
                \"Effect\": \"Allow\",
                \"Action\": [
                    \"states:StartExecution\",
                    \"states:DescribeExecution\"
                ],
                \"Resource\": \"arn:aws:states:${AWS_REGION}:${AWS_ACCOUNT_ID}:stateMachine:*\"
            }
        ]
    }"

# Get the role ARN
LAMBDA_ROLE_ARN=$(aws iam get-role --role-name $LAMBDA_ROLE_NAME --query 'Role.Arn' --output text)

echo -e "${YELLOW}Creating Lambda functions...${NC}"

# Function configurations
FUNCTIONS=(
    "s3-download-pdfs:s3_download.lambda_handler"
    "duplicate-check:duplicate_check.lambda_handler"
    "document-extraction:document_extraction.lambda_handler"
    "opensearch-upload:opensearch_upload.lambda_handler"
    "dynamodb-logger:dynamodb_logger.lambda_handler"
)

for func_config in "${FUNCTIONS[@]}"; do
    IFS=':' read -r func_name handler <<< "$func_config"
    
    echo -e "${YELLOW}Creating function: $func_name${NC}"
    
    # Create deployment package
    zip -r ${func_name}.zip src/ -x "*.pyc" "__pycache__/*"
    
    # Create or update Lambda function
    aws lambda create-function \
        --function-name $func_name \
        --runtime python3.11 \
        --role $LAMBDA_ROLE_ARN \
        --handler $handler \
        --zip-file fileb://${func_name}.zip \
        --timeout 900 \
        --memory-size 1024 \
        --environment Variables="{
            S3_BUCKET_NAME=${S3_BUCKET_NAME},
            OPENSEARCH_ENDPOINT=${OPENSEARCH_ENDPOINT},
            DYNAMODB_TABLE_NAME=${DYNAMODB_TABLE_NAME:-ingestion_logs},
            AWS_REGION=${AWS_REGION}
        }" 2>/dev/null || \
    aws lambda update-function-code \
        --function-name $func_name \
        --zip-file fileb://${func_name}.zip
    
    # Clean up zip file
    rm ${func_name}.zip
done

echo -e "${YELLOW}Creating Step Functions state machine...${NC}"

# Replace placeholders in Step Functions definition
sed "s/\${AWS::Region}/${AWS_REGION}/g; s/\${AWS::AccountId}/${AWS_ACCOUNT_ID}/g; s/\${S3DownloadFunction}/s3-download-pdfs/g; s/\${DuplicateCheckFunction}/duplicate-check/g; s/\${PDFExtractionFunction}/pdf-extraction/g; s/\${OpenSearchUploadFunction}/opensearch-upload/g; s/\${DynamoDBLoggerFunction}/dynamodb-logger/g" step-functions-definition.json > step-functions-deployment.json

# Create IAM role for Step Functions
STEPFUNCTIONS_ROLE_NAME="ingestion-stepfunctions-role"
aws iam create-role \
    --role-name $STEPFUNCTIONS_ROLE_NAME \
    --assume-role-policy-document '{
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {
                    "Service": "states.amazonaws.com"
                },
                "Action": "sts:AssumeRole"
            }
        ]
    }' 2>/dev/null || echo "Role already exists"

# Attach policy for Step Functions
aws iam attach-role-policy \
    --role-name $STEPFUNCTIONS_ROLE_NAME \
    --policy-arn arn:aws:iam::aws:policy/service-role/AWSLambdaRole

# Get Step Functions role ARN
STEPFUNCTIONS_ROLE_ARN=$(aws iam get-role --role-name $STEPFUNCTIONS_ROLE_NAME --query 'Role.Arn' --output text)

# Create state machine
aws stepfunctions create-state-machine \
    --name DataIngestionPipeline \
    --definition file://step-functions-deployment.json \
    --role-arn $STEPFUNCTIONS_ROLE_ARN 2>/dev/null || \
aws stepfunctions update-state-machine \
    --state-machine-arn "arn:aws:states:${AWS_REGION}:${AWS_ACCOUNT_ID}:stateMachine:DataIngestionPipeline" \
    --definition file://step-functions-deployment.json

# Clean up temporary file
rm step-functions-deployment.json

echo -e "${GREEN}Deployment completed successfully!${NC}"
echo -e "${YELLOW}Resources created:${NC}"
echo "- Lambda functions: ${FUNCTIONS[@]}"
echo "- Step Functions state machine: DataIngestionPipeline"
echo "- IAM roles: $LAMBDA_ROLE_NAME, $STEPFUNCTIONS_ROLE_NAME"
echo ""
echo -e "${YELLOW}To test the pipeline:${NC}"
echo "aws stepfunctions start-execution --state-machine-arn arn:aws:states:${AWS_REGION}:${AWS_ACCOUNT_ID}:stateMachine:DataIngestionPipeline --input '{\"bucket\":\"${S3_BUCKET_NAME}\",\"prefix\":\"\",\"max_files\":5}'"
