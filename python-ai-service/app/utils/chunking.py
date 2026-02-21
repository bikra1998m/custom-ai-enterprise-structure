"""
Text chunking utilities
"""
import logging
from typing import List, Dict, Any
import re

logger = logging.getLogger(__name__)


class TextChunker:
    """Splits text into chunks for embedding"""

    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk(self, text: str) -> List[Dict[str, Any]]:
        """
        Split text into overlapping chunks.

        Uses sentence-aware splitting to avoid breaking mid-sentence.
        """
        if not text:
            return []

        sentences = self._split_sentences(text)

        chunks = []
        current_chunk = []
        current_length = 0
        chunk_start = 0

        for sentence in sentences:
            sentence_length = len(sentence.split())

            if sentence_length > self.chunk_size:
                if current_chunk:
                    chunk_text = ' '.join(current_chunk)
                    chunks.append({
                        'text': chunk_text,
                        'start': chunk_start,
                        'end': chunk_start + len(chunk_text)
                    })
                    chunk_start += len(chunk_text)
                    current_chunk = []
                    current_length = 0

                words = sentence.split()
                for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
                    sub_chunk = ' '.join(words[i:i + self.chunk_size])
                    chunks.append({
                        'text': sub_chunk,
                        'start': chunk_start,
                        'end': chunk_start + len(sub_chunk)
                    })
                    chunk_start += len(sub_chunk)
                continue

            if current_length + sentence_length > self.chunk_size:
                if current_chunk:
                    chunk_text = ' '.join(current_chunk)
                    chunks.append({
                        'text': chunk_text,
                        'start': chunk_start,
                        'end': chunk_start + len(chunk_text)
                    })
                    chunk_start += len(chunk_text) - self.chunk_overlap * 5  # Approximate overlap

                    overlap_sentences = []
                    overlap_length = 0
                    for s in reversed(current_chunk):
                        s_length = len(s.split())
                        if overlap_length + s_length <= self.chunk_overlap:
                            overlap_sentences.insert(0, s)
                            overlap_length += s_length
                        else:
                            break

                    current_chunk = overlap_sentences
                    current_length = overlap_length

            current_chunk.append(sentence)
            current_length += sentence_length

        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            chunks.append({
                'text': chunk_text,
                'start': chunk_start,
                'end': chunk_start + len(chunk_text)
            })

        logger.debug(f"Created {len(chunks)} chunks from {len(text)} characters")
        return chunks

    def _split_sentences(self, text: str) -> List[str]:
        """Split text into sentences"""
        # Simple sentence splitting
        # For better results, use nltk or spacy

        # Split on sentence-ending punctuation
        sentences = re.split(r'(?<=[.!?])\s+', text)

        sentences = [s.strip() for s in sentences if s.strip()]

        return sentences