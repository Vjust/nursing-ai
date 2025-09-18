"""
Text Extraction Lambda Function
Extracts text from various file types with semantic and syntactic chunking
"""
from datetime import datetime
import json
import logging
from typing import Dict, Any, List
import boto3
import uuid

from utils import (
    get_environment_variables,
    log_to_dynamodb,
    create_response
)
from pypdf import PdfReader
from io import BytesIO
from text_chunk_embedder import TextChunkerEmbedder

logger = logging.getLogger()
logger.setLevel(logging.INFO)
dynamodb = boto3.resource('dynamodb')
#get the embedding table name from environment variables
env_vars = get_environment_variables()
table_name = env_vars.get('EMBEDDING_TABLE_NAME', '')
embeddings_table = dynamodb.Table(table_name)


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for PDF text extraction and chunking

    Expected event structure:
    {
        "unique_files": [
            {
                "key": "document1.pdf",
                "checksum": "abc123...",
                "size": 1024,
                "content_type": "application/pdf"
            }
        ]
    }
    """
    try:
        env_vars = get_environment_variables()

        # If event comes from duplicate_check with json.dumps
        body = event.get('body')
        # First parse: decode the outer string
        if isinstance(body, str):
            body = json.loads(body)
            # Second parse: decode the inner string if still a string
            if isinstance(body, str):
                body = json.loads(body)
        unique_files = body.get('unique_files', [])

        logger.info(f"Starting PDF text extraction for {len(unique_files)} files")

        processed_files = []

        # Initialize the processor
        processor = TextChunkerEmbedder(
            aws_region=env_vars['AWS_REGION'],
            model_id='amazon.titan-embed-text-v1',  # You can change this
            chunk_size=1000,
            chunk_overlap=200
        )

        for file_data in unique_files:
            file_key = file_data['key']
            file_content = extract_content_from_s3(file_data['key'])
            checksum = file_data['checksum']

            try:
                # Extract text from PDF
                extracted_text = extract_text_from_file(file_content, file_data['content_type'].split('/')[-1], file_key)

                if not extracted_text.strip():
                    logger.warning(f"No text extracted from {file_key} - likely image-based PDF")
                    log_to_dynamodb(
                        env_vars['DYNAMODB_TABLE_NAME'],
                        'doc_extraction',
                        'no_text',
                        file_key,
                        checksum,
                        {
                            'file_size': file_data.get('size', 0),
                            'reason': 'image_based_pdf_no_ocr',
                            'suggestion': 'Install tesseract-ocr for OCR support'
                        }
                    )
                    continue


                result_chunk_embeddings = processor.process_text(extracted_text)

                processed_file = {
                    'key': file_key,
                    'checksum': checksum,
                    'chunks': result_chunk_embeddings,
                    'metadata': {
                        'file_size': file_data.get('size', 0),
                        'content_type': file_data.get('content_type', ''),
                        'text_length': len(extracted_text),
                        'chunk_count': len(result_chunk_embeddings)
                    }
                }

                processed_files.append(processed_file)

                # Embed each chunk to DynamoDB

                for chunk in result_chunk_embeddings:
                    embed_to_dynamodb(file_key, chunk)

                logger.info(f"Stored {len(result_chunk_embeddings)} chunks for {file_key} to DynamoDB")
                # Log successful extraction
                log_to_dynamodb(
                    env_vars['DYNAMODB_TABLE_NAME'],
                    'doc_extraction',
                    'success',
                    file_key,
                    checksum,
                    {
                        'text_length': len(extracted_text),
                        'chunk_count': len(result_chunk_embeddings),
                        'file_size': file_data.get('size', 0)
                    }
                )

                logger.info(f"Successfully processed {file_key}: {len(result_chunk_embeddings)} chunks")

            except Exception as e:
                logger.error(f"Failed to extract text from {file_key}: {str(e)}")
                log_to_dynamodb(
                    env_vars['DYNAMODB_TABLE_NAME'],
                    'doc_extraction',
                    'error',
                    file_key,
                    checksum,
                    {'file_size': file_data.get('size', 0)},
                    str(e)
                )

        logger.info(f"Document extraction completed: {len(processed_files)} files processed")

        return create_response(200, {
            'status': 'success',
            'message': f'Processed {len(processed_files)} files',
            'processed_files': processed_files
        })

    except Exception as e:
        logger.error(f"Error in PDF extraction handler: {str(e)}")
        return create_response(500, {
            'status': 'error',
            'message': str(e)
        })

def extract_content_from_s3(file_key: str) -> bytes:
    """
    Fetch file content from S3 using the file key.
    Assumes environment variables S3_BUCKET_NAME is set.
    """
    env_vars = get_environment_variables()
    bucket_name = env_vars.get('S3_BUCKET_NAME')
    s3_client = boto3.client('s3')

    try:
        response = s3_client.get_object(Bucket=bucket_name, Key=file_key)
        file_content = response['Body'].read()
        return file_content
    except Exception as e:
        logger.error(f"Error fetching {file_key} from S3: {str(e)}")
        raise

def extract_text_from_pdf(file_content: bytes) -> str:
    """Extract text from PDF file content with OCR fallback"""
    try:
        text_content = []
        pdf_stream = BytesIO(file_content)
        reader = PdfReader(pdf_stream)

        for page_num, page in enumerate(reader.pages, start=1):
                page_text = page.extract_text()
                if page_text and page_text.strip():
                    text_content.append(f"Page {page_num}:\n{page_text}")
                else:
                    logger.warning(f"No text extracted from page {page_num}")
        return "\n\n".join(text_content)

    except Exception as e:
        logger.error(f"Error extracting text from PDF: {str(e)}")
        raise


def extract_text_from_doc(file_content: bytes) -> str:
    """Extract text from DOC file content (older Word format)"""
    try:
        import docx2txt
        import io

        # Create a BytesIO object from the file content
        doc_file = io.BytesIO(file_content)

        # Extract text using docx2txt
        text = docx2txt.process(doc_file)

        return text if text else ""

    except ImportError:
        logger.warning("docx2txt not installed. Install with: pip install docx2txt")
        return ""
    except Exception as e:
        logger.error(f"Error extracting text from DOC: {str(e)}")
        return ""

def extract_text_from_docx(file_content: bytes) -> str:
    """Extract text from DOCX file content"""
    try:
        from docx import Document
        import io

        # Create a BytesIO object from the file content
        docx_file = io.BytesIO(file_content)

        # Load the document
        doc = Document(docx_file)

        # Extract text from all paragraphs
        text_content = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_content.append(paragraph.text)

        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_text.append(cell.text.strip())
                if row_text:
                    text_content.append(" | ".join(row_text))

        return "\n\n".join(text_content)

    except ImportError:
        logger.warning("python-docx not installed. Install with: pip install python-docx")
        return ""
    except Exception as e:
        logger.error(f"Error extracting text from DOCX: {str(e)}")
        return ""

def extract_text_from_plain_text(file_content: bytes) -> str:
    """Extract text from plain text files"""
    try:
        return file_content.decode('utf-8')
    except UnicodeDecodeError:
        try:
            return file_content.decode('latin-1')
        except UnicodeDecodeError:
            logger.warning("Could not decode file content as text")
            return ""

def extract_text_from_structured_text(file_content: bytes, file_type: str) -> str:
    """Extract text from structured text files (JSON, XML, HTML)"""
    try:
        text = file_content.decode('utf-8')

        if file_type == 'json':
            # Validate JSON format
            json.loads(text)
        elif file_type in ['xml', 'html', 'htm']:
            # Basic validation - check for opening tags
            if '<' not in text:
                logger.warning(f"File does not appear to be valid {file_type}")
                return ""

        return text
    except Exception as e:
        logger.error(f"Error extracting text from {file_type}: {str(e)}")
        return ""

def extract_text_from_csv(file_content: bytes) -> str:
    """Extract text from CSV files"""
    try:
        text = file_content.decode('utf-8')
        # Basic CSV validation - check for common delimiters
        if ',' not in text and '\t' not in text:
            logger.warning("File does not appear to be valid CSV")
            return ""
        return text
    except Exception as e:
        logger.error(f"Error extracting text from CSV: {str(e)}")
        return ""

def extract_text_from_file(file_content: bytes, file_type: str, file_key: str) -> str:
    """Extract text from various file types"""
    try:
        if file_type == 'pdf':
            return extract_text_from_pdf(file_content)
        elif file_type == 'docx':
            return extract_text_from_docx(file_content)
        elif file_type == 'doc':
            return extract_text_from_doc(file_content)
        elif file_type in ['txt', 'md', 'log', 'py', 'js', 'java', 'cpp', 'c', 'h', 'sql', 'yaml', 'yml', 'ini', 'cfg', 'conf']:
            return extract_text_from_plain_text(file_content)
        elif file_type in ['json', 'xml', 'html', 'htm']:
            return extract_text_from_structured_text(file_content, file_type)
        elif file_type == 'csv':
            return extract_text_from_csv(file_content)
        else:
            # Try to extract as plain text
            return extract_text_from_plain_text(file_content)

    except Exception as e:
        logger.error(f"Error extracting text from {file_key}: {str(e)}")
        return ""

# a temporary store
def embed_to_dynamodb(file_key, chunk: Dict[str, Any]) -> None:
    """Store text chunk embeddings to DynamoDB table"""
    try:
        item = {
            'embedding_id': str(uuid.uuid4()),
            'chunk_id': chunk['chunk_id'],
            'file_key': file_key,
            'text_chunk': chunk['text'],
            'embedding': json.dumps(chunk['embedding']),
            'timestamp': datetime.now().isoformat()
        }
        embeddings_table.put_item(Item=item)

    except Exception as e:
        logger.error(f"Failed to store embedding to DynamoDB: {str(e)}")
