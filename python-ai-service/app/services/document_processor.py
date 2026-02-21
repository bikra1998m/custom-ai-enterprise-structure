"""
Document processing service
"""
import logging
import io
import re
from typing import List, Dict, Any

from app.core.config import settings
from app.core.constants import DEFAULT_CHUNK_SIZE, DEFAULT_CHUNK_OVERLAP
from app.utils.chunking import TextChunker
from app.utils.file_loader import FileLoader

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Service for processing documents"""

    def __init__(self):
        self.file_loader = FileLoader()
        self.chunker = TextChunker(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap
        )

    async def extract_text(self, content: bytes, file_type: str) -> str:
        """Extract text from document content"""
        try:
            text = await self.file_loader.load(content, file_type)

            text = self._clean_text(text)

            logger.info(f"Extracted {len(text)} characters from {file_type} document")
            return text

        except Exception as e:
            logger.error(f"Text extraction failed: {e}")
            raise

    async def chunk_text(
            self,
            text: str,
            chunk_size: int = None,
            chunk_overlap: int = None
    ) -> List[Dict[str, Any]]:
        """Split text into chunks"""
        if chunk_size:
            self.chunker.chunk_size = chunk_size
        if chunk_overlap:
            self.chunker.chunk_overlap = chunk_overlap

        chunks = self.chunker.chunk(text)

        logger.info(f"Created {len(chunks)} chunks")
        return chunks

    def _clean_text(self, text: str) -> str:
        """Clean extracted text"""
        if not text:
            return ""

        mojibake_fixes = {
            "â€™": "'",
            "â€˜": "'",
            "â€œ": "\"",
            "â€\x9d": "\"",
            "â€“": "-",
            "â€”": "-",
            "Â ": " ",
        }
        for bad, good in mojibake_fixes.items():
            text = text.replace(bad, good)

        lines = text.split('\n')
        cleaned_lines = []

        for line in lines:
            line = line.strip()
            if line:
                # Remove multiple spaces
                line = ' '.join(line.split())
                # Drop lines that are mostly non-ascii artifacts from bad PDF extraction.
                non_ascii = sum(1 for ch in line if ord(ch) > 127)
                if len(line) >= 24 and non_ascii / max(1, len(line)) > 0.35:
                    continue
                cleaned_lines.append(line)

        text = '\n'.join(cleaned_lines)

        text = re.sub(r'(.)\1{10,}', r'\1\1\1', text)
        text = re.sub(r'[\x00-\x08\x0B-\x1F\x7F]', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text).strip()

        return text
