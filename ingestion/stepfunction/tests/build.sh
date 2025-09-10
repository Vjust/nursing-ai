#!/bin/bash

# Build script for AWS Step Functions Data Ingestion Pipeline

set -e

# Configuration
AWS_REGION=${AWS_REGION:-us-east-1}
AWS_ACCOUNT_ID=${AWS_ACCOUNT_ID}
ECR_REPOSITORY=${ECR_REPOSITORY:-ingestion-stepfuncs}
IMAGE_TAG=${IMAGE_TAG:-latest}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Building AWS Step Functions Data Ingestion Pipeline${NC}"

# Check if AWS CLI is installed
if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI is not installed${NC}"
    exit 1
fi

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo -e "${RED}Error: Docker is not installed${NC}"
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

# ECR repository URI
ECR_URI="${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPOSITORY}"

echo -e "${YELLOW}Building Docker image...${NC}"
docker build -t ${ECR_REPOSITORY}:${IMAGE_TAG} .

echo -e "${YELLOW}Tagging image for ECR...${NC}"
docker tag ${ECR_REPOSITORY}:${IMAGE_TAG} ${ECR_URI}:${IMAGE_TAG}

echo -e "${YELLOW}Logging into ECR...${NC}"
aws ecr get-login-password --region ${AWS_REGION} | docker login --username AWS --password-stdin ${ECR_URI}

echo -e "${YELLOW}Creating ECR repository if it doesn't exist...${NC}"
aws ecr describe-repositories --repository-names ${ECR_REPOSITORY} --region ${AWS_REGION} 2>/dev/null || \
aws ecr create-repository --repository-name ${ECR_REPOSITORY} --region ${AWS_REGION}

echo -e "${YELLOW}Pushing image to ECR...${NC}"
docker push ${ECR_URI}:${IMAGE_TAG}

echo -e "${GREEN}Build completed successfully!${NC}"
echo -e "${GREEN}Image URI: ${ECR_URI}:${IMAGE_TAG}${NC}"

# Create deployment package
echo -e "${YELLOW}Creating deployment package...${NC}"
mkdir -p deployment
cp -r src deployment/
cp requirements.txt deployment/
cp Dockerfile deployment/
cp docker-compose.yml deployment/
cp step-functions-definition.json deployment/

# Create environment file template
cat > deployment/.env.template << EOF
# AWS Configuration
AWS_REGION=${AWS_REGION}
AWS_ACCOUNT_ID=${AWS_ACCOUNT_ID}

# S3 Configuration
S3_BUCKET_NAME=your-s3-bucket-name

# OpenSearch Configuration
OPENSEARCH_ENDPOINT=https://your-opensearch-domain.region.es.amazonaws.com

# DynamoDB Configuration
DYNAMODB_TABLE_NAME=ingestion_logs

# Lambda Function Names
S3_DOWNLOAD_FUNCTION=s3-download-pdfs
DUPLICATE_CHECK_FUNCTION=duplicate-check
DOCUMENT_EXTRACTION_FUNCTION=document-extraction
OPENSEARCH_UPLOAD_FUNCTION=opensearch-upload
DYNAMODB_LOGGER_FUNCTION=dynamodb-logger

# Step Functions Configuration
STEP_FUNCTION_ARN=arn:aws:states:${AWS_REGION}:${AWS_ACCOUNT_ID}:stateMachine:DataIngestionPipeline

# ECR Configuration
ECR_REPOSITORY=${ECR_REPOSITORY}
IMAGE_TAG=${IMAGE_TAG}
ECR_URI=${ECR_URI}
EOF

echo -e "${GREEN}Deployment package created in ./deployment/${NC}"
echo -e "${YELLOW}Next steps:${NC}"
echo "1. Copy .env.template to .env and update with your values"
echo "2. Deploy using AWS CDK or Terraform"
echo "3. Or use the provided deployment scripts"
