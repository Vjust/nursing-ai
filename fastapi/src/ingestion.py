import logging
import os
from datetime import datetime

import boto3
from client_connection import ClientConnection
from duplicate_pdfs import PDFDuplicateChecker
from process_pdf import PDFProcessor


class IngestionService:
    def __init__(self, bucket_name, download_path="./temp_pdfs"):
        self.bucket_name = bucket_name
        self.download_path = download_path
        # Initialize Weaviate client connection
        self.connection = ClientConnection()
        self.client = self.connection.get_client()
        # Create collection if it doesn't exist
        self.connection.create_collection()

    def download_pdfs_from_s3(self):
        print(f"Recd bucket: {self.bucket_name}, download path: {self.download_path}")
        if not self.bucket_name:
            logging.error("Bucket name is required.")
            return
        s3 = boto3.client("s3")
        try:
            response = s3.list_objects_v2(Bucket=self.bucket_name)
            if "Contents" not in response:
                logging.info(f"No files found in bucket {self.bucket_name}.")
                return
            for obj in response.get("Contents", []):
                if obj["Key"].lower().endswith(".pdf"):
                    s3.download_file(
                        self.bucket_name,
                        obj["Key"],
                        os.path.join(self.download_path, obj["Key"]),
                    )
                    logging.info(f"Downloaded {obj['Key']} to {self.download_path}.")
            logging.info(
                f"Files downloaded from {self.bucket_name} to {self.download_path}."
            )
            # After downloading, check for duplicates
            if os.path.exists(self.download_path):
                logging.info(f"Checking for duplicate PDFs in {self.download_path}.")
                checker = PDFDuplicateChecker()
                checker.check_and_delete_duplicates()
            else:
                logging.error(f"Download path {self.download_path} does not exist.")
        except Exception as e:
            logging.error(f"An error occurred: {e}")

    def ingest_text_to_weaviate(self, pdf_text, pdf_file):
        # shorten the source name.# Get the file name only
        # source_name = pdf_file.split('/')[-1].split('.')[0]

        rag = self.connection.get_collection()
        # Insert data objects
        try:
            uuid = rag.data.insert(
                {
                    "DocText": pdf_text,
                    "Source": pdf_file,
                    "IngestionDate": datetime.now().replace(microsecond=0).isoformat()
                    + "Z",
                    "IngestedBy": "Automated Ingestion Script",
                }
            )
            logging.info(f"Data inserted with ID: {uuid}")
        except Exception as e:
            logging.error(f"Failed to insert data: {e}")

    def process_pdfs(self):
        os.makedirs(self.download_path, exist_ok=True)
        self.download_pdfs_from_s3()
        logging.info("Download PDFs complete.")
        # Process each PDF file
        for pdf_file in os.listdir(self.download_path):
            if pdf_file.endswith(".pdf"):
                pdf_path = os.path.join(self.download_path, pdf_file)
                processor = PDFProcessor(pdf_path)
                chunks = processor.extract_text()
                if not chunks:
                    logging.warning(
                        f"No text extracted from {pdf_file}. Skipping ingestion."
                    )
                    continue
                for each_chunk in chunks:
                    #
                    self.ingest_text_to_weaviate(each_chunk, pdf_file)
                logging.info(f"Completed ingestion from: {pdf_file}")
        # Clean up the temporary directory
        for pdf_file in os.listdir(self.download_path):
            os.remove(os.path.join(self.download_path, pdf_file))
        os.rmdir(self.download_path)
        logging.info(f"Temporary directory {self.download_path} removed")
        # fetch the records ingested to verify
        try:
            rag = self.client.collections.get("rag_docs")
            records = rag.aggregate.over_all(total_count=True)
            total_records = records.total_count
            logging.info(
                f"Total number of records in rag_docs collection: {total_records}"
            )
        except Exception as e:
            logging.error(f"Failed to fetch total number of ingested records: {e}")
        # Close the client connection after all chunks are processed
        self.client.close()


if __name__ == "__main__":
    ingestion_service = IngestionService(bucket_name="grady-sample-docs")
    ingestion_service.process_pdfs()
