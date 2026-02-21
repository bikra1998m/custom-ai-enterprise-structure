"""
Chat API tests
"""
import pytest
from httpx import AsyncClient
from unittest.mock import patch, MagicMock

from app.main import app


@pytest.fixture
def mock_model_loader():
    """Mock model loader"""
    loader = MagicMock()
    loader.embedding_model = MagicMock()
    return loader


@pytest.mark.asyncio
async def test_health_check():
    """Test health endpoint"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_chat_empty_knowledge_base():
    """Test chat with empty knowledge base"""
    with patch('app.services.vector_store.VectorStoreService.search') as mock_search:
        mock_search.return_value = []

        async with AsyncClient(app=app, base_url="http://test") as client:
            response = await client.post(
                "/api/v1/chat",
                json={"message": "What is AI?"}
            )

            assert response.status_code == 200
            data = response.json()
            assert "don't have any information" in data["response"].lower()


@pytest.mark.asyncio
async def test_chat_validation():
    """Test chat request validation"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # Empty message
        response = await client.post(
            "/api/v1/chat",
            json={"message": ""}
        )
        assert response.status_code == 422

        # Message too long
        response = await client.post(
            "/api/v1/chat",
            json={"message": "x" * 10001}
        )
        assert response.status_code == 422