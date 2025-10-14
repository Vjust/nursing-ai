import re
import json

from bs4 import BeautifulSoup


def extract_metadata_groups(text: str) -> list:
    """
    Extracts all metadata groups from the text and returns a list of dictionaries.
    Each group starts with 'Document Details For:' and ends before the next group or end of text.
    If a key is missing in a group, its value will be "".
    """
    keys = [
        "Document Details For",
        "Document Name",
        "Document Path",
        "Description",
        "Keywords/Standards References",
        "Document Revision",
        "Document Status",
        "Document Status History",
        "Approval Type",
        "Approved On",
        "Approval Expires",
        "Approved By",
        "Process Steps",
        "Revision History"
    ]

    group_pattern = re.compile(
        r"(Document Details For:.*?)(?=Document Details For:|$)", re.DOTALL
    )
    kv_pattern = re.compile(r"^([\w\s\/]+):\s*(.*)$", re.MULTILINE)

    groups = []
    for match in group_pattern.finditer(text):
        group_text = match.group(1)
        meta = {key: "" for key in keys}  # Default all keys to ""
        for key, value in kv_pattern.findall(group_text):
            key = key.strip()
            value = value.strip()
            if key in keys:
                meta[key] = value
        groups.append(meta)
    return groups

# Example usage:
if __name__ == "__main__":
    # Path to your local HTML file
    html_file_path = "/Users/anitha/Documents/temp-s3/Nurses_Improving_Care_for_Health/README.html"

    # Read the HTML file as bytes
    extracted_text = ""
    with open(html_file_path, "rb") as f:
        html_content = f.read()

        text = html_content.decode('utf-8')

        # Extract text from elements with class="header"
        soup = BeautifulSoup(text, "html.parser")
        # Get all visible text
        extracted_text = soup.get_text(separator="\n", strip=True)

    metadata_groups = extract_metadata_groups(extracted_text)
    json_metadata = json.dumps(metadata_groups, indent=2, ensure_ascii=False)
    with open("/Users/anitha/projects/Nursing_Policy_Assistant/ingestion/stepfunction/extracted_README_metadata.txt", "w", encoding="utf-8") as out_f:
        out_f.write(json_metadata)
