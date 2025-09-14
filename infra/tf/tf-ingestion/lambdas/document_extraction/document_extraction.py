"""
Text Extraction Lambda Function
Extracts text from various file types with semantic and syntactic chunking
"""

import json
import logging
import io
from typing import Dict, Any, List, Tuple
import fitz  # PyMuPDF
import spacy
from sentence_transformers import SentenceTransformer
from langchain.text_splitter import RecursiveCharacterTextSplitter
from utils import get_environment_variables, log_to_dynamodb, create_response

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize models (will be loaded on first use)
nlp = None
sentence_model = None
text_splitter = None


def load_models():
    """Load NLP models for text processing"""
    global nlp, sentence_model, text_splitter

    if nlp is None:
        try:
            nlp = spacy.load("en_core_web_sm")
            logger.info("Loaded spaCy model")
        except Exception as e:
            logger.error(f"Failed to load spaCy model: {str(e)}")
            nlp = None

    if sentence_model is None:
        try:
            sentence_model = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("Loaded sentence transformer model")
        except Exception as e:
            logger.error(f"Failed to load sentence transformer: {str(e)}")
            sentence_model = None

    if text_splitter is None:
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
            separators=["\n\n", "\n", ". ", "! ", "? ", " ", ""],
        )


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for PDF text extraction and chunking

    Expected event structure:
    {
        "unique_files": [
            {
                "key": "document1.pdf",
                "checksum": "abc123...",
                "content": "...",
                "size": 1024,
                "content_type": "application/pdf"
            }
        ]
    }
    """
    try:
        env_vars = get_environment_variables()
        unique_files = event.get("unique_files", [])

        logger.info(f"Starting PDF text extraction for {len(unique_files)} files")

        # Load models
        load_models()

        processed_files = []

        for file_data in unique_files:
            file_key = file_data["key"]
            file_content = file_data["content"]
            checksum = file_data["checksum"]

            try:
                # Extract text from PDF
                extracted_text = extract_text_from_file(
                    file_content, file_data["content_type"].split("/")[-1], file_key
                )

                if not extracted_text.strip():
                    logger.warning(
                        f"No text extracted from {file_key} - likely image-based PDF"
                    )
                    log_to_dynamodb(
                        env_vars["DYNAMODB_TABLE_NAME"],
                        "doc_extraction",
                        "no_text",
                        file_key,
                        checksum,
                        {
                            "file_size": file_data.get("size", 0),
                            "reason": "image_based_pdf_no_ocr",
                            "suggestion": "Install tesseract-ocr for OCR support",
                        },
                    )
                    continue

                # Create semantic and syntactic chunks
                chunks = create_semantic_chunks(extracted_text, file_key)

                # Add metadata to chunks
                enriched_chunks = enrich_chunks_with_metadata(chunks, file_data)

                processed_file = {
                    "key": file_key,
                    "checksum": checksum,
                    "original_text": extracted_text,
                    "chunks": enriched_chunks,
                    "metadata": {
                        "file_size": file_data.get("size", 0),
                        "content_type": file_data.get("content_type", ""),
                        "text_length": len(extracted_text),
                        "chunk_count": len(enriched_chunks),
                    },
                }

                processed_files.append(processed_file)

                # Log successful extraction
                log_to_dynamodb(
                    env_vars["DYNAMODB_TABLE_NAME"],
                    "doc_extraction",
                    "success",
                    file_key,
                    checksum,
                    {
                        "text_length": len(extracted_text),
                        "chunk_count": len(enriched_chunks),
                        "file_size": file_data.get("size", 0),
                    },
                )

                logger.info(
                    f"Successfully processed {file_key}: {len(enriched_chunks)} chunks"
                )

            except Exception as e:
                logger.error(f"Failed to extract text from {file_key}: {str(e)}")
                log_to_dynamodb(
                    env_vars["DYNAMODB_TABLE_NAME"],
                    "doc_extraction",
                    "error",
                    file_key,
                    checksum,
                    {"file_size": file_data.get("size", 0)},
                    str(e),
                )

        logger.info(
            f"Document extraction completed: {len(processed_files)} files processed"
        )

        return create_response(
            200,
            {
                "status": "success",
                "message": f"Processed {len(processed_files)} files",
                "processed_files": processed_files,
            },
        )

    except Exception as e:
        logger.error(f"Error in PDF extraction handler: {str(e)}")
        return create_response(500, {"status": "error", "message": str(e)})


def extract_text_from_pdf(file_content: bytes) -> str:
    """Extract text from PDF file content with OCR fallback"""
    try:
        # Open PDF from bytes
        pdf_document = fitz.open(stream=file_content, filetype="pdf")

        text_content = []

        for page_num in range(pdf_document.page_count):
            page = pdf_document[page_num]
            page_text = page.get_text()

            if page_text.strip():
                text_content.append(f"Page {page_num + 1}:\n{page_text}")
            else:
                # Try OCR for image-based pages
                try:
                    ocr_text = extract_text_with_ocr(page)
                    if ocr_text.strip():
                        text_content.append(f"Page {page_num + 1} (OCR):\n{ocr_text}")
                        logger.info(f"Used OCR for page {page_num + 1}")
                except Exception as ocr_error:
                    logger.warning(
                        f"OCR failed for page {page_num + 1}: {str(ocr_error)}"
                    )

        pdf_document.close()

        return "\n\n".join(text_content)

    except Exception as e:
        logger.error(f"Error extracting text from PDF: {str(e)}")
        raise


def extract_text_with_ocr(page) -> str:
    """Extract text from a PDF page using OCR"""
    try:
        import pytesseract
        from PIL import Image
        import io

        # Convert page to image
        mat = fitz.Matrix(2.0, 2.0)  # 2x zoom for better OCR
        pix = page.get_pixmap(matrix=mat)
        img_data = pix.tobytes("png")

        # Convert to PIL Image
        image = Image.open(io.BytesIO(img_data))

        # Perform OCR
        text = pytesseract.image_to_string(image, config="--psm 6")

        return text

    except ImportError:
        logger.warning("pytesseract not available for OCR")
        return ""
    except Exception as e:
        logger.warning(f"OCR extraction failed: {str(e)}")
        return ""


def extract_text_from_doc_antiword(file_content: bytes) -> str:
    """Extract text from DOC file using antiword (Linux/macOS)"""
    try:
        import subprocess
        import tempfile
        import os

        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix=".doc", delete=False) as temp_file:
            temp_file.write(file_content)
            temp_file_path = temp_file.name

        try:
            # Use antiword to extract text
            result = subprocess.run(
                ["antiword", temp_file_path], capture_output=True, text=True, timeout=30
            )

            if result.returncode == 0:
                return result.stdout
            else:
                logger.warning(f"antiword failed: {result.stderr}")
                return ""

        finally:
            # Clean up temporary file
            os.unlink(temp_file_path)

    except FileNotFoundError:
        logger.warning(
            "antiword not installed. Install with: sudo apt-get install antiword (Ubuntu) or brew install antiword (macOS)"
        )
        return ""
    except Exception as e:
        logger.error(f"Error extracting text from DOC with antiword: {str(e)}")
        return ""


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
        logger.warning(
            "python-docx not installed. Install with: pip install python-docx"
        )
        return ""
    except Exception as e:
        logger.error(f"Error extracting text from DOCX: {str(e)}")
        return ""


def extract_text_from_plain_text(file_content: bytes) -> str:
    """Extract text from plain text files"""
    try:
        return file_content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return file_content.decode("latin-1")
        except UnicodeDecodeError:
            logger.warning("Could not decode file content as text")
            return ""


def extract_text_from_structured_text(file_content: bytes, file_type: str) -> str:
    """Extract text from structured text files (JSON, XML, HTML)"""
    try:
        text = file_content.decode("utf-8")

        if file_type == "json":
            # Validate JSON format
            json.loads(text)
        elif file_type in ["xml", "html", "htm"]:
            # Basic validation - check for opening tags
            if "<" not in text:
                logger.warning(f"File does not appear to be valid {file_type}")
                return ""

        return text
    except Exception as e:
        logger.error(f"Error extracting text from {file_type}: {str(e)}")
        return ""


def extract_text_from_csv(file_content: bytes) -> str:
    """Extract text from CSV files"""
    try:
        text = file_content.decode("utf-8")
        # Basic CSV validation - check for common delimiters
        if "," not in text and "\t" not in text:
            logger.warning("File does not appear to be valid CSV")
            return ""
        return text
    except Exception as e:
        logger.error(f"Error extracting text from CSV: {str(e)}")
        return ""


def extract_text_from_file(file_content: bytes, file_type: str, file_key: str) -> str:
    """Extract text from various file types"""
    try:
        if file_type == "pdf":
            return extract_text_from_pdf(file_content)
        elif file_type == "docx":
            return extract_text_from_docx(file_content)
        elif file_type == "doc":
            return extract_text_from_doc(file_content)
        elif file_type in [
            "txt",
            "md",
            "log",
            "py",
            "js",
            "java",
            "cpp",
            "c",
            "h",
            "sql",
            "yaml",
            "yml",
            "ini",
            "cfg",
            "conf",
        ]:
            return extract_text_from_plain_text(file_content)
        elif file_type in ["json", "xml", "html", "htm"]:
            return extract_text_from_structured_text(file_content, file_type)
        elif file_type == "csv":
            return extract_text_from_csv(file_content)
        else:
            # Try to extract as plain text
            return extract_text_from_plain_text(file_content)

    except Exception as e:
        logger.error(f"Error extracting text from {file_key}: {str(e)}")
        return ""


def create_semantic_chunks(text: str, file_key: str) -> List[Dict[str, Any]]:
    """Create semantic and syntactic chunks from text"""
    try:
        chunks = []

        # Basic text splitting
        if text_splitter:
            text_chunks = text_splitter.split_text(text)
        else:
            # Fallback to simple splitting
            text_chunks = [text[i : i + 1000] for i in range(0, len(text), 800)]

        # Process each chunk
        for i, chunk_text in enumerate(text_chunks):
            if not chunk_text.strip():
                continue

            chunk_data = {
                "chunk_id": f"{file_key}_chunk_{i}",
                "text": chunk_text.strip(),
                "chunk_index": i,
                "length": len(chunk_text.strip()),
            }

            # Add semantic analysis if models are available
            if nlp:
                chunk_data.update(analyze_text_semantics(chunk_text))

            # Add embeddings if model is available
            if sentence_model:
                try:
                    embedding = sentence_model.encode(chunk_text)
                    chunk_data["embedding"] = embedding.tolist()
                except Exception as e:
                    logger.warning(
                        f"Failed to generate embedding for chunk {i}: {str(e)}"
                    )

            chunks.append(chunk_data)

        return chunks

    except Exception as e:
        logger.error(f"Error creating semantic chunks: {str(e)}")
        raise


def analyze_text_semantics(text: str) -> Dict[str, Any]:
    """Analyze text semantics using spaCy"""
    try:
        doc = nlp(text)

        # Extract entities
        entities = []
        for ent in doc.ents:
            entities.append(
                {
                    "text": ent.text,
                    "label": ent.label_,
                    "start": ent.start_char,
                    "end": ent.end_char,
                }
            )

        # Extract key phrases (noun phrases)
        noun_phrases = [chunk.text for chunk in doc.noun_chunks]

        # Extract sentences
        sentences = [sent.text.strip() for sent in doc.sents if sent.text.strip()]

        return {
            "entities": entities,
            "noun_phrases": noun_phrases,
            "sentence_count": len(sentences),
            "sentences": sentences[:5],  # First 5 sentences for context
        }

    except Exception as e:
        logger.error(f"Error analyzing text semantics: {str(e)}")
        return {
            "entities": [],
            "noun_phrases": [],
            "sentence_count": 0,
            "sentences": [],
        }


def enrich_chunks_with_metadata(
    chunks: List[Dict[str, Any]], file_data: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Add file metadata to chunks"""
    for chunk in chunks:
        chunk.update(
            {
                "source_file": file_data["key"],
                "source_checksum": file_data["checksum"],
                "source_size": file_data.get("size", 0),
                "content_type": file_data.get("content_type", ""),
                "processing_timestamp": json.dumps(dict(), default=str),
            }
        )

    return chunks
