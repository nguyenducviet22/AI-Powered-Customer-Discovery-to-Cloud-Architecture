"""Pydantic schemas for PoC 2 Media-to-Requirements pipeline."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TranscriptSegment(BaseModel):
    index: int = Field(description="1-based segment index.")
    start_sec: float = Field(description="Segment start time in seconds.")
    end_sec: float = Field(description="Segment end time in seconds.")
    timestamp: str = Field(description="Formatted timestamp [MM:SS - MM:SS].")
    raw_text: str = Field(description="Original raw transcript text from STT.")
    cleaned_text: str = Field(default="", description="Terminology-cleaned transcript text.")
    corrections: list[str] = Field(
        default_factory=list,
        description="List of applied corrections, e.g. 'objet storage -> object storage'.",
    )
    confidence_flag: Literal["confirmed", "needs_confirmation"] = Field(
        default="confirmed",
        description="Whether the segment is confident or needs human confirmation.",
    )
    uncertainty_note: str | None = Field(
        default=None,
        description="Reason for needs_confirmation when garbled or ambiguous.",
    )


class VerifiedRequirement(BaseModel):
    category: Literal["functional", "non_functional", "constraint", "scale_metric"] = Field(
        description="Requirement category."
    )
    requirement: str = Field(description="Clear, concise requirement statement.")
    timestamp: str = Field(description="Source timestamp in [MM:SS - MM:SS] format.")
    source_quote: str = Field(
        description="Verbatim quote copied directly from cleaned_transcript_text."
    )
    confidence_flag: Literal["confirmed", "needs_confirmation"] = Field(
        default="confirmed",
        description="Confidence status propagated from the supporting transcript segment.",
    )

    @field_validator("category", mode="before")
    @classmethod
    def _normalize_category(cls, value: object) -> str:
        """Map unexpected LLM category labels (e.g. 'security') to the 4 allowed Literals."""
        raw = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
        if raw in {"functional", "non_functional", "constraint", "scale_metric"}:
            return raw
        if any(k in raw for k in ("scale", "metric", "traffic", "capacity", "volume")):
            return "scale_metric"
        if any(k in raw for k in ("constraint", "compliance", "budget", "cost", "timeline", "legal", "regulatory")):
            return "constraint"
        if any(k in raw for k in ("security", "non_func", "nfr", "availab", "reliab", "latenc", "perform", "ha")):
            return "non_functional"
        return "functional"


class MediaIngestResult(BaseModel):
    media_file: str = Field(description="Path to the source media file.")
    stt_model: str = Field(description="STT model used for transcription.")
    segments: list[TranscriptSegment] = Field(
        default_factory=list,
        description="Cleaned transcript segments with timestamps and confidence flags.",
    )
    cleaned_transcript_text: str = Field(
        description="Full timestamped cleaned transcript text."
    )
    extracted_requirements: list[VerifiedRequirement] = Field(
        default_factory=list,
        description="Timestamp-grounded requirements extracted from the cleaned transcript.",
    )
    pre_sales_input_notes: str = Field(
        description="Structured meeting notes formatted for PoC 1 src/workflow.py."
    )
