"""
Vector store tests
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

from app.services.vector_store import VectorStoreService


@pytest.fixture
def vector_store():
    return VectorStoreService()


@pytest.mark.asyncio
async def test_add_documents():
    """Test adding documents to vector store"""
    with patch('chromadb.HttpClient') as mock_client:
        mock_collection = MagicMock()
        mock_client.return_value.get_or_create_collection.return_value = mock_collection

        vs = VectorStoreService()

        await vs.add_documents(
            document_id="test-doc",
            chunks=[{"text": "Test content", "start": 0, "end": 12}],
            embeddings=[[0.1] * 384],
            metadata={"source": "test.txt"}
        )

        mock_collection.add.assert_called_once()


@pytest.mark.asyncio
async def test_search():
    """Test searching documents"""
    with patch('chromadb.HttpClient') as mock_client:
        mock_collection = MagicMock()
        mock_collection.query.return_value = {
            'documents': [['Test document content']],
            'metadatas': [[{'source': 'test.txt'}]],
            'distances': [[0.1]]
        }
        mock_client.return_value.get_or_create_collection.return_value = mock_collection

        vs = VectorStoreService()

        results = await vs.search(
            query_embedding=[0.1] * 384,
            top_k=5
        )

        assert len(results) == 1
        assert results[0]['content'] == 'Test document content'