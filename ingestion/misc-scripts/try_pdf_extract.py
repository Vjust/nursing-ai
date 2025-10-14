# Standard library
import logging
# Third-party
from PIL import Image
import pytesseract
import io
import fitz  # PyMuPDF
import re


logger = logging.getLogger()
logger.setLevel(logging.INFO)


def extract_text_and_images_from_pdf(pdf_bytes):
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    all_text = []
    for page in doc:
        # Extract selectable text
        page_text = page.get_text("text")
        # Split into lines and filter out headers/footers and bullets
        filtered_lines = []
        for line in page_text.splitlines():
            line = remove_bullets(line.strip())
            if line and not is_header_or_footer(line):
                filtered_lines.append(line)
        all_text.extend(filtered_lines)
        # Extract images and run OCR
        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            image = Image.open(io.BytesIO(image_bytes))
            ocr_text = pytesseract.image_to_string(image)
            # Filter OCR text lines as well
            for ocr_line in ocr_text.splitlines():
                ocr_line = remove_bullets(ocr_line.strip())
                if ocr_line and not is_header_or_footer(ocr_line):
                    all_text.append(ocr_line)
    return "\n".join(all_text)

def remove_bullets(line):
    # Remove leading bullet characters and whitespace
    return re.sub(r"^[•✓\-\*\u2022\s]+", "", line).strip()

def is_header_or_footer(line):
    # Remove lines like "Page 3 of 3 — ON-Q* Pump"
    if re.match(r"^Page\s*\d+\s*of\s*\d+\s*[—-]\s*ON-Q\* Pump", line):
        return True
    # Remove lines like "Page 2 of 3 — ON-Q* Pump (página 2 de 3 - bomba ON-Q*)"
    if re.match(r"^Page\s*\d+\s*of\s*\d+\s*[—-].*", line):
        return True
    return False

def main():
    # Path to your PDF file
    pdf_path = "/Users/anitha/Documents/temp-s3/OnQ Pump.pdf"
    output_path = "/Users/anitha/Projects/Nursing_Policy_Assistant/ingestion/tested_pdf_extracted.txt"

    # Read PDF as bytes
    with open(pdf_path, "rb") as f:
        pdf_bytes = f.read()

    # Extract text using your function
    extracted_text = extract_text_and_images_from_pdf(pdf_bytes)

    # Write extracted text to output file
    with open(output_path, "w", encoding="utf-8") as out_f:
        out_f.write(extracted_text)

    logger.info(f"Extracted text written to {output_path}")

if __name__ == "__main__":
    main()
