# Bruno API Testing for Weaviate Ollama

This directory contains Bruno collection files for testing the Weaviate Ollama API endpoints.

## Setup Instructions

### 1. Install Bruno
Download and install Bruno from [https://www.usebruno.com/](https://www.usebruno.com/)

### 2. Import the Collection
1. Open Bruno
2. Click "Import Collection"
3. Select the `weaviate-ollama-api.bru` file from this directory

### 3. Set Environment
1. In Bruno, select the "local" environment
2. This will use the variables defined in `environments/local.bru`

## API Endpoints

### Health Check
- **Method**: GET
- **URL**: `{{base_url}}/health`
- **Purpose**: Verify the API is running

### Text Generation with RAG
- **Method**: GET
- **URL**: `{{base_url}}/get_rag?prompt={{query}}`
- **Purpose**: Generate text using RAG (Retrieval-Augmented Generation)

The text generation process:
1. Takes your query prompt
2. Searches the Weaviate collection for relevant documents
3. Uses the retrieved context to generate a comprehensive response
4. Returns the generated text

### PDF Ingestion
- **Method**: POST
- **URL**: `{{base_url}}/ingestion`
- **Purpose**: Ingest PDF documents from S3 into Weaviate

### View PDF
- **Method**: GET
- **URL**: `{{base_url}}/view-pdf/{{bucket_name}}/{{file_name}}`
- **Purpose**: Get a presigned URL for viewing PDF files

## Testing Text Generation

### Predefined Queries
The collection includes several predefined queries:
- **Fall Prevention**: "What are the fall prevention policies and procedures?"
- **Patient Assessment**: "How to assess and reassess pediatric patients?"
- **Emergency Procedures**: "What are the emergency department admission procedures?"
- **Peripheral Lines**: "What are the policies for pediatric peripheral lines?"
- **General Health**: "What are the general health and safety protocols?"

### Custom Queries
Use the "Generate Text - Custom Query" request to test with your own prompts:
1. Set the `custom_query` variable to your desired prompt
2. Run the request
3. Review the generated response

## Workflow

1. **Start your API server**:
   ```bash
   python api.py
   ```

2. **Ingest documents** (if needed):
   - Run the "Ingest PDFs from S3" request
   - This will download and process PDFs from your S3 bucket

3. **Test text generation**:
   - Start with the "Health Check" to verify the API is running
   - Try the predefined queries to test different topics
   - Use custom queries for specific testing needs

## Environment Variables

The `local.bru` environment file contains:
- `base_url`: API base URL (http://localhost:8000)
- `bucket_name`: S3 bucket name for documents
- `download_path`: Local path for downloaded PDFs
- `queries`: Predefined query examples

## Troubleshooting

1. **API not responding**: Check if your FastAPI server is running on port 8000
2. **No results**: Ensure documents have been ingested into Weaviate
3. **Connection errors**: Verify Weaviate is running and accessible
4. **Empty responses**: Check if the collection exists and contains data

## Example Usage

1. **Health Check**: Verify API is running
2. **Ingest PDFs**: Load documents into Weaviate
3. **Test Fall Prevention**: Query about fall prevention policies
4. **Custom Query**: Test with "What are the emergency protocols for pediatric patients?"

The generated responses will be based on the content of your ingested PDF documents and will provide relevant, contextual information based on your queries.
