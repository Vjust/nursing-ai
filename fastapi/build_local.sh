# Stop and remove any existing container named test-local-fapi
docker container stop test-local-fapi || true
docker container rm test-local-fapi || true

# Kill any process using port 8000
PID=$(lsof -ti:8000)
if [ -n "$PID" ]; then
  kill -9 $PID
fi

# Remove all unused networks
docker network prune -f

cp requirements.txt docker/
docker build -f docker/Dockerfile -t test-local-fapi .
docker run --name test-local-fapi -p 8000:8000 -t test-local-fapi
