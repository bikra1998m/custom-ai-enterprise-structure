"""
Text embedding service
"""
import logging
from typing import List
import numpy as np

from app.services.model_loader import ModelLoader

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating text embeddings"""

    def __init__(self, model_loader: ModelLoader):
        self.model_loader = model_loader
        self.batch_size = 32  # Small batch size for memory efficiency

    async def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        model = self.model_loader.get_embedding_model()

        text = text[:8192]  # Max token limit

        embedding = model.encode(
            text,
            convert_to_numpy=True,
            show_progress_bar=False,
            normalize_embeddings=True
        )

        return embedding.tolist()

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        if not texts:
            return []

        model = self.model_loader.get_embedding_model()

        texts = [t[:8192] for t in texts]

        all_embeddings = []

        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]

            embeddings = model.encode(
                batch,
                convert_to_numpy=True,
                show_progress_bar=False,
                normalize_embeddings=True,
                batch_size=self.batch_size
            )

            all_embeddings.extend(embeddings.tolist())

        logger.debug(f"Generated {len(all_embeddings)} embeddings")
        return all_embeddings

    def get_embedding_dimension(self) -> int:
        """Get the embedding dimension"""
        model = self.model_loader.get_embedding_model()
        return model.get_sentence_embedding_dimension()