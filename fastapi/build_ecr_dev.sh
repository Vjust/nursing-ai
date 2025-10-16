TAG=$(date +%Y%m%d-%H%M%S)
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 062025572888.dkr.ecr.us-east-1.amazonaws.com
cp requirements.txt docker/
docker buildx build --platform linux/amd64 -f docker/Dockerfile -t nursing-ai-dev/back-end . --load
docker tag nursing-ai-dev/back-end:latest 062025572888.dkr.ecr.us-east-1.amazonaws.com/nursing-ai-dev/back-end:${TAG}
docker tag nursing-ai-dev/back-end:latest 062025572888.dkr.ecr.us-east-1.amazonaws.com/nursing-ai-dev/back-end:latest
docker push 062025572888.dkr.ecr.us-east-1.amazonaws.com/nursing-ai-dev/back-end:${TAG}
docker push 062025572888.dkr.ecr.us-east-1.amazonaws.com/nursing-ai-dev/back-end:latest
