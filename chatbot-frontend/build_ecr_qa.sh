TAG=$(date +%Y%m%d-%H%M%S)

echo "Logging in to AWS ECR..."
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 062025572888.dkr.ecr.us-east-1.amazonaws.com

cp package.json docker/
cp package-lock.json docker/

echo "Building Docker image for linux/amd64..."
docker buildx build --platform linux/amd64 -f docker/Dockerfile -t nursing-ai-qa/front-end . --load

# docker tag nursing-ai-dev/front-end:latest 062025572888.dkr.ecr.us-east-1.amazonaws.com/nursing-ai-dev/front-end:${TAG}
docker tag nursing-ai-qa/front-end:latest 062025572888.dkr.ecr.us-east-1.amazonaws.com/nurse-ai-qa/front-end:${TAG}
docker tag nursing-ai-qa/front-end:latest 062025572888.dkr.ecr.us-east-1.amazonaws.com/nurse-ai-qa/front-end:latest

docker push 062025572888.dkr.ecr.us-east-1.amazonaws.com/nurse-ai-qa/front-end:${TAG}
docker push 062025572888.dkr.ecr.us-east-1.amazonaws.com/nurse-ai-qa/front-end:latest

echo "Build and push complete!"
