"""
Model loading service - optimized for low memory
"""
import logging
import os
import torch
from typing import Optional

from sentence_transformers import SentenceTransformer

from app.core.config import settings

logger = logging.getLogger(__name__)


class ModelLoader:
    """Handles loading and caching of ML models"""

    def __init__(self):
        self.embedding_model: Optional[SentenceTransformer] = None
        self.device = "cpu"  # Force CPU for 8GB RAM systems
        self._model_loaded = False

    async def load_models(self):
        """Load all required models"""
        if self._model_loaded:
            logger.info("Models already loaded")
            return

        try:
            logger.info(f"Loading embedding model: {settings.embedding_model}")

            # Set environment variables for memory optimization
            os.environ["TOKENIZERS_PARALLELISM"] = "false"

            # Create cache directory
            os.makedirs(settings.models_path, exist_ok=True)

            # Load embedding model with memory optimizations
            self.embedding_model = SentenceTransformer(
                settings.embedding_model,
                device=self.device,
                cache_folder=settings.models_path
            )

            # Set to evaluation mode
            self.embedding_model.eval()

            # Disable gradient computation for inference
            for param in self.embedding_model.parameters():
                param.requires_grad = False

            self._model_loaded = True
            logger.info("Embedding model loaded successfully")

        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            raise

    def get_embedding_model(self) -> SentenceTransformer:
        """Get the embedding model"""
        if not self.embedding_model:
            raise RuntimeError("Embedding model not loaded")
        return self.embedding_model

    async def download_all(self):
        """Download all models (for setup)"""
        logger.info("Downloading models...")
        await self.load_models()
        logger.info("All models downloaded successfully")

    def unload_models(self):
        """Unload models to free memory"""
        if self.embedding_model:
            del self.embedding_model
            self.embedding_model = None

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

        self._model_loaded = False
        logger.info("Models unloaded")