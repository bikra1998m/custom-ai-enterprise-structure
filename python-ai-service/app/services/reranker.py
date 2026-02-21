"""
Reranking service for improving search results
"""
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class Reranker:
    """
    Simple reranker for search results.

    For production, consider using:
    - Cross-encoder models
    - Cohere Rerank API
    - ColBERT
    """

    def __init__(self):
        pass

    async def rerank(
            self,
            query: str,
            results: List[Dict[str, Any]],
            top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Rerank search results based on query relevance.

        This simple implementation uses keyword matching.
        Replace with a cross-encoder for better results.
        """
        if not results:
            return []

        query_words = set(query.lower().split())

        scored_results = []
        for result in results:
            content = result.get('content', '').lower()

            word_matches = sum(1 for word in query_words if word in content)
            exact_match_bonus = 2 if query.lower() in content else 0

            original_score = result.get('score', 0)
            combined_score = original_score * 0.5 + (word_matches / len(query_words)) * 0.3 + exact_match_bonus * 0.2

            scored_results.append({
                **result,
                'rerank_score': combined_score
            })

        scored_results.sort(key=lambda x: x['rerank_score'], reverse=True)

        return scored_results[:top_k]