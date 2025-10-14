import docx
from PIL import Image
import pytesseract
import io

def extract_text_from_docx(file_content: bytes) -> str:
    doc = docx.Document(io.BytesIO(file_content))
    paragraph_text = []
    table_text = []
    image_text = []

    # Extract text from paragraphs
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            paragraph_text.append(text)

    # Extract text from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    row_text.append(cell_text)
            if row_text:
                table_text.append(" | ".join(row_text))

    # Extract text from images
    for rel in doc.part._rels:
        rel = doc.part._rels[rel]
        if "image" in rel.target_ref:
            image_data = rel.target_part.blob
            image = Image.open(io.BytesIO(image_data))
            text_from_image = pytesseract.image_to_string(image)
            if text_from_image.strip():
                image_text.append(text_from_image.strip())

    # Combine all extracted text into a single string
    combined_text = ""
    if paragraph_text:
        combined_text +=  "\n".join(paragraph_text) + "\n\n"
    if table_text:
        combined_text += "Table Text:\n" + "\n".join(table_text) + "\n\n"
    if image_text:
        combined_text += "Text from Images:\n" + "\n".join(image_text) + "\n"

    return combined_text.strip()

if __name__ == "__main__":
    docx_path = "/Users/anitha/Documents/temp-s3/Policies/070 Hand Hygiene 1127.1005.30183.docx"
    with open(docx_path, "rb") as f:
        file_content = f.read()
    extracted_text = extract_text_from_docx(file_content)
    with open("/Users/anitha/projects/Nursing_Policy_Assistant/ingestion/stepfunction/sample_docx_extracted.txt", "w", encoding="utf-8") as f:
        f.write(extracted_text)
