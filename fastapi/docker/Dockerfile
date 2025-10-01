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
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

# Expose port
EXPOSE 8000

# Health check
# HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
#     CMD curl -f http://localhost:8000/health || exit 1


ENV OPENSEARCH_DOMAIN_ENDPOINT="https://vpc-nursing-ai-dev-r4kuoie2ndedvnghm4hjoneppu.us-east-1.es.amazonaws.com"
ENV OPENSEARCH_INDEX_NAME="nursing-ai-index"
ENV AWS_REGION="us-east-1"
ENV CONVERSATIONS_TABLE_NAME="chatbot-conversations"
# Run the application
CMD ["python", "main.py"]
