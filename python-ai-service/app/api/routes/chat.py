"""
Chat API endpoints
"""
import logging
import re
import time
from difflib import get_close_matches
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import StreamingResponse

from app.models.request_models import ChatRequest
from app.models.response_models import ChatResponse, Source
from app.core.config import settings
from app.services.llm_service import LLMService
from app.services.vector_store import VectorStoreService
from app.services.embedding_service import EmbeddingService

router = APIRouter()
logger = logging.getLogger(__name__)

GREETING_WORDS = {
    "hi",
    "hii",
    "hiii",
    "hello",
    "hey",
    "hola",
    "namaste"
}

QUERY_STOP_WORDS = {
    "a", "an", "the", "is", "are", "to", "of", "in", "on", "for", "and", "or",
    "with", "what", "how", "why", "when", "where", "who", "does", "do", "did",
    "can", "could", "would", "should", "please", "tell", "me", "about", "from"
}

FOCUS_TERMS = {
    "saml",
    "oidc",
    "sso",
    "oauth",
    "jwt",
    "acs",
    "assertion"
}

TERM_CORRECTIONS = {
    "smal": "saml",
    "saml2": "saml",
    "oid": "oidc",
    "odic": "oidc",
    "ss0": "sso",
    "authentcation": "authentication",
}


def _is_local_provider() -> bool:
    return (settings.llm_provider or "").strip().lower() in {"local", "ollama"}


def _is_greeting(message: str) -> bool:
    normalized = " ".join(message.lower().strip().split())
    if not normalized:
        return False

    if normalized in GREETING_WORDS:
        return True

    words = normalized.split()
    return len(words) <= 2 and all(word in GREETING_WORDS for word in words)


def _filter_relevant_results(
        search_results: list[dict],
        requested_top_k: int,
        detailed_mode: bool = False
) -> list[dict]:
    if not search_results:
        return []

    sorted_results = sorted(
        search_results,
        key=lambda result: result.get("score", 0.0),
        reverse=True
    )

    top_score = sorted_results[0].get("score", 0.0)

    # Detailed mode keeps more low-ranked but still useful chunks.
    if detailed_mode or requested_top_k >= 16:
        floor = 0.08
        ratio = 0.28
        minimum_results = min(requested_top_k, 12)
    elif requested_top_k >= 12:
        floor = 0.12
        ratio = 0.35
        minimum_results = min(requested_top_k, 9)
    elif requested_top_k > 8:
        floor = 0.15
        ratio = 0.45
        minimum_results = min(requested_top_k, 7)
    elif requested_top_k > 5:
        floor = 0.18
        ratio = 0.55
        minimum_results = min(requested_top_k, 5)
    else:
        floor = 0.26
        ratio = 0.70
        minimum_results = min(requested_top_k, 4)

    min_score = max(floor, top_score * ratio)

    filtered = [
        result for result in sorted_results
        if result.get("score", 0.0) >= min_score
    ]

    # Keep enough context even when similarity scores are tightly packed.
    if len(filtered) < minimum_results:
        filtered = sorted_results[:min(len(sorted_results), max(minimum_results, requested_top_k))]

    deduped = []
    seen = set()
    for result in filtered:
        metadata = result.get("metadata", {}) or {}
        key = (
            metadata.get("document_id"),
            metadata.get("chunk_index"),
            metadata.get("source")
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(result)

    # Backfill after dedupe so we don't end up with too little context.
    if len(deduped) < minimum_results:
        for result in sorted_results:
            metadata = result.get("metadata", {}) or {}
            key = (
                metadata.get("document_id"),
                metadata.get("chunk_index"),
                metadata.get("source")
            )
            if key in seen:
                continue
            seen.add(key)
            deduped.append(result)
            if len(deduped) >= minimum_results:
                break

    return deduped[:requested_top_k]


def _extract_focus_terms(message: str) -> list[str]:
    words = set(re.findall(r"[a-z0-9]+", message.lower()))
    return sorted(words.intersection(FOCUS_TERMS))


def _extract_query_terms(message: str) -> list[str]:
    all_words = re.findall(r"[a-z0-9]+", message.lower())
    keywords = [word for word in all_words if word not in QUERY_STOP_WORDS]
    return keywords or all_words


def _normalize_query_message(message: str) -> str:
    compact = " ".join(message.strip().split())
    if not compact:
        return message

    corrected = []
    for token in compact.split():
        matched = re.match(r"^(\W*)([A-Za-z0-9]+)(\W*)$", token)
        if not matched:
            corrected.append(token)
            continue

        prefix, core, suffix = matched.groups()
        lowered = core.lower()

        replacement = TERM_CORRECTIONS.get(lowered)
        if replacement is None and len(lowered) >= 4:
            close = get_close_matches(lowered, list(FOCUS_TERMS), n=1, cutoff=0.75)
            replacement = close[0] if close else None

        corrected.append(f"{prefix}{replacement or core}{suffix}")

    return " ".join(corrected)


def _prefer_focus_matches(
        search_results: list[dict],
        focus_terms: list[str],
        requested_top_k: int
) -> list[dict]:
    if not search_results or not focus_terms:
        return search_results

    focused = []
    remaining = []
    for result in search_results:
        content = (result.get("content") or "").lower()
        if any(term in content for term in focus_terms):
            focused.append(result)
        else:
            remaining.append(result)

    if not focused:
        return search_results[:requested_top_k]

    return (focused + remaining)[:requested_top_k]


def _prefer_keyword_matches(
        search_results: list[dict],
        query_terms: list[str],
        requested_top_k: int
) -> list[dict]:
    # For single-keyword questions, prefer chunks that explicitly contain the keyword.
    if not search_results or len(query_terms) != 1:
        return search_results

    term = query_terms[0]
    if len(term) < 2:
        return search_results

    matched = []
    remaining = []
    for result in search_results:
        content = (result.get("content") or "").lower()
        metadata = result.get("metadata", {}) or {}
        source = str(metadata.get("source", "")).lower()
        title = str(metadata.get("title", "")).lower()

        if term in content or term in source or term in title:
            matched.append(result)
        else:
            remaining.append(result)

    if not matched:
        return search_results[:requested_top_k]

    return (matched + remaining)[:requested_top_k]


def _prioritize_dominant_source(search_results: list[dict], requested_top_k: int) -> list[dict]:
    if not search_results:
        return []

    buckets: dict[str, list[dict]] = {}
    for result in search_results:
        metadata = result.get("metadata", {}) or {}
        source = str(metadata.get("source", "")).strip()
        if not source:
            continue
        buckets.setdefault(source, []).append(result)

    if not buckets:
        return search_results[:requested_top_k]

    ranked_sources = []
    for source, results in buckets.items():
        ordered = sorted(results, key=lambda item: item.get("score", 0.0), reverse=True)
        score_sum = sum(item.get("score", 0.0) for item in ordered[:3])
        ranked_sources.append((score_sum, len(ordered), source, ordered))

    ranked_sources.sort(key=lambda item: (item[0], item[1]), reverse=True)
    best_score, best_count, best_source, best_results = ranked_sources[0]
    second_score = ranked_sources[1][0] if len(ranked_sources) > 1 else 0.0

    if best_count < 2:
        return search_results[:requested_top_k]

    if second_score > 0 and best_score < second_score * 1.2:
        return search_results[:requested_top_k]

    primary_target = min(len(best_results), max(3, int(requested_top_k * 0.7)))
    prioritized = best_results[:primary_target]
    prioritized.extend(
        result for result in search_results
        if str((result.get("metadata", {}) or {}).get("source", "")).strip() != best_source
    )

    return prioritized[:requested_top_k]


def _clean_context_snippet(text: str, max_chars: int = 1800) -> str:
    snippet = (text or "").strip()
    if not snippet:
        return ""

    # Try to repair common UTF-8-as-Latin1 mojibake found in PDFs.
    try:
        repaired = snippet.encode("latin1", errors="ignore").decode("utf-8", errors="ignore")
        if repaired and len(repaired) >= max(8, int(len(snippet) * 0.6)):
            snippet = repaired
    except Exception:
        pass

    mojibake_fixes = {
        "â€™": "'",
        "â€˜": "'",
        "â€œ": "\"",
        "â€\x9d": "\"",
        "â€“": "-",
        "â€”": "-",
        "Â ": " ",
    }
    for bad, good in mojibake_fixes.items():
        snippet = snippet.replace(bad, good)

    snippet = re.sub(r"[\x00-\x08\x0B-\x1F\x7F]", " ", snippet)
    snippet = re.sub(r"[^\x20-\x7E\n\t]", " ", snippet)
    snippet = re.sub(r"\s+", " ", snippet).strip()
    return snippet[:max_chars]


def _build_structured_context(search_results: list[dict], max_chars: int = 18000) -> str:
    if not search_results:
        return ""

    blocks: list[str] = []
    total = 0

    for idx, result in enumerate(search_results, start=1):
        metadata = result.get("metadata", {}) or {}
        source = str(metadata.get("source", "Unknown"))
        score = float(result.get("score", 0.0))
        chunk_index = metadata.get("chunk_index", 0)
        snippet = _clean_context_snippet(result.get("content", ""), max_chars=1800)
        if not snippet:
            continue

        block = (
            f"[S{idx}]\n"
            f"Source: {source}\n"
            f"Chunk: {chunk_index}\n"
            f"Relevance: {score:.3f}\n"
            f"Content: {snippet}"
        )

        projected = total + len(block) + 2
        if projected > max_chars:
            remaining = max_chars - total
            if remaining < 200:
                break
            block = block[:remaining].rsplit(" ", 1)[0]

        blocks.append(block)
        total += len(block) + 2

        if total >= max_chars:
            break

    return "\n\n".join(blocks)


def _expand_generation_query(query: str, query_terms: list[str]) -> str:
    if len(query_terms) != 1:
        return query

    term = query_terms[0]
    if len(term) < 2:
        return query

    return (
        f"Explain '{term}' in detail. Include definition, core concepts, how it works, "
        f"use cases, benefits, limitations, and practical examples."
    )


@router.post("", response_model=ChatResponse)
async def chat(request: Request, chat_request: ChatRequest):
    """
    Process a chat message and return response based on custom knowledge
    """
    start_time = time.time()

    try:
        model_loader = request.app.state.model_loader
        embedding_service = EmbeddingService(model_loader)
        vector_store = VectorStoreService()
        llm_service = LLMService()

        if _is_greeting(chat_request.message):
            return ChatResponse(
                response="Hi! I can help with your uploaded documents and trained web knowledge. Ask me a specific question when you are ready.",
                sources=[],
                session_id=chat_request.session_id or uuid4(),
                tokens_used=0,
                response_time_ms=int((time.time() - start_time) * 1000)
            )

        normalized_query = _normalize_query_message(chat_request.message)
        query_terms = _extract_query_terms(normalized_query)
        is_single_term_query = len(query_terms) == 1
        requested_top_k = chat_request.top_k or 10
        requested_max_tokens = chat_request.max_tokens
        if is_single_term_query:
            requested_top_k = max(requested_top_k, 10)
            requested_max_tokens = max(requested_max_tokens, 1800)
        elif requested_top_k >= 12:
            requested_max_tokens = max(requested_max_tokens, 2200)

        if _is_local_provider():
            # Smaller local models degrade badly with very large retrieval context.
            requested_top_k = min(requested_top_k, 10)
            requested_max_tokens = min(requested_max_tokens, 1600)

        detailed_mode = requested_max_tokens >= 2200 or requested_top_k >= 12
        search_top_k = requested_top_k
        if detailed_mode:
            search_top_k = min(60, max(requested_top_k * 3, 30))
        elif requested_top_k >= 8:
            search_top_k = min(40, requested_top_k * 2)

        query_embedding = await embedding_service.embed_text(normalized_query)

        search_results = await vector_store.search_all_collections(
            query_embedding=query_embedding,
            top_k=search_top_k
        )
        search_results = _filter_relevant_results(
            search_results=search_results,
            requested_top_k=requested_top_k,
            detailed_mode=detailed_mode
        )
        search_results = _prefer_focus_matches(
            search_results,
            _extract_focus_terms(normalized_query),
            requested_top_k
        )
        search_results = _prefer_keyword_matches(
            search_results,
            query_terms,
            requested_top_k
        )
        search_results = _prioritize_dominant_source(search_results, requested_top_k)

        if not search_results:
            return ChatResponse(
                response="I don't have any information about that in my knowledge base. Please upload relevant documents or train me with web content first.",
                sources=[],
                session_id=chat_request.session_id or uuid4(),
                tokens_used=0,
                response_time_ms=int((time.time() - start_time) * 1000)
            )

        context_budget = 18000
        if _is_local_provider():
            context_budget = settings.local_llm_context_chars
        context = _build_structured_context(search_results, max_chars=context_budget)
        generation_query = _expand_generation_query(normalized_query, query_terms)

        response_text = await llm_service.generate_response(
            query=generation_query,
            context=context,
            temperature=chat_request.temperature,
            max_tokens=requested_max_tokens
        )

        sources = [
            Source(
                document_id=UUID(result['metadata'].get('document_id', str(uuid4()))),
                document_name=result['metadata'].get('source', 'Unknown'),
                chunk_index=result['metadata'].get('chunk_index', 0),
                relevance_score=result.get('score', 0.0),
                content=result['content'][:200] + "..." if len(result['content']) > 200 else result['content']
            )
            for result in search_results
        ]

        response_time_ms = int((time.time() - start_time) * 1000)

        return ChatResponse(
            response=response_text,
            sources=sources,
            session_id=chat_request.session_id or uuid4(),
            tokens_used=len(response_text.split()),  # Approximate
            response_time_ms=response_time_ms
        )

    except Exception as e:
        logger.error(f"Chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def chat_stream(request: Request, chat_request: ChatRequest):
    """
    Stream chat response
    """
    try:
        model_loader = request.app.state.model_loader
        embedding_service = EmbeddingService(model_loader)
        vector_store = VectorStoreService()
        llm_service = LLMService()

        if _is_greeting(chat_request.message):
            async def greeting_generate():
                greeting = "Hi! I can help with your uploaded documents and trained web knowledge. Ask me a specific question when you are ready."
                for word in greeting.split():
                    yield f"data: {word} \n\n"
                yield "data: [DONE]\n\n"

            return StreamingResponse(
                greeting_generate(),
                media_type="text/event-stream"
            )

        normalized_query = _normalize_query_message(chat_request.message)
        query_terms = _extract_query_terms(normalized_query)
        is_single_term_query = len(query_terms) == 1
        requested_top_k = chat_request.top_k or 10
        requested_max_tokens = chat_request.max_tokens
        if is_single_term_query:
            requested_top_k = max(requested_top_k, 10)
            requested_max_tokens = max(requested_max_tokens, 1800)
        elif requested_top_k >= 12:
            requested_max_tokens = max(requested_max_tokens, 2200)

        if _is_local_provider():
            requested_top_k = min(requested_top_k, 10)
            requested_max_tokens = min(requested_max_tokens, 1600)

        detailed_mode = requested_max_tokens >= 2200 or requested_top_k >= 12
        search_top_k = requested_top_k
        if detailed_mode:
            search_top_k = min(60, max(requested_top_k * 3, 30))
        elif requested_top_k >= 8:
            search_top_k = min(40, requested_top_k * 2)

        query_embedding = await embedding_service.embed_text(normalized_query)
        search_results = await vector_store.search_all_collections(
            query_embedding=query_embedding,
            top_k=search_top_k
        )
        search_results = _filter_relevant_results(
            search_results=search_results,
            requested_top_k=requested_top_k,
            detailed_mode=detailed_mode
        )
        search_results = _prefer_focus_matches(
            search_results,
            _extract_focus_terms(normalized_query),
            requested_top_k
        )
        search_results = _prefer_keyword_matches(
            search_results,
            query_terms,
            requested_top_k
        )
        search_results = _prioritize_dominant_source(search_results, requested_top_k)

        context_budget = 18000
        if _is_local_provider():
            context_budget = settings.local_llm_context_chars
        context = _build_structured_context(search_results, max_chars=context_budget)
        generation_query = _expand_generation_query(normalized_query, query_terms)

        async def generate():
            async for chunk in llm_service.generate_response_stream(
                    query=generation_query,
                    context=context,
                    temperature=chat_request.temperature,
                    max_tokens=requested_max_tokens
            ):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(
            generate(),
            media_type="text/event-stream"
        )

    except Exception as e:
        logger.error(f"Stream chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
