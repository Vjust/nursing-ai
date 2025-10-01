cp requirements.txt docker/
docker build -f docker/Dockerfile -t test-local-fapi .
docker run -p 8000:8000 -t test-local-fapi
