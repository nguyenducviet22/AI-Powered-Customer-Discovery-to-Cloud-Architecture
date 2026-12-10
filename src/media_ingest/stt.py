"""Groq Whisper STT transcription and OpenAI-compatible LLM client helpers."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar
from urllib.parse import urlparse

import openai
from openai import OpenAI
from pydantic import BaseModel

from .audio import prepare_audio_for_stt
from .glossary import DEFAULT_CATALOG_PATH, build_whisper_prompt
from .schemas import TranscriptSegment

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
STT_MODEL = "whisper-large-v3"

DEFAULT_LLM_BASE_URL = GROQ_BASE_URL
DEFAULT_LLM_MODEL = "openai/gpt-oss-120b"

T = TypeVar("T", bound=BaseModel)


def format_mm_ss(seconds: float) -> str:
    """Format seconds as MM:SS."""
    total_sec = max(0, int(round(seconds)))
    minutes, secs = divmod(total_sec, 60)
    return f"{minutes:02d}:{secs:02d}"


def get_llm_client() -> tuple[OpenAI, str]:
    """Initialize OpenAI-compatible LLM client for cleaning & extraction.

    Defaults to Groq (`openai/gpt-oss-120b`) using GROQ_API_KEY, and supports
    overrides via OPENAI_BASE_URL, OPENAI_API_KEY, and OPENAI_MODEL.
    """
    base_url = os.getenv("OPENAI_BASE_URL", "").strip() or DEFAULT_LLM_BASE_URL
    model = os.getenv("OPENAI_MODEL", "").strip() or DEFAULT_LLM_MODEL
    api_key = os.getenv("OPENAI_API_KEY", "").strip() or os.getenv("GROQ_API_KEY", "").strip()

    hostname = (urlparse(base_url).hostname or "").lower()
    is_local = hostname in {"localhost", "127.0.0.1"}

    if not api_key:
        if is_local:
            api_key = "local-router"
        else:
            raise RuntimeError(
                "GROQ_API_KEY (or OPENAI_API_KEY) environment variable is not set for remote endpoint. "
                "Set GROQ_API_KEY or override OPENAI_BASE_URL / OPENAI_API_KEY."
            )

    return OpenAI(api_key=api_key, base_url=base_url, timeout=60.0, max_retries=1), model


def _extract_json_block(text: str) -> str:
    """Strip markdown fences if present and extract the outermost JSON object."""
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*\n(.*?)```", cleaned, re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError(f"No valid JSON object found in LLM output: {cleaned[:200]}")
    return cleaned[start : end + 1]


def call_with_rate_limit_retry(
    fn: Callable[[], T],
    max_retries: int = 3,
    default_wait_sec: float = 12.0,
    buffer_sec: float = 1.5,
) -> T:
    """Execute `fn` with automatic backoff on HTTP 429 / RateLimitError."""
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except Exception as exc:
            err_msg = str(exc)
            is_rate_limit = isinstance(exc, openai.RateLimitError) or (
                "429" in err_msg or "rate_limit_exceeded" in err_msg.lower()
            )
            if not is_rate_limit:
                raise

            match = re.search(
                r"try again in\s+(?:(\d+)m)?(\d+(?:\.\d+)?)s",
                err_msg,
                flags=re.IGNORECASE,
            )
            if match:
                minutes = int(match.group(1)) if match.group(1) else 0
                seconds = float(match.group(2))
                base_wait = minutes * 60.0 + seconds
            else:
                base_wait = default_wait_sec

            if "tokens per day (tpd)" in err_msg.lower() or base_wait > 60.0:
                raise RuntimeError(
                    "Groq daily token limit (TPD) reached. "
                    "Switch $env:OPENAI_MODEL to 'openai/gpt-oss-20b' or use another key."
                ) from exc

            if attempt >= max_retries:
                raise

            wait_sec = base_wait + buffer_sec
            print(
                f"  [RateLimit 429] Waiting {wait_sec:.1f}s before retry {attempt + 1}/{max_retries}...",
                flush=True,
            )
            time.sleep(wait_sec)
    raise RuntimeError("Unreachable retry loop exit.")


def call_llm_structured(
    client: OpenAI,
    model: str,
    system_prompt: str,
    user_prompt: str,
    schema_cls: type[T],
    temperature: float = 0.1,
) -> T:
    """Call LLM with embedded JSON schema, 429 backoff, and strict Pydantic validation."""
    schema_json = json.dumps(schema_cls.model_json_schema(), ensure_ascii=False, indent=2)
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

    def _invoke() -> Any:
        fallback_variants: list[dict[str, Any]] = [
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
                    temperature=temperature,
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
        raise RuntimeError(f"Empty LLM response for {schema_cls.__name__}.")

    json_str = _extract_json_block(content)
    return schema_cls.model_validate_json(json_str)


def _parse_whisper_segments(
    response: Any,
    offset_sec: float = 0.0,
) -> list[TranscriptSegment]:
    """Parse Whisper verbose_json response into TranscriptSegment list."""
    if isinstance(response, dict):
        full_text = str(response.get("text", "")).strip()
        raw_segments = response.get("segments", []) or []
    else:
        full_text = str(getattr(response, "text", "") or "").strip()
        raw_segments = getattr(response, "segments", None)
        if raw_segments is None and hasattr(response, "model_extra"):
            raw_segments = (response.model_extra or {}).get("segments", [])
        raw_segments = raw_segments or []

    segments: list[TranscriptSegment] = []
    for idx, seg in enumerate(raw_segments, start=1):
        if isinstance(seg, dict):
            start_sec = float(seg.get("start", 0.0)) + offset_sec
            end_sec = float(seg.get("end", 0.0)) + offset_sec
            text = str(seg.get("text", "")).strip()
        else:
            start_sec = float(getattr(seg, "start", 0.0)) + offset_sec
            end_sec = float(getattr(seg, "end", 0.0)) + offset_sec
            text = str(getattr(seg, "text", "") or "").strip()

        if not text:
            continue
        segments.append(
            TranscriptSegment(
                index=idx,
                start_sec=start_sec,
                end_sec=end_sec,
                timestamp=f"[{format_mm_ss(start_sec)} - {format_mm_ss(end_sec)}]",
                raw_text=text,
                cleaned_text=text,
                corrections=[],
                confidence_flag="confirmed",
                uncertainty_note=None,
            )
        )

    if not segments and full_text:
        segments.append(
            TranscriptSegment(
                index=1,
                start_sec=offset_sec,
                end_sec=offset_sec,
                timestamp=f"[{format_mm_ss(offset_sec)} - {format_mm_ss(offset_sec)}]",
                raw_text=full_text,
                cleaned_text=full_text,
                corrections=[],
                confidence_flag="confirmed",
                uncertainty_note=None,
            )
        )
    return segments


def _transcribe_gap_window(
    client: OpenAI,
    audio_path: Path,
    start_sec: float,
    end_sec: float,
    work_dir: Path,
) -> list[TranscriptSegment]:
    """Slice a missed audio window with ffmpeg and re-transcribe with temperature=0.2, no prompt."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin is None or end_sec <= start_sec:
        return []

    slice_path = work_dir / f"{audio_path.stem}_gap_{int(start_sec)}_{int(end_sec)}.mp3"
    cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-ss",
        f"{start_sec:.3f}",
        "-to",
        f"{end_sec:.3f}",
        "-i",
        str(audio_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-b:a",
        "64k",
        str(slice_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not slice_path.exists():
        return []

    try:
        with slice_path.open("rb") as f:
            resp: Any = client.audio.transcriptions.create(
                model=STT_MODEL,
                file=f,
                language="en",
                temperature=0.2,
                response_format="verbose_json",
                timestamp_granularities=["segment"],
            )
        return _parse_whisper_segments(resp, offset_sec=start_sec)
    finally:
        try:
            slice_path.unlink(missing_ok=True)
        except OSError:
            pass


def _apply_timestamp_gap_guard(
    client: OpenAI,
    audio_path: Path,
    segments: list[TranscriptSegment],
    work_dir: Path,
    gap_threshold_sec: float = 15.0,
) -> list[TranscriptSegment]:
    """Recover segments skipped by Whisper when gaps > 15s or collapsed windows occur."""
    if not segments:
        return []

    ordered = sorted(segments, key=lambda s: (s.start_sec, s.end_sec))
    recovered: list[TranscriptSegment] = []

    for i, seg in enumerate(ordered):
        duration = seg.end_sec - seg.start_sec
        word_count = len(seg.raw_text.split())
        # Guard 1: Collapsed long segment with abnormally low word density (< 1 word/sec)
        if duration > gap_threshold_sec and (word_count / max(duration, 1.0)) < 1.0:
            patch_segs = _transcribe_gap_window(
                client, audio_path, seg.start_sec, seg.end_sec, work_dir
            )
            patch_words = sum(len(p.raw_text.split()) for p in patch_segs)
            if patch_segs and patch_words > word_count:
                recovered.extend(patch_segs)
            else:
                recovered.append(seg)
        else:
            recovered.append(seg)

        # Guard 2: Silent/skipped gap between consecutive segments > 15.0s
        if i + 1 < len(ordered):
            next_seg = ordered[i + 1]
            if next_seg.start_sec - seg.end_sec > gap_threshold_sec:
                gap_segs = _transcribe_gap_window(
                    client, audio_path, seg.end_sec, next_seg.start_sec, work_dir
                )
                recovered.extend(gap_segs)

    recovered.sort(key=lambda s: (s.start_sec, s.end_sec))
    for idx, seg in enumerate(recovered, start=1):
        seg.index = idx
    return recovered


def transcribe_media(
    media_path: str | Path,
    catalog_path: str | Path = DEFAULT_CATALOG_PATH,
    output_dir: str | Path = "data/tmp_audio",
) -> list[TranscriptSegment]:
    """Normalize media and transcribe using Groq `whisper-large-v3` with Timestamp Gap Guard."""
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY environment variable is not set. "
            "Please set it before running transcription:\n"
            "  PowerShell: $env:GROQ_API_KEY='gsk_...'\n"
            "  Bash:       export GROQ_API_KEY='gsk_...'"
        )

    audio_path = prepare_audio_for_stt(media_path, output_dir=output_dir)
    prompt = build_whisper_prompt(catalog_path=catalog_path)

    client = OpenAI(api_key=api_key, base_url=GROQ_BASE_URL)
    with audio_path.open("rb") as audio_file:
        response: Any = client.audio.transcriptions.create(
            model=STT_MODEL,
            file=audio_file,
            language="en",
            response_format="verbose_json",
            timestamp_granularities=["segment"],
            prompt=prompt,
        )

    segments = _parse_whisper_segments(response, offset_sec=0.0)
    return _apply_timestamp_gap_guard(
        client=client,
        audio_path=audio_path,
        segments=segments,
        work_dir=Path(output_dir),
        gap_threshold_sec=15.0,
    )
