FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install  -r requirements.txt

# Copy application code
COPY main.py .
COPY src/ ./src/

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

ENV OPENSEARCH_DOMAIN_ENDPOINT="https://vpc-nursing-ai-dev-r4kuoie2ndedvnghm4hjoneppu.us-east-1.es.amazonaws.com"
ENV OPENSEARCH_INDEX_NAME="nursing-ai-index"
ENV AWS_REGION="us-east-1"
ENV CONVERSATIONS_TABLE_NAME="nursing-ai-dev-dc3f2608-chatbot-conversations"
ENV CONFIG_TABLE_NAME="nursing-ai-dev-dc3f2608-chatbot-config"

# Run the application
CMD ["python", "main.py"]
