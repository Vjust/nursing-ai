import logging
import os

import boto3
import uvicorn
from botocore.config import Config
from get_rag import RAGCollection
from ingestion import IngestionService

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class WeaviateAPI:
    def __init__(self):
        self.app = FastAPI(title="Weaviate RAG API", version="1.0.0")
        self.origins = ["http://localhost:3000"]
        self.setup_cors()
        self.setup_routes()
        self.setup_events()

    def setup_events(self):
        @self.app.on_event("startup")
        async def startup_event():
            logging.info("WeaviateAPI starting up...")

        @self.app.on_event("shutdown")
        async def shutdown_event():
            logging.info("WeaviateAPI shutting down...")

    def setup_cors(self):
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=self.origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    def myfunc_get_s3_url(self, bucket_name, file_name):
        """
        Generates a pre-signed URL for an S3 object and returns it.

        Args:
            bucket_name (str): The name of the S3 bucket.
            file_name (str): The name of the file in the S3 bucket.

        Returns:
            dict: A dictionary containing the pre-signed URL.
        """
        # Configure your S3 bucket details
        AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

        # Configure the boto3 client with retry settings
        config = Config(
            retries={"max_attempts": 10, "mode": "standard"},
        )

        s3_client = boto3.client("s3", region_name=AWS_REGION, config=config)

        try:
            # Generate a pre-signed URL
            presigned_url = s3_client.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket_name, "Key": file_name},
                ExpiresIn=3600,  # URL expires in 1 hour
            )
            return {"url": presigned_url}

        except Exception as e:
            logging.error(f"Error generating pre-signed URL: {e}")
            raise HTTPException(
                status_code=500, detail=f"Error generating pre-signed URL: {e}"
            )

    def setup_routes(self):
        @self.app.get("/health")
        async def health_check():
            logging.info("Health check endpoint was called")
            return {"status": "ok"}

        @self.app.post("/ingestion")
        async def ingestion(request: Request):
            try:
                data = await request.json()
                bucket_name = data.get("bucketName")
                download_path = data.get("downloadPath", "./pdfs")
                if not bucket_name:
                    bucket_name = os.getenv("DEFAULT_BUCKET_NAME", "grady-sample-docs")
                    logging.info(f"Using default bucket name: {bucket_name}")

                if not download_path:
                    download_path = "./temp_pdfs"
                    logging.info(f"Using default download path: {download_path}")

                ingestion_service = IngestionService(
                    bucket_name=bucket_name, download_path=download_path
                )
                ingestion_service.process_pdfs()
                logging.info("S3 bucket ingestion process completed successfully")
                return {"message": "Process completed successfully"}
            except Exception as e:
                logging.error(f"Error in ingestion endpoint: {e}")
                raise HTTPException(
                    status_code=500, detail=f"Error during ingestion: {str(e)}"
                )

        @self.app.get("/get_rag")
        async def get_rag(request: Request):
            query = request.query_params.get("prompt")
            if not query:
                logging.error("Query is missing in the request")
                raise HTTPException(status_code=400, detail="Query is required")

            query_rag = None
            try:
                # Initialize the Weaviate client
                query_rag = RAGCollection()
                response = await query_rag.get_rag_data(prompt=query)
                if not response:
                    logging.error("No data found in the collection")
                    raise HTTPException(
                        status_code=404, detail="No data found in the collection"
                    )
                logging.info("Query executed successfully with response")
                return response
            except HTTPException:
                # Re-raise HTTP exceptions as they are already properly formatted
                raise
            except Exception as e:
                logging.error(f"Error in get_rag endpoint: {e}")
                raise HTTPException(
                    status_code=500, detail=f"Internal server error: {str(e)}"
                )
            finally:
                # Ensure RAGCollection is properly closed
                if query_rag:
                    query_rag.close()

        @self.app.get("/view-pdf/{bucket_name}/{file_name}")
        async def view_pdf(bucket_name: str, file_name: str):
            """
            Generates a pre-signed URL for an S3 object and returns it.

            Args:
                bucket_name (str): The name of the S3 bucket.
                file_name (str): The name of the file in the S3 bucket.

            Returns:
                dict: A dictionary containing the pre-signed URL.
            """
            # Validate inputs
            if not bucket_name or not bucket_name.strip():
                raise HTTPException(status_code=400, detail="Bucket name is required")

            if not file_name or not file_name.strip():
                raise HTTPException(status_code=400, detail="File name is required")

            # Configure your S3 bucket details
            AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

            # Configure the boto3 client with retry settings
            config = Config(
                retries={"max_attempts": 10, "mode": "standard"},
            )

            s3_client = boto3.client("s3", region_name=AWS_REGION, config=config)

            try:
                # Generate a pre-signed URL for the actual file
                presigned_url = s3_client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": bucket_name, "Key": file_name},
                    ExpiresIn=3600,  # URL expires in 1 hour
                )
                return {"url": presigned_url}

            except Exception as e:
                logging.error(
                    f"Error generating pre-signed URL {bucket_name}/{file_name}: {e}"
                )
                raise HTTPException(
                    status_code=500, detail=f"Error generating pre-signed URL: {e}"
                )

    def run(self):
        uvicorn.run(self.app, host="0.0.0.0", port=8000)

    def shutdown(self):
        """Cleanup resources on shutdown"""
        logging.info("Shutting down WeaviateAPI...")


# Expose the app instance at the module level
api_instance = WeaviateAPI()
app = api_instance.app

if __name__ == "__main__":
    api_instance.run()
