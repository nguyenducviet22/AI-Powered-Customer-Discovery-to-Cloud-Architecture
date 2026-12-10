"""Timestamp-grounded requirement extraction with zero-hallucination verification."""

from __future__ import annotations

import json
import re

import openai
from openai import OpenAI
from pydantic import BaseModel, Field

from .schemas import TranscriptSegment, VerifiedRequirement
from .stt import _extract_json_block, call_with_rate_limit_retry, get_llm_client


class _RequirementsBatch(BaseModel):
    requirements: list[VerifiedRequirement] = Field(default_factory=list)


_TIMESTAMP_RE = re.compile(r"^\[\d{2}:\d{2}\s*-\s*\d{2}:\d{2}\]$")


def _normalize_for_match(text: str) -> str:
    """Normalize lowercase, strip punctuation, and collapse whitespace."""
    lowered = text.lower()
    collapsed = re.sub(r"[^\w\s]", " ", lowered)
    return re.sub(r"\s+", " ", collapsed).strip()


def _quote_exists_in_text(quote: str, haystack: str) -> bool:
    """Check whether `quote` appears verbatim (modulo whitespace/punctuation) in `haystack`."""
    if not quote.strip():
        return False
    if quote.strip() in haystack:
        return True
    norm_quote = _normalize_for_match(quote)
    norm_haystack = _normalize_for_match(haystack)
    return bool(norm_quote) and norm_quote in norm_haystack


def _word_overlap_ratio(quote: str, segment_text: str) -> float:
    """Compute fraction of words in `quote` that appear in `segment_text`."""
    quote_words = _normalize_for_match(quote).split()
    if not quote_words:
        return 0.0
    seg_words = set(_normalize_for_match(segment_text).split())
    hits = sum(1 for w in quote_words if w in seg_words)
    return hits / len(quote_words)


def _call_extractor_llm(
    client: OpenAI,
    model: str,
    system_prompt: str,
    user_prompt: str,
) -> _RequirementsBatch:
    """Call LLM with max_tokens=3500, reasoning_effort='low', 429 backoff, and empty-content retry."""
    schema_json = json.dumps(_RequirementsBatch.model_json_schema(), ensure_ascii=False, indent=2)
    full_system_prompt = (
        f"{system_prompt}\n\n"
        "You MUST respond with a single valid JSON object matching this JSON Schema "
        "(no extra prose, no markdown outside JSON):\n"
        f"{schema_json}"
    )
    messages = [
        {"role": "system", "content": full_system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    def _invoke():
        fallback_variants = [
            {"response_format": {"type": "json_object"}, "reasoning_effort": "low"},
            {"response_format": {"type": "json_object"}},
            {"reasoning_effort": "low"},
            {},
        ]
        last_exc: Exception | None = None
        for extra_kwargs in fallback_variants:
            try:
                return client.chat.completions.create(
                    model=model,
                    temperature=0.0,
                    max_tokens=3500,
                    messages=messages,
                    **extra_kwargs,
                )
            except openai.BadRequestError as exc:
                last_exc = exc
        raise last_exc  # type: ignore[misc]

    content: str | None = None
    max_empty_retries = 2
    for empty_attempt in range(max_empty_retries + 1):
        resp = call_with_rate_limit_retry(_invoke, max_retries=3)
        content = resp.choices[0].message.content
        if content and content.strip():
            break
        finish_reason = getattr(resp.choices[0], "finish_reason", None)
        if empty_attempt < max_empty_retries:
            print(
                f"  [Empty LLM response] finish_reason={finish_reason}; "
                f"retrying ({empty_attempt + 1}/{max_empty_retries})...",
                flush=True,
            )

    if not content or not content.strip():
        raise RuntimeError("Empty LLM response for _RequirementsBatch.")

    json_str = _extract_json_block(content)
    return _RequirementsBatch.model_validate_json(json_str)


def extract_verified_requirements(
    segments: list[TranscriptSegment],
    cleaned_transcript_text: str,
    client: OpenAI | None = None,
    model: str | None = None,
) -> list[VerifiedRequirement]:
    """Extract requirements grounded with [MM:SS - MM:SS] timestamps and verbatim source quotes."""
    if not segments or not cleaned_transcript_text.strip():
        return []

    if client is None or model is None:
        client, model = get_llm_client()

    system_prompt = (
        "You are a Cloud Presales Solution Architect extracting atomic requirements from a cleaned "
        "discovery meeting transcript.\n\n"
        "COMPLETENESS & ATOMICITY RULES:\n"
        "1. Scan EVERY segment from [00:00] through the final segment—do NOT stop early or omit "
        "requirements discussed in the closing minutes (such as Multi-AZ, automatic failover, "
        "autoscaling, timeline, or cost optimization).\n"
        "2. Extract EVERY technical component, scale metric, HA/DR mechanism, scaling policy, "
        "security control, and constraint as an INDEPENDENT `VerifiedRequirement` item "
        "(a complete discovery call typically yields 12–18 atomic items).\n"
        "3. ONE TECHNOLOGY / CAPABILITY PER ITEM: NEVER merge distinct technologies or metrics into "
        "one item (e.g. baseline CCU vs peak CCU, MySQL database vs Redis cache/inventory locking, "
        "Kafka message queue, 12 TB media size, object storage, CDN, load balancer, WAF, autoscaling, "
        "and Multi-AZ/failover MUST each be separate items).\n"
        "4. NO DUPLICATES: Do NOT emit two items for the exact same requirement.\n"
        "5. PRESERVE EXACT TECHNICAL KEYWORDS: In each `requirement` statement, preserve exact "
        "service names, acronyms, and domain keywords from the quote (such as `COS`, `VOD`, `TRTC`, "
        "`CSS`, `livestream`, `replay`, `1-on-1`, `multi-bitrate`) instead of replacing them with "
        "generic synonyms.\n\n"
        "STRICT ANTI-HALLUCINATION RULES:\n"
        "6. Every requirement MUST include:\n"
        "   - `timestamp`: exact `[MM:SS - MM:SS]` from the supporting line in the transcript.\n"
        "   - `source_quote`: an EXACT verbatim substring copied directly from `cleaned_transcript_text`.\n"
        "7. Do NOT invent or infer requirements not explicitly stated in the transcript.\n"
        "8. Set `confidence_flag` to 'needs_confirmation' if the supporting segment is uncertain or incomplete."
    )

    user_prompt = (
        "Extract all atomic verified requirements from this timestamped transcript:\n\n"
        f"{cleaned_transcript_text}"
    )

    batch = _call_extractor_llm(
        client=client,
        model=model,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )

    seg_by_ts = {seg.timestamp: seg for seg in segments}
    verified: list[VerifiedRequirement] = []

    for req in batch.requirements:
        quote = req.source_quote.strip()
        ts = req.timestamp.strip()
        matched_seg = seg_by_ts.get(ts)

        if _quote_exists_in_text(quote, cleaned_transcript_text):
            if matched_seg is None:
                for seg in segments:
                    seg_text = seg.cleaned_text or seg.raw_text
                    if _quote_exists_in_text(quote, seg_text):
                        matched_seg = seg
                        ts = seg.timestamp
                        break
        else:
            # Fuzzy word-overlap recovery (>= 70%) against segment at timestamp
            if matched_seg is not None:
                seg_text = (matched_seg.cleaned_text or matched_seg.raw_text).strip()
                if _word_overlap_ratio(quote, seg_text) >= 0.70:
                    quote = seg_text
                else:
                    continue
            else:
                # Try finding a segment with >= 70% word overlap
                best_seg = None
                best_score = 0.0
                for seg in segments:
                    seg_text = (seg.cleaned_text or seg.raw_text).strip()
                    score = _word_overlap_ratio(quote, seg_text)
                    if score > best_score:
                        best_score = score
                        best_seg = seg
                if best_seg is not None and best_score >= 0.70:
                    matched_seg = best_seg
                    ts = best_seg.timestamp
                    quote = (best_seg.cleaned_text or best_seg.raw_text).strip()
                else:
                    continue

        if not _TIMESTAMP_RE.match(ts):
            if matched_seg is not None:
                ts = matched_seg.timestamp
            else:
                continue

        flag = req.confidence_flag
        if matched_seg is not None and matched_seg.confidence_flag == "needs_confirmation":
            flag = "needs_confirmation"

        verified.append(
            VerifiedRequirement(
                category=req.category,
                requirement=req.requirement.strip(),
                timestamp=ts,
                source_quote=quote,
                confidence_flag=flag,
            )
        )

    return verified
