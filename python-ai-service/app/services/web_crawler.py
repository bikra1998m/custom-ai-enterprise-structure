"""
Web crawler service
"""
import logging
import asyncio
from typing import List, Dict, Optional, Set
from urllib.parse import urljoin, urlparse
import re

import httpx
from bs4 import BeautifulSoup
import html2text

from app.core.config import settings

logger = logging.getLogger(__name__)

NOISE_LINE_PATTERNS = [
    r"^table of contents?$",
    r"^related articles?$",
    r"^recommended articles?$",
    r"^recommended videos?$",
    r"^share$",
    r"^like article$",
    r"^follow$",
    r"^comments?$",
    r"^next article$",
    r"^previous article$",
    r"^advertisement$",
    r"^skip to.*$",
    r"^read more$",
    r"^view all$",
    r"^\[?edit\]?$",
]


class WebCrawler:
    """Service for crawling web pages"""

    def __init__(self):
        self.html_converter = html2text.HTML2Text()
        self.html_converter.ignore_links = False
        self.html_converter.ignore_images = True
        self.html_converter.ignore_emphasis = False
        self.html_converter.body_width = 0

        self.visited_urls: Set[str] = set()
        self.delay = settings.crawl_delay

    async def crawl(
            self,
            start_url: str,
            max_depth: int = 2,
            max_pages: int = 20,
            include_paths: Optional[List[str]] = None,
            exclude_paths: Optional[List[str]] = None
    ) -> List[Dict[str, str]]:
        """Crawl a website starting from the given URL"""

        self.visited_urls.clear()
        results = []

        base_domain = urlparse(start_url).netloc

        async with httpx.AsyncClient(
                timeout=30.0,
                follow_redirects=True,
                headers={"User-Agent": "CustomAI-Crawler/1.0"}
        ) as client:
            await self._crawl_recursive(
                client=client,
                url=start_url,
                base_domain=base_domain,
                depth=0,
                max_depth=max_depth,
                max_pages=max_pages,
                include_paths=include_paths,
                exclude_paths=exclude_paths,
                results=results
            )

        logger.info(f"Crawled {len(results)} pages from {start_url}")
        return results

    async def _crawl_recursive(
            self,
            client: httpx.AsyncClient,
            url: str,
            base_domain: str,
            depth: int,
            max_depth: int,
            max_pages: int,
            include_paths: Optional[List[str]],
            exclude_paths: Optional[List[str]],
            results: List[Dict]
    ):
        """Recursively crawl pages"""

        if depth > max_depth or len(results) >= max_pages:
            return

        url = self._normalize_url(url)

        if url in self.visited_urls:
            return

        if not self._should_crawl(url, include_paths, exclude_paths):
            return

        self.visited_urls.add(url)

        try:
            await asyncio.sleep(self.delay)

            response = await client.get(url)
            response.raise_for_status()

            content_type = response.headers.get("content-type", "")
            if "text/html" not in content_type:
                return

            html = response.text

            soup = BeautifulSoup(html, "html.parser")

            title = ""
            title_tag = soup.find("title")
            if title_tag:
                title = title_tag.get_text().strip()

            for tag in soup.find_all(['script', 'style', 'nav', 'footer', 'header', 'aside']):
                tag.decompose()

            main_content = soup.find('main') or soup.find('article') or soup.find('body')

            if main_content:
                content = self.html_converter.handle(str(main_content))
                content = self._clean_content(content)

                if content and len(content) > 100:
                    results.append({
                        "url": url,
                        "title": title,
                        "content": content
                    })
                    logger.debug(f"Crawled: {url} ({len(content)} chars)")

            if depth < max_depth and len(results) < max_pages:
                links = self._extract_links(soup, url, base_domain)

                for link in links[:10]:  # Limit links per page
                    await self._crawl_recursive(
                        client=client,
                        url=link,
                        base_domain=base_domain,
                        depth=depth + 1,
                        max_depth=max_depth,
                        max_pages=max_pages,
                        include_paths=include_paths,
                        exclude_paths=exclude_paths,
                        results=results
                    )

                    if len(results) >= max_pages:
                        break

        except httpx.HTTPError as e:
            logger.warning(f"HTTP error crawling {url}: {e}")
        except Exception as e:
            logger.warning(f"Error crawling {url}: {e}")

    def _normalize_url(self, url: str) -> str:
        """Normalize URL for comparison"""
        parsed = urlparse(url)
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path.rstrip('/')}"
        if parsed.query:
            normalized += f"?{parsed.query}"
        return normalized

    def _should_crawl(
            self,
            url: str,
            include_paths: Optional[List[str]],
            exclude_paths: Optional[List[str]]
    ) -> bool:
        """Check if URL should be crawled based on path filters"""
        parsed = urlparse(url)
        path = parsed.path

        if exclude_paths:
            for pattern in exclude_paths:
                if pattern in path:
                    return False

        if include_paths:
            for pattern in include_paths:
                if pattern in path:
                    return True
            return False

        return True

    def _extract_links(
            self,
            soup: BeautifulSoup,
            current_url: str,
            base_domain: str
    ) -> List[str]:
        """Extract valid links from page"""
        links = []

        for a_tag in soup.find_all('a', href=True):
            href = a_tag['href']

            if href.startswith('#') or href.startswith('javascript:'):
                continue

            absolute_url = urljoin(current_url, href)
            parsed = urlparse(absolute_url)

            if parsed.netloc != base_domain:
                continue

            if any(absolute_url.endswith(ext) for ext in ['.pdf', '.jpg', '.png', '.gif', '.css', '.js']):
                continue

            links.append(absolute_url)

        return links

    def _clean_content(self, content: str) -> str:
        """Clean extracted content"""
        content = re.sub(r'\n{3,}', '\n\n', content)

        content = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', content)

        content = re.sub(r' {2,}', ' ', content)

        cleaned_lines = []
        for raw_line in content.splitlines():
            line = raw_line.strip()
            if not line:
                continue

            line = re.sub(r'[`]+', '', line)
            line = re.sub(r'[#]{1,6}\s*', '', line)
            line = re.sub(r'\*{2,}', ' ', line)
            line = re.sub(r'\s+', ' ', line).strip()
            if not line:
                continue

            lower = line.lower()
            if any(re.match(pattern, lower) for pattern in NOISE_LINE_PATTERNS):
                continue

            if len(line) < 3:
                continue

            cleaned_lines.append(line)

        content = "\n".join(cleaned_lines)
        content = re.sub(r'\n{3,}', '\n\n', content)
        return content.strip()

