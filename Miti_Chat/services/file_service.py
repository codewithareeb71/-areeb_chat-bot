import os
import logging
import shutil
from typing import Optional, Tuple, List, Dict, Any
from datetime import datetime
from database.database import DatabaseManager

logger = logging.getLogger(__name__)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")
ALLOWED_EXTENSIONS = {
    ".txt", ".md", ".py", ".js", ".ts", ".jsx", ".tsx", ".html", ".css",
    ".json", ".xml", ".yaml", ".yml", ".toml", ".ini", ".cfg",
    ".pdf", ".docx", ".doc", ".xlsx", ".xls", ".csv",
    ".png", ".jpg", ".jpeg", ".gif", ".bmp",
    ".zip", ".tar", ".gz",
}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

os.makedirs(UPLOAD_DIR, exist_ok=True)


class FileService:
    def __init__(self):
        self.db = DatabaseManager()

    def handle_file(
        self, file_path: str, user_id: int, chat_id: Optional[int] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        filename = os.path.basename(file_path)
        ext = os.path.splitext(filename)[1].lower()
        filesize = os.path.getsize(file_path)

        if filesize > MAX_FILE_SIZE:
            return False, {"error": "File exceeds maximum size of 50MB"}

        dest_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{user_id}_{filename}"
        dest_path = os.path.join(UPLOAD_DIR, dest_filename)
        shutil.copy2(file_path, dest_path)

        content_text = self._extract_content(file_path, ext)

        file_id = self.db.insert(
            """INSERT INTO files (user_id, chat_id, filename, filepath, filetype, filesize, content_text)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, chat_id, filename, dest_path, ext, filesize, content_text),
        )

        return True, {
            "id": file_id,
            "filename": filename,
            "filepath": dest_path,
            "filetype": ext,
            "filesize": filesize,
            "content_text": content_text,
        }

    def _extract_content(self, file_path: str, ext: str) -> Optional[str]:
        try:
            if ext in (".txt", ".md", ".py", ".js", ".ts", ".html", ".css", ".json",
                       ".xml", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".csv"):
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    return f.read()

            elif ext in (".pdf",):
                return self._read_pdf(file_path)

            elif ext in (".docx", ".doc"):
                return self._read_docx(file_path)

            elif ext in (".xlsx", ".xls"):
                return self._read_excel(file_path)

            elif ext in (".png", ".jpg", ".jpeg", ".gif", ".bmp"):
                return self._read_image_ocr(file_path)

        except Exception as e:
            logger.error(f"Failed to extract content from {file_path}: {e}")

        return None

    def _read_pdf(self, file_path: str) -> Optional[str]:
        try:
            import PyPDF2
            text_parts = []
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text_parts.append(page.extract_text())
            return "\n".join(text_parts)
        except ImportError:
            logger.warning("PyPDF2 not installed, cannot read PDF")
            return "[PDF content - PyPDF2 library required to extract text]"
        except Exception as e:
            logger.error(f"PDF read error: {e}")
            return None

    def _read_docx(self, file_path: str) -> Optional[str]:
        try:
            import docx
            doc = docx.Document(file_path)
            return "\n".join(p.text for p in doc.paragraphs)
        except ImportError:
            logger.warning("python-docx not installed, cannot read DOCX")
            return "[DOCX content - python-docx library required to extract text]"
        except Exception as e:
            logger.error(f"DOCX read error: {e}")
            return None

    def _read_excel(self, file_path: str) -> Optional[str]:
        try:
            import openpyxl
            wb = openpyxl.load_workbook(file_path, read_only=True)
            text_parts = []
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                text_parts.append(f"--- Sheet: {sheet_name} ---")
                for row in ws.iter_rows(values_only=True):
                    text_parts.append("\t".join(str(cell) if cell is not None else "" for cell in row))
            return "\n".join(text_parts)
        except ImportError:
            logger.warning("openpyxl not installed, cannot read Excel")
            return "[Excel content - openpyxl library required to extract text]"
        except Exception as e:
            logger.error(f"Excel read error: {e}")
            return None

    def _read_image_ocr(self, file_path: str) -> Optional[str]:
        try:
            import pytesseract
            from PIL import Image
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text.strip() or "[No text detected in image]"
        except ImportError:
            logger.warning("pytesseract/PIL not installed, cannot perform OCR")
            return "[Image OCR - pytesseract and Pillow libraries required]"
        except Exception as e:
            logger.error(f"OCR error: {e}")
            return None

    def get_file_by_id(self, file_id: int) -> Optional[Dict[str, Any]]:
        return self.db.fetch_one("SELECT * FROM files WHERE id = ?", (file_id,))

    def get_chat_files(self, chat_id: int) -> List[Dict[str, Any]]:
        return self.db.fetch_all(
            "SELECT * FROM files WHERE chat_id = ? ORDER BY created_at DESC",
            (chat_id,),
        )

    def delete_file(self, file_id: int) -> bool:
        file_rec = self.get_file_by_id(file_id)
        if not file_rec:
            return False
        if os.path.exists(file_rec["filepath"]):
            os.remove(file_rec["filepath"])
        self.db.delete("DELETE FROM files WHERE id = ?", (file_id,))
        return True
