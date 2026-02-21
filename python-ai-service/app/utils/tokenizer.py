"""
Tokenization utilities
"""
import logging
from typing import List

logger = logging.getLogger(__name__)


class SimpleTokenizer:
    """Simple word-based tokenizer for token counting"""

    def __init__(self):
        pass

    def count_tokens(self, text: str) -> int:
        """
        Approximate token count.

        For accurate counts, use tiktoken or the model's tokenizer.
        This is a rough approximation: ~4 chars per token.
        """
        if not text:
            return 0

        # Rough approximation
        return len(text) // 4

    def truncate_to_tokens(self, text: str, max_tokens: int) -> str:
        """Truncate text to approximately max_tokens"""
        if self.count_tokens(text) <= max_tokens:
            return text

        # Approximate character limit
        char_limit = max_tokens * 4
        return text[:char_limit]


def get_tokenizer():
    """Get tokenizer instance"""
    try:
        import tiktoken
        return tiktoken.get_encoding("cl100k_base")
    except ImportError:
        logger.warning("tiktoken not available, using simple tokenizer")
        return SimpleTokenizer()