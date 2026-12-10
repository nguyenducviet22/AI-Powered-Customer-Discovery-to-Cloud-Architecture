"""Bounded-loop terminology cleaner for STT transcript segments."""

from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

from openai import OpenAI
from pydantic import BaseModel, Field

from .glossary import DEFAULT_CATALOG_PATH, extract_catalog_terms
from .schemas import TranscriptSegment
from .stt import call_llm_structured, get_llm_client

_KNOWN_ACRONYMS: set[str] = {
    "AI", "API", "APIGW", "APIS", "AZ", "BYOK", "CAM", "CBS", "CCU", "CDN", "CLB",
    "CLS", "COS", "CPU", "CSS", "CVM", "DB", "DDOS", "DMZ", "DR", "DRM", "DSS",
    "EBS", "EC2", "ELK", "ERP", "FAAS", "GB", "GPU", "HA", "HLS", "HR", "HTTP",
    "HTTPS", "IAM", "ID", "IOPS", "IT", "JSON", "JSONB", "K8S", "KMS", "KOL",
    "LLM", "MB", "MFA", "ML", "MYSQL", "NAT", "NLB", "NOSQL", "OK", "OLTP", "OS",
    "OTP", "OWASP", "PCI", "PDF", "PII", "PM", "Q4", "QA", "RAG", "RBAC", "RDBMS",
    "RPO", "RTC", "RTMP", "RTO", "SA", "SAAS", "SCF", "SDK", "SEA", "SIEM", "SLA",
    "SQL", "SSD", "SSL", "SSO", "TB", "TDE", "TDSQL", "TKE", "TLS", "TRTC", "UI",
    "URL", "VM", "VMS", "VN", "VOD", "VPC", "VPN", "WAF", "XSS",
}

_COMMON_STOPWORDS: set[str] = {
    "about", "after", "already", "around", "before", "behind", "between", "could",
    "during", "every", "first", "handle", "having", "issue", "issues", "normal",
    "other", "right", "should", "since", "their", "there", "these", "thing",
    "things", "think", "those", "through", "traffic", "using", "where", "which",
    "while", "would", "without",
}


class _CleanedSegmentPatch(BaseModel):
    index: int = Field(description="Exact 1-based index of the segment.")
    cleaned_text: str = Field(description="Cleaned transcript text for this segment.")
    corrections: list[str] = Field(
        default_factory=list,
        description="Applied corrections in 'before -> after' format.",
    )
    confidence_flag: str = Field(
        default="confirmed",
        description="Must be 'confirmed' or 'needs_confirmation'.",
    )
    uncertainty_note: str | None = Field(
        default=None,
        description="Explanation when confidence_flag is 'needs_confirmation'.",
    )


class _CleanedBatch(BaseModel):
    segments: list[_CleanedSegmentPatch] = Field(default_factory=list)
    needs_another_pass: bool = Field(
        default=False,
        description="True only if another verification pass is needed on ambiguous segments.",
    )


def _has_suspicious_tokens(text: str) -> bool:
    """Detect joined CamelCase typos or garbled non-standard words."""
    return bool(re.search(r"[a-z][A-Z][a-z]", text))


def _is_segment_suspicious(
    text: str,
    known_acronyms: set[str],
    glossary_words: set[str],
) -> bool:
    """Return True if a segment may contain STT typos, garbles, or run-on text."""
    if _has_suspicious_tokens(text):
        return True

    # Long run-on segment without sentence punctuation
    words = text.split()
    if len(words) > 25 and not re.search(r"[.?!]", text):
        return True

    # Check individual tokens for unknown acronyms, garbled orthography, or near-glossary typos
    tokens = re.findall(r"[A-Za-z0-9-]+", text)
    for tok in tokens:
        if len(tok) >= 2 and tok.isupper() and tok not in known_acronyms:
            return True
        low = tok.lower()
        if low in glossary_words or low in _COMMON_STOPWORDS:
            continue
        # Unusual orthography: 'q' without 'u', 3+ repeated chars, or >=16 chars without hyphen
        if re.search(r"q(?!u)", low) and low not in {"sql", "nosql", "faq"}:
            return True
        if re.search(r"(.)\1\1", low) or ("-" not in low and len(low) >= 16):
            return True
        # Near-miss typo against a glossary keyword (e.g. 'objet' vs 'object')
        if len(low) >= 4:
            for gw in glossary_words:
                if len(gw) >= 5 and abs(len(low) - len(gw)) <= 2:
                    ratio = difflib.SequenceMatcher(None, low, gw).ratio()
                    if 0.78 <= ratio < 1.0:
                        return True

    # Known multi-word STT artifacts or spoken expansions of standard cloud/media terms
    if re.search(
        r"\b(?:multi\s+az|multi[\s-]+transcoding|video[\s-]+on[\s-]+demand|one[\s-]+on[\s-]+one)\b",
        text,
        flags=re.IGNORECASE,
    ):
        return True

    return False


def clean_transcript_segments(
    segments: list[TranscriptSegment],
    catalog_path: str | Path = DEFAULT_CATALOG_PATH,
    max_iterations: int = 2,
    client: OpenAI | None = None,
    model: str | None = None,
) -> list[TranscriptSegment]:
    """Clean STT terminology errors in a bounded loop (max_iterations <= 2).

    Pre-filters clean segments in Python to save LLM tokens; only suspicious
    segments (with 1 preceding context segment) are sent to the LLM.
    """
    if not segments:
        return []

    bounded_iters = max(1, min(max_iterations, 2))
    glossary_terms = extract_catalog_terms(catalog_path=catalog_path, include_keywords=True)
    glossary_str = ", ".join(glossary_terms)

    known_acronyms = set(_KNOWN_ACRONYMS)
    glossary_words: set[str] = set()
    for term in glossary_terms:
        for part in re.findall(r"[A-Za-z0-9]+", term):
            if part.isupper() and len(part) >= 2:
                known_acronyms.add(part)
            glossary_words.add(part.lower())

    working = [seg.model_copy(deep=True) for seg in segments]
    suspect_indices: set[int] = set()
    for seg in working:
        if _is_segment_suspicious(seg.raw_text, known_acronyms, glossary_words):
            suspect_indices.add(seg.index)
        else:
            seg.cleaned_text = seg.raw_text
            seg.confidence_flag = "confirmed"

    if not suspect_indices:
        return working

    if client is None or model is None:
        client, model = get_llm_client()

    system_prompt = (
        "You are a Cloud Technical Transcript Editor for Tencent Cloud Pre-Sales discovery calls.\n"
        "Your job is to fix Speech-to-Text (STT) transcription errors in the target English segments "
        "using the provided domain glossary and the preceding context segment.\n\n"
        "RULES:\n"
        "1. Fix clear STT typos/mishearings and normalize spoken cloud/media shorthand "
        "(examples: 'objet storage' -> 'object storage', 'CompletelyFreezes' -> 'completely freezes', "
        "'BBC' -> 'VPC', 'multi AZ' -> 'Multi-AZ', 'one-on-one' -> '1-on-1', "
        "'multi transcoding' -> 'multi-bitrate transcoding', "
        "'video-on-demand' -> 'video-on-demand (VOD)' when not already abbreviated).\n"
        "2. For garbled syllable bursts (e.g. 'Kafkaillance Aqfka Aqqivelant') where the intended "
        "glossary term is unmistakable from adjacent words in the same sentence, normalize to the "
        "clean phrase or remove duplicate garbled artifacts without altering the speaker's meaning.\n"
        "3. ANTI-HALLUCINATION GUARDRAIL: If a phrase is garbled or missing context and CANNOT be "
        "confidently resolved from the glossary or adjacent sentences (especially numbers, budgets, "
        "timelines, or SLA targets), DO NOT guess or invent values. Keep the original text intact, "
        "set confidence_flag to 'needs_confirmation', and explain why in uncertainty_note.\n"
        "4. PRESERVE ORIGINAL TECHNICAL TERMS: Only fix typos, joined words, and garbled audio spans. "
        "Strictly preserve every accurate technical term already present in `raw_text` "
        "(e.g. `Redis`, `MySQL`, `overselling`, `Multi-AZ`, `WAF`, `CDN`, `Kubernetes`, `Kafka`); "
        "NEVER summarize, paraphrase, or rewrite sentences in a way that drops original terms.\n"
        "5. Preserve all numbers, metrics, and requirements faithfully. Record every change in `corrections`.\n"
        "6. Return cleaned patches ONLY for segments where `role` is 'target'."
    )

    active_indices = sorted(suspect_indices)
    idx_to_pos = {seg.index: pos for pos, seg in enumerate(working)}

    for iteration in range(1, bounded_iters + 1):
        include_positions: set[int] = set()
        for idx in active_indices:
            pos = idx_to_pos[idx]
            include_positions.add(pos)
            if pos > 0:
                include_positions.add(pos - 1)

        payload = []
        for pos in sorted(include_positions):
            seg = working[pos]
            payload.append(
                {
                    "index": seg.index,
                    "role": "target" if seg.index in active_indices else "context_only",
                    "timestamp": seg.timestamp,
                    "raw_text": seg.raw_text,
                    "current_text": seg.cleaned_text or seg.raw_text,
                }
            )

        user_prompt = (
            f"Pass {iteration} of {bounded_iters}.\n"
            f"Domain Glossary:\n{glossary_str}\n\n"
            f"Segments to review:\n{json.dumps(payload, ensure_ascii=False, indent=2)}"
        )

        batch = call_llm_structured(
            client=client,
            model=model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_cls=_CleanedBatch,
            temperature=0.0,
        )

        patch_by_idx = {p.index: p for p in batch.segments}
        next_active: list[int] = []

        for idx in active_indices:
            seg = working[idx_to_pos[idx]]
            patch = patch_by_idx.get(seg.index)
            if patch is None:
                continue

            cleaned = patch.cleaned_text.strip() or seg.raw_text
            flag = (
                "needs_confirmation"
                if patch.confidence_flag == "needs_confirmation"
                else "confirmed"
            )
            note = patch.uncertainty_note.strip() if patch.uncertainty_note else None
            if flag == "needs_confirmation" and not note:
                note = "Ambiguous or garbled STT segment; requires human confirmation."

            seg.cleaned_text = cleaned
            existing_corr = set(seg.corrections)
            for corr in patch.corrections:
                c = corr.strip()
                if c and c not in existing_corr:
                    seg.corrections.append(c)
                    existing_corr.add(c)
            seg.confidence_flag = flag
            seg.uncertainty_note = note

            if flag == "needs_confirmation" or _has_suspicious_tokens(cleaned):
                next_active.append(seg.index)

        if not batch.needs_another_pass or not next_active:
            break
        active_indices = next_active

    return working
