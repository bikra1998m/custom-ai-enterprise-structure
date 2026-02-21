"""
Pytest configuration and fixtures
"""
import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_model_loader():
    """Mock model loader for testing"""
    loader = MagicMock()
    loader.embedding_model = MagicMock()
    loader.embedding_model.encode = MagicMock(return_value=[0.1] * 384)
    loader.get_embedding_model = MagicMock(return_value=loader.embedding_model)
    return loader


@pytest.fixture
def mock_vector_store():
    """Mock vector store for testing"""
    store = AsyncMock()
    store.search = AsyncMock(return_value=[])
    store.add_documents = AsyncMock()
    store.delete_document = AsyncMock()
    store.health_check = AsyncMock(return_value=True)
    return store


@pytest.fixture
def sample_document():
    """Sample document for testing"""
    return {
        "id": "test-doc-123",
        "filename": "test.pdf",
        "content": "This is test content for the document.",
        "file_type": "pdf"
    }


@pytest.fixture
def sample_chunks():
    """Sample chunks for testing"""
    return [
        {"text": "This is the first chunk.", "start": 0, "end": 25},
        {"text": "This is the second chunk.", "start": 20, "end": 45},
        {"text": "This is the third chunk.", "start": 40, "end": 65},
    ]