"""
File loading utilities for various document types
"""
import logging
import io
from typing import Union

logger = logging.getLogger(__name__)


class FileLoader:
    """Loads and extracts text from various file types"""

    async def load(self, content: bytes, file_type: str) -> str:
        """Load file content and extract text"""

        file_type = file_type.lower()

        loaders = {
            'pdf': self._load_pdf,
            'txt': self._load_text,
            'md': self._load_text,
            'html': self._load_html,
            'htm': self._load_html,
            'docx': self._load_docx,
            'doc': self._load_docx,
            'json': self._load_json,
            'csv': self._load_csv,
        }

        loader = loaders.get(file_type)
        if not loader:
            raise ValueError(f"Unsupported file type: {file_type}")

        return await loader(content)

    async def _load_pdf(self, content: bytes) -> str:
        """Extract text from PDF"""
        try:
            from pypdf import PdfReader

            pdf_file = io.BytesIO(content)
            reader = PdfReader(pdf_file)

            text_parts = []
            for page in reader.pages:
                text = page.extract_text()
                if text:
                    text_parts.append(text)

            return '\n\n'.join(text_parts)

        except Exception as e:
            logger.error(f"PDF extraction failed: {e}")
            raise

    async def _load_text(self, content: bytes) -> str:
        """Load plain text or markdown"""
        try:
            # Try different encodings
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    return content.decode(encoding)
                except UnicodeDecodeError:
                    continue

            # Fallback with error handling
            return content.decode('utf-8', errors='ignore')

        except Exception as e:
            logger.error(f"Text loading failed: {e}")
            raise

    async def _load_html(self, content: bytes) -> str:
        """Extract text from HTML"""
        try:
            from bs4 import BeautifulSoup
            import html2text

            html = content.decode('utf-8', errors='ignore')
            soup = BeautifulSoup(html, 'html.parser')

            # Remove script and style elements
            for tag in soup.find_all(['script', 'style', 'nav', 'footer']):
                tag.decompose()

            # Convert to text
            converter = html2text.HTML2Text()
            converter.ignore_links = True
            converter.ignore_images = True

            text = converter.handle(str(soup))
            return text

        except Exception as e:
            logger.error(f"HTML extraction failed: {e}")
            raise

    async def _load_docx(self, content: bytes) -> str:
        """Extract text from DOCX"""
        try:
            from docx import Document

            doc_file = io.BytesIO(content)
            doc = Document(doc_file)

            text_parts = []
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)

            # Also extract from tables
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        if cell.text.strip():
                            text_parts.append(cell.text)

            return '\n\n'.join(text_parts)

        except Exception as e:
            logger.error(f"DOCX extraction failed: {e}")
            raise

    async def _load_json(self, content: bytes) -> str:
        """Extract text from JSON"""
        try:
            import json

            data = json.loads(content.decode('utf-8'))

            # Recursively extract text values
            def extract_text(obj, texts):
                if isinstance(obj, dict):
                    for value in obj.values():
                        extract_text(value, texts)
                elif isinstance(obj, list):
                    for item in obj:
                        extract_text(item, texts)
                elif isinstance(obj, str) and len(obj) > 10:
                    texts.append(obj)

            texts = []
            extract_text(data, texts)
            return '\n\n'.join(texts)

        except Exception as e:
            logger.error(f"JSON extraction failed: {e}")
            raise

    async def _load_csv(self, content: bytes) -> str:
        """Extract text from CSV"""
        try:
            import csv

            text = content.decode('utf-8', errors='ignore')
            reader = csv.reader(io.StringIO(text))

            rows = []
            for row in reader:
                row_text = ' | '.join(str(cell) for cell in row if cell)
                if row_text:
                    rows.append(row_text)

            return '\n'.join(rows)

        except Exception as e:
            logger.error(f"CSV extraction failed: {e}")
            raise