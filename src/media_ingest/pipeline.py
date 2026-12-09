"""End-to-end PoC 2 Media-to-Requirements pipeline bridging into PoC 1 workflow."""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any

from src.workflow import run_pipeline as run_poc1_pipeline

from .cleaner import clean_transcript_segments
from .extractor import extract_verified_requirements
from .glossary import DEFAULT_CATALOG_PATH
from .schemas import MediaIngestResult, TranscriptSegment, VerifiedRequirement
from .stt import STT_MODEL, call_with_rate_limit_retry, get_llm_client, transcribe_media


def _format_cleaned_transcript(segments: list[TranscriptSegment]) -> str:
    """Format cleaned segments into a timestamped transcript string."""
    lines: list[str] = []
    for seg in segments:
        text = (seg.cleaned_text or seg.raw_text).strip()
        lines.append(f"{seg.timestamp} {text}")
    return "\n".join(lines)


def _build_presales_input_notes(
    media_name: str,
    requirements: list[VerifiedRequirement],
    segments: list[TranscriptSegment],
    cleaned_transcript_text: str,
) -> str:
    """Convert VerifiedRequirements + full cleaned transcript into notes for PoC 1 `src/workflow.py`."""
    sections: dict[str, list[str]] = {
        "scale_metric": [],
        "functional": [],
        "non_functional": [],
        "constraint": [],
    }
    for req in requirements:
        tag = " [NEEDS CONFIRMATION]" if req.confidence_flag == "needs_confirmation" else ""
        line = f"- {req.timestamp}{tag} {req.requirement} (Evidence: \"{req.source_quote}\")"
        sections.setdefault(req.category, []).append(line)

    uncertain_notes = [
        f"- {seg.timestamp} [NEEDS CONFIRMATION] {seg.uncertainty_note or seg.raw_text}"
        for seg in segments
        if seg.confidence_flag == "needs_confirmation"
    ]

    parts: list[str] = [f"Meeting Transcript Summary - {media_name}"]
    heading_map = [
        ("scale_metric", "Scale & Traffic Metrics"),
        ("functional", "Functional Requirements"),
        ("non_functional", "Non-Functional Requirements"),
        ("constraint", "Constraints, Budget & Compliance"),
    ]
    for key, title in heading_map:
        items = sections.get(key, [])
        if items:
            parts.append(f"\n### {title}\n" + "\n".join(items))

    if uncertain_notes:
        parts.append("\n### Items Requiring Confirmation\n" + "\n".join(uncertain_notes))

    if cleaned_transcript_text.strip():
        parts.append(
            "\n### Verified Meeting Transcript (Cleaned)\n" + cleaned_transcript_text.strip()
        )

    return "\n".join(parts).strip() + "\n"


def run_media_pipeline(
    media_path: str | Path,
    catalog_path: str | Path = DEFAULT_CATALOG_PATH,
    output_md_path: str | Path | None = None,
    artifacts_dir: str | Path = "outputs/media_ingest",
) -> dict[str, Any]:
    """Run full PoC 2 pipeline: audio prep -> STT -> bounded clean -> extract -> PoC 1."""
    src_media = Path(media_path)
    stem = src_media.stem
    catalog_path = Path(catalog_path)
    artifacts_path = Path(artifacts_dir)
    artifacts_path.mkdir(parents=True, exist_ok=True)

    tmp_notes_dir = Path("data/tmp_audio")
    tmp_notes_dir.mkdir(parents=True, exist_ok=True)
    notes_path = tmp_notes_dir / f"{stem}_notes.txt"

    if output_md_path is None:
        output_md_path = Path("outputs") / f"{stem}_from_media.md"
    else:
        output_md_path = Path(output_md_path)

    # 1. Audio prep + Groq Whisper STT
    t_step = time.perf_counter()
    print(f"  [1/4] STT ({src_media.name})...", flush=True)
    raw_segments = transcribe_media(
        media_path=src_media,
        catalog_path=catalog_path,
        output_dir=tmp_notes_dir,
    )
    print(
        f"  [1/4] STT done in {time.perf_counter() - t_step:.2f}s ({len(raw_segments)} segments)",
        flush=True,
    )

    # 2. Bounded terminology cleaning (max_iterations = 2)
    t_step = time.perf_counter()
    print("  [2/4] Clean (bounded terminology correction)...", flush=True)
    client, model = get_llm_client()
    cleaned_segments = clean_transcript_segments(
        segments=raw_segments,
        catalog_path=catalog_path,
        max_iterations=2,
        client=client,
        model=model,
    )
    cleaned_transcript_text = _format_cleaned_transcript(cleaned_segments)
    print(f"  [2/4] Clean done in {time.perf_counter() - t_step:.2f}s", flush=True)

    # 3. Timestamp-grounded requirement extraction
    t_step = time.perf_counter()
    print("  [3/4] Extract (timestamp-grounded requirements)...", flush=True)
    verified_reqs = extract_verified_requirements(
        segments=cleaned_segments,
        cleaned_transcript_text=cleaned_transcript_text,
        client=client,
        model=model,
    )
    print(
        f"  [3/4] Extract done in {time.perf_counter() - t_step:.2f}s ({len(verified_reqs)} reqs)",
        flush=True,
    )

    # 4. Bridge to PoC 1
    t_step = time.perf_counter()
    print("  [4/4] PoC 1 Proposal (src/workflow.py)...", flush=True)
    pre_sales_notes = _build_presales_input_notes(
        media_name=src_media.name,
        requirements=verified_reqs,
        segments=cleaned_segments,
        cleaned_transcript_text=cleaned_transcript_text,
    )
    notes_path.write_text(pre_sales_notes, encoding="utf-8")

    ingest_result = MediaIngestResult(
        media_file=str(src_media),
        stt_model=STT_MODEL,
        segments=cleaned_segments,
        cleaned_transcript_text=cleaned_transcript_text,
        extracted_requirements=verified_reqs,
        pre_sales_input_notes=pre_sales_notes,
    )

    json_path = artifacts_path / f"{stem}.json"
    json_path.write_text(
        ingest_result.model_dump_json(indent=2),
        encoding="utf-8",
    )

    print("  [4/4] PoC 1 Proposal: sleeping 6s for TPM window...", flush=True)
    time.sleep(6)
    workflow_result = call_with_rate_limit_retry(
        lambda: run_poc1_pipeline(
            notes_path=notes_path,
            catalog_path=catalog_path,
            output_path=output_md_path,
        ),
        max_retries=3,
    )
    print(f"  [4/4] PoC 1 Proposal done in {time.perf_counter() - t_step:.2f}s", flush=True)

    return {
        "ingest_result": ingest_result,
        "workflow_result": workflow_result,
        "json_path": str(json_path),
        "notes_path": str(notes_path),
        "output_md_path": str(output_md_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run PoC 2 Media-to-Requirements pipeline and bridge to PoC 1."
    )
    parser.add_argument("media_path", help="Path to input video/audio meeting file.")
    parser.add_argument(
        "--catalog",
        default=str(DEFAULT_CATALOG_PATH),
        help="Path to catalog.json (default: data/catalog.json).",
    )
    parser.add_argument(
        "-o",
        "--output",
        default=None,
        help="Output Markdown proposal path.",
    )
    parser.add_argument(
        "--artifacts-dir",
        default="outputs/media_ingest",
        help="Directory for MediaIngestResult JSON artifacts (default: outputs/media_ingest).",
    )
    args = parser.parse_args(argv)

    result = run_media_pipeline(
        media_path=args.media_path,
        catalog_path=args.catalog,
        output_md_path=args.output,
        artifacts_dir=args.artifacts_dir,
    )
    print(
        f"JSON: {result['json_path']} | "
        f"Notes: {result['notes_path']} | "
        f"Proposal: {result['output_md_path']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
