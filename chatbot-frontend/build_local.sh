# Stop and remove any existing container named chatbot-frontend
docker stop chatbot-frontend 2>/dev/null || true
docker rm chatbot-frontend 2>/dev/null || true

# Build the Docker image
docker build -t chatbot-frontend:latest .

# Run the container in detached mode, mapping port 3000, and name it
docker run -d --name chatbot-frontend -p 3000:3000 chatbot-frontend:latest

echo "Chatbot frontend is running at http://localhost:3000"
