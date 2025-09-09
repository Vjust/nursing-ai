import hashlib
import logging
import os

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)


class PDFDuplicateChecker:
    def __init__(self, folder_path="./temp_pdfs"):
        self.folder_path = folder_path

    def get_md5_checksum(self, file_path):
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def delete_file(self, file_path):
        try:
            os.remove(file_path)
            logging.info(f"Deleted file: {file_path}")
        except Exception as e:
            logging.error(f"Failed to delete file: {file_path}. Error: {e}")

    def check_and_delete_duplicates(self):
        files_by_md5 = {}
        for root, dirs, files in os.walk(self.folder_path):
            for file_name in files:
                file_path = os.path.join(root, file_name)
                md5_checksum = self.get_md5_checksum(file_path)

                if md5_checksum in files_by_md5:
                    self.delete_file(file_path)
                else:
                    files_by_md5[md5_checksum] = file_path


if __name__ == "__main__":
    checker = PDFDuplicateChecker()
    checker.check_and_delete_duplicates()
