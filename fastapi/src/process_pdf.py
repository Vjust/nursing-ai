import logging
import re

import pypdf


class PDFProcessor:
    def __init__(self, pdf_path):
        self.pdf_path = pdf_path

    def extract_text(self):
        try:
            with open(self.pdf_path, "rb") as pdf_file:
                reader = pypdf.PdfReader(pdf_file)
                text = ""
                for page_num in range(len(reader.pages)):
                    page = reader.pages[page_num]
                    raw_text = page.extract_text()
                    # Pre-process to remove headers, footers, and page numbers
                    cleaned_text = self.preprocess_text(raw_text)
                    # Remove empty spaces and lines
                    cleaned_text = "\n".join(
                        line.strip()
                        for line in cleaned_text.splitlines()
                        if line.strip()
                    )
                    text += cleaned_text
                # Split text into meaningful chunks by sentences
                sentences = re.split(r"(?<=[.!?]) +", text)
                chunks = []
                current_chunk = ""
                for sentence in sentences:
                    if (
                        len(current_chunk) + len(sentence) < 1000
                    ):  # Limit chunk size to 1000 characters
                        current_chunk += sentence + " "
                    else:
                        chunks.append(current_chunk.strip())
                        current_chunk = sentence + " "
                if current_chunk:
                    chunks.append(current_chunk.strip())
                logging.info(f"Extracted {len(chunks)} chunks from {self.pdf_path}.")
                return chunks
        except Exception as e:
            logging.error(
                f"An error occurred while extracting text from {self.pdf_path}: {e}"
            )
            return []

    def preprocess_text(self, text):
        # Remove common header/footer patterns and page numbers
        text = re.sub(r"Page \d+ of \d+", "", text)  # Example pattern for page numbers
        text = re.sub(
            r"^\s*\d+\s*$", "", text, flags=re.MULTILINE
        )  # Standalone numbers
        text = re.sub(
            r"Header text pattern", "", text
        )  # Replace with actual header pattern
        text = re.sub(
            r"Footer text pattern", "", text
        )  # Replace with actual footer pattern
        return text.strip()
