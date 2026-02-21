"""
Training service tests
"""
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from uuid import uuid4

from app.services.web_crawler import WebCrawler
from app.services.document_processor import DocumentProcessor


@pytest.fixture
def web_crawler():
    return WebCrawler()


@pytest.fixture
def doc_processor():
    return DocumentProcessor()


@pytest.mark.asyncio
async def test_crawl_single_page(web_crawler):
    """Test crawling a single page"""
    with patch('httpx.AsyncClient') as mock_client:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.headers = {"content-type": "text/html"}
        mock_response.text = """
        <html>
            <head><title>Test Page</title></head>
            <body>
                <main>
                    <h1>Hello World</h1>
                    <p>This is test content.</p>
                </main>
            </body>
        </html>
        """

        mock_client_instance = AsyncMock()
        mock_client_instance.get.return_value = mock_response
        mock_client.return_value.__aenter__.return_value = mock_client_instance

        results = await web_crawler.crawl(
            start_url="https://example.com",
            max_depth=1,
            max_pages=1
        )

        assert len(results) <= 1


@pytest.mark.asyncio
async def test_document_processor_text_extraction(doc_processor):
    """Test text extraction from plain text"""
    content = b"This is a test document with some content."

    text = await doc_processor.extract_text(content, "txt")

    assert "test document" in text
    assert len(text) > 0


@pytest.mark.asyncio
async def test_document_processor_chunking(doc_processor):
    """Test text chunking"""
    text = "This is sentence one. This is sentence two. This is sentence three. " * 50

    chunks = await doc_processor.chunk_text(text)

    assert len(chunks) > 0
    assert all('text' in chunk for chunk in chunks)


@pytest.mark.asyncio
async def test_url_normalization(web_crawler):
    """Test URL normalization"""
    url1 = web_crawler._normalize_url("https://example.com/path/")
    url2 = web_crawler._normalize_url("https://example.com/path")

    assert url1 == url2


@pytest.mark.asyncio
async def test_should_crawl_with_include_paths(web_crawler):
    """Test path filtering with include patterns"""
    assert web_crawler._should_crawl(
        "https://example.com/docs/page",
        include_paths=["/docs"],
        exclude_paths=None
    ) == True

    assert web_crawler._should_crawl(
        "https://example.com/other/page",
        include_paths=["/docs"],
        exclude_paths=None
    ) == False


@pytest.mark.asyncio
async def test_should_crawl_with_exclude_paths(web_crawler):
    """Test path filtering with exclude patterns"""
    assert web_crawler._should_crawl(
        "https://example.com/admin/page",
        include_paths=None,
        exclude_paths=["/admin"]
    ) == False

    assert web_crawler._should_crawl(
        "https://example.com/docs/page",
        include_paths=None,
        exclude_paths=["/admin"]
    ) == True