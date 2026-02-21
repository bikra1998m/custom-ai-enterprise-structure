"""
LLM Service
- Supports local model inference plus OpenAI, Anthropic, and Ollama providers
- Falls back to template-based response generation if provider is unavailable
"""
import asyncio
import logging
import re
import threading
from collections import Counter
from typing import AsyncGenerator, Optional

import httpx
import torch
from transformers import AutoConfig, AutoModelForCausalLM, AutoModelForSeq2SeqLM, AutoTokenizer

from app.core.config import settings

logger = logging.getLogger(__name__)

GENERIC_STOP_WORDS = {
    "a", "an", "the", "is", "are", "to", "of", "in", "on", "for", "and",
    "or", "with", "what", "how", "why", "when", "where", "who", "does",
    "do", "did", "can", "could", "would", "should", "please", "tell",
    "me", "about", "work", "works", "working", "from", "that", "this",
    "these", "those", "into", "their", "there", "here", "also", "using",
    "used", "use", "have", "has", "had", "within", "without", "under",
    "over", "more", "most", "very", "like", "such"
}


class LLMService:
    """
    LLM Service for generating responses.
    """
    _local_model = None
    _local_tokenizer = None
    _local_is_encoder_decoder = None
    _local_lock = threading.Lock()

    def __init__(self):
        self.provider = (settings.llm_provider or "local").strip().lower()
        self.system_prompt = (
            "You are CustomAI, an enterprise knowledge assistant.\n"
            "Answer naturally and professionally, like a real AI assistant.\n"
            "Use only facts supported by the provided context snippets.\n"
            "If context is insufficient, state that clearly and say what is missing.\n"
            "Never output gibberish, encoding artifacts, or raw parser noise.\n"
            "Do not invent facts."
        )

    async def generate_response(
            self,
            query: str,
            context: str,
            temperature: float = 0.7,
            max_tokens: int = 1024
    ) -> str:
        """
        Generate a response based on query and context.

        For 8GB RAM systems, this uses a simple extraction approach.
        Replace with actual LLM API call for better quality.
        """
        if not context.strip():
            return "I don't have any information about that in my knowledge base."

        try:
            if self.provider == "local":
                response = await self._generate_local_response(query, context, temperature, max_tokens)
                return self._clean_response_text(response)
            if self.provider == "openai":
                response = await self._generate_openai_response(query, context, temperature, max_tokens)
                return self._clean_response_text(response)
            if self.provider == "anthropic":
                response = await self._generate_anthropic_response(query, context, temperature, max_tokens)
                return self._clean_response_text(response)
            if self.provider == "ollama":
                response = await self._generate_ollama_response(query, context, temperature, max_tokens)
                return self._clean_response_text(response)
        except Exception as e:
            logger.warning(
                "LLM provider '%s' failed (%s). Falling back to template responder.",
                self.provider,
                e
            )

        response = self._generate_simple_response(query, context, max_tokens=max_tokens)

        return self._clean_response_text(response)

    def _build_user_prompt(self, query: str, context: str) -> str:
        return (
            "You are given context snippets tagged as [S1], [S2], etc.\n"
            "Use those snippets to answer the user's question in depth.\n\n"
            "Response rules:\n"
            "1. Start with a direct answer.\n"
            "2. Then provide structured detail with clear headings and bullet points.\n"
            "3. For short/one-word queries, expand with definition, working, key concepts, use cases, and limitations.\n"
            "4. Cite supporting snippets inline as [S#].\n"
            "5. If context is missing details, explicitly say what is not available.\n\n"
            f"User question:\n{query}\n\n"
            f"Retrieved context:\n{context}\n\n"
            "Return a detailed, readable answer."
        )

    async def _generate_openai_response(
            self,
            query: str,
            context: str,
            temperature: float,
            max_tokens: int
    ) -> str:
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")

        payload = {
            "model": settings.openai_model,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": self._build_user_prompt(query, context)}
            ],
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        headers = {
            "Authorization": f"Bearer {settings.openai_api_key}",
            "Content-Type": "application/json"
        }

        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(
                f"{settings.openai_base_url.rstrip('/')}/chat/completions",
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            data = response.json()

        content = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
        if not content:
            raise RuntimeError("OpenAI returned empty response")
        return content

    async def _generate_anthropic_response(
            self,
            query: str,
            context: str,
            temperature: float,
            max_tokens: int
    ) -> str:
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not configured")

        payload = {
            "model": settings.anthropic_model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "system": self.system_prompt,
            "messages": [
                {"role": "user", "content": self._build_user_prompt(query, context)}
            ]
        }
        headers = {
            "x-api-key": settings.anthropic_api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }

        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(
                f"{settings.anthropic_base_url.rstrip('/')}/messages",
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            data = response.json()

        content_blocks = data.get("content", [])
        text_parts = [block.get("text", "") for block in content_blocks if block.get("type") == "text"]
        content = "\n".join(part.strip() for part in text_parts if part.strip()).strip()
        if not content:
            raise RuntimeError("Anthropic returned empty response")
        return content

    async def _generate_ollama_response(
            self,
            query: str,
            context: str,
            temperature: float,
            max_tokens: int
    ) -> str:
        num_predict = min(max_tokens, max(256, settings.ollama_num_predict))
        payload = {
            "model": settings.ollama_model,
            "stream": False,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": self._build_user_prompt(query, context)}
            ],
            "options": {
                "temperature": temperature,
                "num_ctx": settings.ollama_num_ctx,
                "num_predict": num_predict,
                "top_p": settings.ollama_top_p,
                "top_k": settings.ollama_top_k,
                "repeat_penalty": settings.ollama_repeat_penalty
            }
        }

        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            response = await client.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/chat",
                json=payload
            )
            response.raise_for_status()
            data = response.json()

        content = data.get("message", {}).get("content", "").strip()
        if not content:
            raise RuntimeError("Ollama returned empty response")
        return content

    def _build_local_prompt(self, query: str, context: str, is_encoder_decoder: bool) -> str:
        trimmed_context = context[:settings.local_llm_context_chars]
        if is_encoder_decoder:
            return (
                "You are an enterprise knowledge assistant.\n"
                "Answer in clear English using ONLY the provided context.\n"
                "If the context is insufficient, say that clearly.\n"
                "Do not output random symbols or unrelated text.\n\n"
                f"Question:\n{query}\n\n"
                f"Context excerpts:\n{trimmed_context}\n\n"
                "Answer with clear bullet points:"
            )

        return (
            "System:\n"
            "You are an enterprise AI assistant. Respond in clean, professional English. "
            "Use only the provided context. If information is missing, clearly say so.\n\n"
            "User:\n"
            f"Question: {query}\n\n"
            f"Context:\n{trimmed_context}\n\n"
            "Write a complete, concise answer with key points.\n\n"
            "Assistant:\n"
        )

    @classmethod
    def _get_local_model(cls):
        if cls._local_model is not None and cls._local_tokenizer is not None:
            return cls._local_tokenizer, cls._local_model, bool(cls._local_is_encoder_decoder)

        with cls._local_lock:
            if cls._local_model is None or cls._local_tokenizer is None:
                model_name = settings.local_llm_model
                logger.info("Loading local LLM model: %s", model_name)
                config = AutoConfig.from_pretrained(
                    model_name,
                    cache_dir=settings.models_path
                )
                cls._local_tokenizer = AutoTokenizer.from_pretrained(
                    model_name,
                    cache_dir=settings.models_path
                )
                cls._local_is_encoder_decoder = bool(getattr(config, "is_encoder_decoder", False))

                if cls._local_is_encoder_decoder:
                    cls._local_model = AutoModelForSeq2SeqLM.from_pretrained(
                        model_name,
                        cache_dir=settings.models_path
                    )
                else:
                    cls._local_model = AutoModelForCausalLM.from_pretrained(
                        model_name,
                        cache_dir=settings.models_path
                    )

                if cls._local_tokenizer.pad_token_id is None:
                    cls._local_tokenizer.pad_token = cls._local_tokenizer.eos_token

                cls._local_model.eval()
                for param in cls._local_model.parameters():
                    param.requires_grad = False
                logger.info("Local LLM model loaded: %s", model_name)

        return cls._local_tokenizer, cls._local_model, bool(cls._local_is_encoder_decoder)

    def _generate_local_response_sync(
            self,
            query: str,
            context: str,
            temperature: float,
            max_tokens: int
    ) -> str:
        tokenizer, model, is_encoder_decoder = self._get_local_model()

        prompt = self._build_local_prompt(query, context, is_encoder_decoder=is_encoder_decoder)
        tokenizer_max = getattr(tokenizer, "model_max_length", settings.local_llm_input_tokens)
        if not isinstance(tokenizer_max, int) or tokenizer_max <= 0 or tokenizer_max > 100000:
            tokenizer_max = settings.local_llm_input_tokens

        input_max_tokens = min(tokenizer_max, settings.local_llm_input_tokens)
        model_inputs = tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=input_max_tokens
        )

        max_new_tokens = max(64, min(max_tokens, settings.local_llm_max_new_tokens))
        generation_kwargs = {
            "max_new_tokens": max_new_tokens,
            "do_sample": False,
            "num_beams": 4,
            "early_stopping": True,
            "repetition_penalty": 1.2,
            "no_repeat_ngram_size": 3,
            "pad_token_id": tokenizer.pad_token_id
        }

        with torch.no_grad():
            output_ids = model.generate(**model_inputs, **generation_kwargs)

        if is_encoder_decoder:
            decoded_ids = output_ids[0]
        else:
            prompt_length = model_inputs["input_ids"].shape[-1]
            decoded_ids = output_ids[0][prompt_length:]

        text = tokenizer.decode(
            decoded_ids,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=True
        ).strip()
        text = self._clean_generated_text(text)
        if not text:
            raise RuntimeError("Local model returned empty response")
        if len(text.split()) < 20:
            raise RuntimeError("Local model returned too-short answer")
        if max_tokens >= 1400 and len(text.split()) < 60:
            raise RuntimeError("Local model returned insufficient detail")
        if self._is_low_quality_generated_text(text):
            raise RuntimeError("Local model generated low-quality output")
        return text

    async def _generate_local_response(
            self,
            query: str,
            context: str,
            temperature: float,
            max_tokens: int
    ) -> str:
        return await asyncio.to_thread(
            self._generate_local_response_sync,
            query,
            context,
            temperature,
            max_tokens
        )

    def _clean_generated_text(self, text: str) -> str:
        cleaned = text.strip()
        cleaned = re.sub(r"^(answer|detailed answer)\s*[:\-]\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def _clean_response_text(self, text: str) -> str:
        cleaned = text or ""
        replacements = {
            "â€™": "'",
            "â€˜": "'",
            "â€œ": "\"",
            "â€\x9d": "\"",
            "â€“": "-",
            "â€”": "-",
            "Â ": " ",
            "â": "'",
            "â": "'",
            "â": "\"",
            "â": "\"",
            "â": "-",
            "â": "-",
        }
        for bad, good in replacements.items():
            cleaned = cleaned.replace(bad, good)

        cleaned = re.sub(r"[\x00-\x08\x0B-\x1F\x7F]", " ", cleaned)
        cleaned = re.sub(r"\s+\n", "\n", cleaned)
        cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
        return cleaned.strip()

    def _is_low_quality_generated_text(self, text: str) -> bool:
        if len(text) < 30:
            return True

        words = re.findall(r"\S+", text)
        if len(words) < 5:
            return True

        lowered = text.lower()
        mojibake_markers = ("ð", "ñ", "ã", "â", "�")
        if sum(lowered.count(marker) for marker in mojibake_markers) >= 3:
            return True

        token_words = [
            re.sub(r"[^a-z0-9]+", "", token.lower())
            for token in words
        ]
        token_words = [token for token in token_words if token]
        if len(token_words) >= 8:
            most_common = Counter(token_words).most_common(1)[0][1]
            if most_common / len(token_words) >= 0.35:
                return True

        latin_letters = len(re.findall(r"[A-Za-z]", text))
        non_ascii_chars = len(re.findall(r"[^\x00-\x7F]", text))
        if latin_letters < 10 and non_ascii_chars > max(8, latin_letters * 2):
            return True

        if re.search(r"(.)\1{7,}", text):
            return True

        return False

    def _generate_simple_response(self, query: str, context: str, max_tokens: int = 1024) -> str:
        """
        Simple template-based response generation.
        Replace with actual LLM for production use.
        """
        query_words = self._extract_query_terms(query)
        query_is_single_term = len(query_words) == 1
        single_query_term = next(iter(query_words)) if query_is_single_term else ""
        candidates = self._extract_candidates(context)
        detailed_mode = max_tokens >= 1800
        query_is_flow = any(term in query_words for term in {"flow", "process", "steps", "saml", "oidc"})
        focus_terms = [
            term for term in ("saml", "oidc", "sso", "oauth", "acs", "assertion")
            if term in query_words
        ]
        max_sentences, max_words, max_chars = self._resolve_detail_limits(max_tokens)
        target_sentences = max_sentences if detailed_mode else min(max_sentences, 4)

        scored = []
        sql_query_terms = {"sql", "schema", "table", "column", "ddl", "query", "database"}
        query_is_sql = any(term in query_words for term in sql_query_terms)

        for sentence in candidates:
            if not query_is_sql and self._looks_like_sql_schema(sentence):
                continue
            if self._is_code_or_config_noise(sentence):
                continue

            sentence_lower = sentence.lower()
            sentence_terms = set(re.findall(r"[a-z0-9]+", sentence.lower()))
            overlap = self._count_term_variant_matches(query_words, sentence_terms, sentence_lower)
            if overlap == 0:
                continue

            flow_bonus = 2 if query_is_flow and "->" in sentence else 0
            focus_bonus = 2 if (not focus_terms or any(term in sentence_terms for term in focus_terms)) else -2
            # Prefer concise, human-readable sentences over long raw dumps.
            length_penalty = max(0, (len(sentence) - 220) // 45)
            score = (overlap * 3) + flow_bonus + focus_bonus - length_penalty
            scored.append((score, sentence))

        if not scored:
            # If semantic retrieval found context but exact word overlap is low,
            # return top cleaned candidates instead of empty reply.
            if query_is_single_term:
                single_term_matches = []
                for sentence in candidates:
                    sentence_lower = sentence.lower()
                    sentence_terms = set(re.findall(r"[a-z0-9]+", sentence_lower))
                    if self._contains_term_variant(single_query_term, sentence_terms, sentence_lower):
                        single_term_matches.append(sentence)

                if single_term_matches:
                    scored = [(0, sentence) for sentence in single_term_matches[:max(4, max_sentences)]]
                else:
                    return "I don't have information about that in my knowledge base."
            elif candidates:
                scored = [(0, sentence) for sentence in candidates[:max(3, max_sentences)]]
            else:
                return "I don't have information about that in my knowledge base."

        if len(scored) < target_sentences:
            seen_scored = {sentence for _, sentence in scored}
            anchor_terms = self._derive_anchor_terms(scored, query_words)
            supplemental_terms = set(focus_terms).union(anchor_terms).union(
                {"issuer", "audience", "recipient", "replay", "logout", "session", "idp", "signature", "assertion"}
            )

            for sentence in candidates:
                if sentence in seen_scored:
                    continue
                if self._is_code_or_config_noise(sentence):
                    continue
                if not query_is_sql and self._looks_like_sql_schema(sentence):
                    continue

                sentence_lower = sentence.lower()
                sentence_terms = set(re.findall(r"[a-z0-9]+", sentence_lower))
                has_query_overlap = self._has_any_term_variant_match(query_words, sentence_terms, sentence_lower)
                has_anchor_overlap = self._has_any_term_variant_match(anchor_terms, sentence_terms, sentence_lower)
                has_focus_overlap = bool(supplemental_terms.intersection(sentence_terms))

                if query_is_single_term and not self._contains_term_variant(
                        single_query_term,
                        sentence_terms,
                        sentence_lower
                ):
                    continue

                if focus_terms and not has_focus_overlap:
                    continue

                if not query_is_single_term and not has_query_overlap and not has_anchor_overlap:
                    continue

                supplemental_score = (2 if has_query_overlap else 0) + (1 if has_anchor_overlap else 0) - 1
                scored.append((supplemental_score, sentence))
                seen_scored.add(sentence)
                if len(scored) >= max(target_sentences * 3, 18):
                    break

        scored.sort(key=lambda x: x[0], reverse=True)

        top_sentences = []
        seen = set()
        for _, sentence in scored:
            formatted = self._format_sentence(sentence, max_words=max_words, max_chars=max_chars)
            if len(formatted) < 35:
                continue

            key = formatted.lower()
            if key in seen:
                continue

            seen.add(key)
            top_sentences.append(formatted)
            if len(top_sentences) >= target_sentences:
                break

        if not top_sentences:
            return "I don't have information about that in my knowledge base."

        if query_is_flow:
            top_sentences = self._expand_flow_sentences(
                lines=top_sentences,
                max_sentences=max_sentences,
                max_words=max_words,
                max_chars=max_chars
            )

        if detailed_mode and len(top_sentences) >= 6:
            overview = top_sentences[:2]
            detail_points = top_sentences[2:]
            response = "Based on the information in my knowledge base, here is a detailed answer:\n\n"
            response += "Overview:\n"
            response += "\n".join([f"- {line}" for line in overview])
            response += "\n\nKey details:\n"
            response += "\n".join([f"- {line}" for line in detail_points])
        else:
            response = "Based on the information in my knowledge base:\n\n"
            response += "\n".join([f"- {line}" for line in top_sentences])

        return response

    def _extract_query_terms(self, query: str) -> set[str]:
        words = re.findall(r"[a-z0-9]+", query.lower())
        stop_words = {
            *GENERIC_STOP_WORDS
        }
        terms = {w for w in words if w not in stop_words}
        return terms or set(words)

    def _extract_candidates(self, context: str) -> list[str]:
        normalized = self._normalize_text(context)

        raw_parts = re.split(
            r"(?=\b\d+[.)]\s)|(?<=[.!?;:])\s+|\s+[|]\s+|\s+[+]\s+",
            normalized
        )

        cleaned = []
        for part in raw_parts:
            sentence = part.strip()
            if not sentence:
                continue

            sentence = re.sub(r"^source:\s*", "", sentence, flags=re.IGNORECASE)
            sentence = re.sub(r"^[\-*\d)\(\s]+", "", sentence)
            sentence = re.sub(r"\s*#{1,6}\s*", " ", sentence)
            sentence = re.sub(r"\*{2,}", " ", sentence)
            sentence = sentence.replace("\\", " ")
            sentence = re.sub(r"\s*->\s*", " -> ", sentence)
            sentence = re.sub(r"\s+", " ", sentence).strip()

            if len(sentence) < 22:
                continue

            if sentence.endswith("?") and len(sentence.split()) < 16:
                continue

            alpha_count = len(re.findall(r"[A-Za-z]", sentence))
            if alpha_count < 8:
                continue

            if self._is_code_or_config_noise(sentence):
                continue

            cleaned.append(sentence)

        deduped = []
        seen = set()
        for sentence in cleaned:
            key = sentence.lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(sentence)

        return deduped

    def _normalize_text(self, text: str) -> str:
        normalized = text.replace("\r", " ").replace("\n", " ")

        replacements = {
            "\u2192": "->",
            "\u2022": " ",
            "\u25cb": " ",
            "\u2705": " ",
            "\u00a0": " ",
        }
        for src, dst in replacements.items():
            normalized = normalized.replace(src, dst)

        normalized = normalized.replace("->", " -> ")

        # Drop remaining non-ascii artifacts from OCR/PDF extraction.
        normalized = normalized.encode("ascii", "ignore").decode("ascii")
        normalized = re.sub(r"\s+", " ", normalized).strip()
        return normalized

    def _format_sentence(self, sentence: str, max_words: int, max_chars: int) -> str:
        cleaned = sentence.strip(" .")
        cleaned = re.sub(r"\s*#{1,6}\s*", " ", cleaned)
        cleaned = re.sub(r"\*{2,}", " ", cleaned)
        cleaned = cleaned.replace("\\", " ")

        if "->" in cleaned:
            steps = [
                step.strip(" .,-")
                for step in cleaned.split("->")
                if step.strip(" .,-")
            ]
            if len(steps) >= 2:
                cleaned = " -> ".join(steps[:6])

        cleaned = re.sub(r"\s+", " ", cleaned)
        cleaned = re.sub(r"\b(and|or)\s+\1\b", r"\1", cleaned, flags=re.IGNORECASE)

        return self._truncate_sentence(cleaned, max_words=max_words, max_chars=max_chars)

    def _truncate_sentence(self, sentence: str, max_words: int, max_chars: int) -> str:
        words = sentence.split()
        if len(words) > max_words:
            sentence = " ".join(words[:max_words]).rstrip(" ,.;:") + "..."

        if len(sentence) > max_chars:
            sentence = sentence[:max_chars].rsplit(" ", 1)[0].rstrip(" ,.;:") + "..."

        return sentence

    def _resolve_detail_limits(self, max_tokens: int) -> tuple[int, int, int]:
        if max_tokens >= 3200:
            return 14, 80, 520
        if max_tokens >= 2600:
            return 12, 72, 460
        if max_tokens >= 2200:
            return 10, 64, 400
        if max_tokens >= 1800:
            return 8, 54, 340
        if max_tokens >= 1400:
            return 6, 46, 300
        if max_tokens >= 900:
            return 4, 38, 250
        return 3, 34, 220

    def _derive_anchor_terms(self, scored: list[tuple[int, str]], query_words: set[str]) -> set[str]:
        if not scored:
            return set()

        counts: Counter[str] = Counter()
        for _, sentence in scored[:6]:
            for term in re.findall(r"[a-z0-9]+", sentence.lower()):
                if len(term) < 4:
                    continue
                if term in query_words or term in GENERIC_STOP_WORDS:
                    continue
                counts[term] += 1

        return {term for term, _ in counts.most_common(10)}

    def _contains_term_variant(self, term: str, sentence_terms: set[str], sentence_lower: str) -> bool:
        if not term:
            return False

        if len(term) < 4:
            return term in sentence_terms

        if term in sentence_terms:
            return True

        if term in sentence_lower:
            return True

        for candidate in sentence_terms:
            if len(candidate) < 4:
                continue
            if candidate.startswith(term) or term.startswith(candidate):
                return True

        return False

    def _count_term_variant_matches(self, terms: set[str], sentence_terms: set[str], sentence_lower: str) -> int:
        count = 0
        for term in terms:
            if self._contains_term_variant(term, sentence_terms, sentence_lower):
                count += 1
        return count

    def _has_any_term_variant_match(self, terms: set[str], sentence_terms: set[str], sentence_lower: str) -> bool:
        if not terms:
            return False
        return self._count_term_variant_matches(terms, sentence_terms, sentence_lower) > 0

    def _expand_flow_sentences(
            self,
            lines: list[str],
            max_sentences: int,
            max_words: int,
            max_chars: int
    ) -> list[str]:
        flow_line = next((line for line in lines if "->" in line), None)
        if not flow_line:
            return lines[:max_sentences]

        steps = [step.strip(" .,-") for step in flow_line.split("->") if step.strip(" .,-")]
        if len(steps) < 2:
            return lines[:max_sentences]

        expanded = ["SAML flow summary:"]
        step_number = 1
        for step in steps:
            if step_number > max_sentences - 1:
                break
            if step.lower() in {"saml", "oidc", "sso"} and len(steps) > 2:
                continue
            expanded.append(
                self._truncate_sentence(
                    self._describe_flow_step(step, step_number),
                    max_words=max_words,
                    max_chars=max_chars
                )
            )
            step_number += 1

        lowered_expanded = " ".join(expanded).lower()
        if "saml" in flow_line.lower() and step_number <= max_sentences - 1:
            if "mapped to an active local user account" not in lowered_expanded:
                expanded.append(
                    self._truncate_sentence(
                        f"Step {step_number}: The validated SAML subject is mapped to an active local user account.",
                        max_words=max_words,
                        max_chars=max_chars
                    )
                )
                step_number += 1

        if "saml" in flow_line.lower() and step_number <= max_sentences - 1:
            if "local authenticated session is created" not in lowered_expanded:
                expanded.append(
                    self._truncate_sentence(
                        f"Step {step_number}: After mapping succeeds, a local authenticated session is created for the user.",
                        max_words=max_words,
                        max_chars=max_chars
                    )
                )

        return expanded[:max_sentences]

    def _describe_flow_step(self, step: str, index: int) -> str:
        lower = step.lower()

        if "sp initiated" in lower:
            description = "The service provider starts an SP-initiated login request."
        elif "acs" in lower and "response" in lower:
            description = "The ACS endpoint receives the SAML response from the identity provider."
        elif "signature" in lower or "opensaml" in lower:
            description = "The system validates signature, issuer/audience, timing, and replay protection checks."
        elif "map subject" in lower or ("subject" in lower and "map" in lower):
            description = "The SAML subject is mapped to an active local user account."
        elif "build session" in lower or "session" in lower:
            description = "A local authenticated session is created for the mapped user."
        elif "logout" in lower:
            description = "Logout clears the local session and applies protocol-specific logout handling."
        else:
            description = step

        return f"Step {index}: {description}"

    def _is_code_or_config_noise(self, sentence: str) -> bool:
        lower = sentence.lower()
        code_markers = (
            "import ",
            "class ",
            "public ",
            "private ",
            "protected ",
            "if (",
            "else if",
            "return;",
            "sendredirect(",
            "modes.",
            "create table",
            "insert into",
            "primary key",
            "setattribute(",
            "resolvelocaluserid(",
            "propertyreader.",
        )
        if any(marker in lower for marker in code_markers):
            return True

        if "[edit]" in lower:
            return True

        if lower.startswith("from wikipedia, the free encyclopedia"):
            return True

        if "/wiki/" in lower and ("[" in sentence or "](" in sentence):
            return True

        if re.search(
                r"\b(?:string|integer|long|uuid|map|list|boolean|int|double|float)\s+[A-Za-z_][A-Za-z0-9_]*\s*=",
                lower
        ):
            return True

        if re.search(r"\b[A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*\([^)]*\)\s*;?$", sentence):
            return True

        if ";" in sentence and "(" in sentence and ")" in sentence:
            return True

        if ";" in sentence and re.search(r"[A-Za-z_][A-Za-z0-9_]*\s*=", sentence):
            return True

        symbol_count = len(re.findall(r"[{}();=<>\[\]]", sentence))
        word_count = max(1, len(sentence.split()))
        return symbol_count >= 6 and (symbol_count / word_count) > 0.18

    def _looks_like_sql_schema(self, sentence: str) -> bool:
        lower = sentence.lower()
        schema_markers = (
            "create table",
            "primary key",
            "foreign key",
            "auto_increment",
            "not null",
            "varchar(",
            "bigint",
            "int ",
            "tbl"
        )
        return any(marker in lower for marker in schema_markers)

    async def generate_response_stream(
            self,
            query: str,
            context: str,
            temperature: float = 0.7,
            max_tokens: int = 1024
    ) -> AsyncGenerator[str, None]:
        """
        Stream response generation.

        For actual streaming, integrate with streaming-capable LLM APIs.
        """
        response = await self.generate_response(
            query=query,
            context=context,
            temperature=temperature,
            max_tokens=max_tokens
        )

        # Simulate streaming by yielding words
        words = response.split()
        for word in words:
            yield word + " "


class OpenAILLMService(LLMService):
    """
    OpenAI-based LLM Service.

    Uncomment and configure for production use with OpenAI.
    """

    def __init__(self, api_key: Optional[str] = None):
        super().__init__()
        self.api_key = api_key
        # self.client = OpenAI(api_key=api_key)

    async def generate_response(
            self,
            query: str,
            context: str,
            temperature: float = 0.7,
            max_tokens: int = 1024
    ) -> str:
        """Generate response using OpenAI API"""
        # Uncomment for production:
        #
        # messages = [
        #     {"role": "system", "content": self.system_prompt},
        #     {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {query}"}
        # ]
        #
        # response = await self.client.chat.completions.create(
        #     model="gpt-3.5-turbo",
        #     messages=messages,
        #     temperature=temperature,
        #     max_tokens=max_tokens
        # )
        #
        # return response.choices[0].message.content

        return await super().generate_response(query, context, temperature, max_tokens)
