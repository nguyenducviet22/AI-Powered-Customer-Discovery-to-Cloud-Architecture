"""CLI spike to compare Groq Whisper models (`whisper-large-v3` vs `whisper-large-v3-turbo`).

Usage:
    python -m src.media_ingest.spike_stt <media_path> --terms <terms_txt_or_json>
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

from openai import OpenAI

from .audio import prepare_audio_for_stt
from .glossary import DEFAULT_CATALOG_PATH, build_whisper_prompt, extract_catalog_terms

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
SPIKE_MODELS = ("whisper-large-v3", "whisper-large-v3-turbo")


def _format_mm_ss(seconds: float) -> str:
    total_sec = max(0, int(round(seconds)))
    minutes, secs = divmod(total_sec, 60)
    return f"{minutes:02d}:{secs:02d}"


def _load_terms(terms_path: str | Path | None) -> list[str]:
    """Load evaluation terms from a .txt/.json file, or fall back to catalog terms."""
    if terms_path is None:
        return extract_catalog_terms(DEFAULT_CATALOG_PATH, include_keywords=False)

    path = Path(terms_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Terms file not found: '{path}'")

    if path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, list):
            raw_terms = [str(item).strip() for item in payload]
        elif isinstance(payload, dict):
            if "terms" in payload and isinstance(payload["terms"], list):
                raw_terms = [str(item).strip() for item in payload["terms"]]
            elif "keywords" in payload and isinstance(payload["keywords"], list):
                raw_terms = [str(item).strip() for item in payload["keywords"]]
            elif "products" in payload and isinstance(payload["products"], list):
                raw_terms = [
                    str(p.get("name", "")).strip()
                    for p in payload["products"]
                    if isinstance(p, dict)
                ]
            else:
                raise ValueError(
                    f"Unsupported JSON structure in '{path}'. Expected a list or dict with 'terms'/'keywords'."
                )
        else:
            raise ValueError(f"Unsupported JSON root type in '{path}'.")
    else:
        lines = path.read_text(encoding="utf-8").splitlines()
        raw_terms = []
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if "," in stripped and len(lines) == 1:
                raw_terms.extend(part.strip() for part in stripped.split(","))
            else:
                raw_terms.append(stripped)

    seen: set[str] = set()
    unique_terms: list[str] = []
    for term in raw_terms:
        if term and term.lower() not in seen:
            seen.add(term.lower())
            unique_terms.append(term)
    return unique_terms


def _extract_segments(response: Any) -> tuple[str, list[dict[str, Any]]]:
    """Extract full text and normalized segments from a Groq Whisper verbose_json response."""
    if isinstance(response, dict):
        full_text = str(response.get("text", "")).strip()
        raw_segments = response.get("segments", []) or []
    else:
        full_text = str(getattr(response, "text", "") or "").strip()
        raw_segments = getattr(response, "segments", None)
        if raw_segments is None and hasattr(response, "model_extra"):
            raw_segments = (response.model_extra or {}).get("segments", [])
        raw_segments = raw_segments or []

    segments: list[dict[str, Any]] = []
    for seg in raw_segments:
        if isinstance(seg, dict):
            start = float(seg.get("start", 0.0))
            end = float(seg.get("end", 0.0))
            text = str(seg.get("text", "")).strip()
        else:
            start = float(getattr(seg, "start", 0.0))
            end = float(getattr(seg, "end", 0.0))
            text = str(getattr(seg, "text", "") or "").strip()
        segments.append({"start": start, "end": end, "text": text})

    if not full_text and segments:
        full_text = " ".join(s["text"] for s in segments if s["text"]).strip()

    return full_text, segments


def _evaluate_terms(transcript_text: str, terms: list[str]) -> tuple[list[str], list[str]]:
    """Return (matched_terms, missed_terms) using case-insensitive boundary matching."""
    matched: list[str] = []
    missed: list[str] = []
    for term in terms:
        pattern = r"(?<!\w)" + re.escape(term) + r"(?!\w)"
        if re.search(pattern, transcript_text, flags=re.IGNORECASE):
            matched.append(term)
        else:
            missed.append(term)
    return matched, missed


def _save_timestamped_transcript(
    segments: list[dict[str, Any]],
    full_text: str,
    output_path: Path,
) -> None:
    """Save segments formatted as `[MM:SS - MM:SS] <text>` to disk."""
    lines: list[str] = []
    if segments:
        for seg in segments:
            ts = f"[{_format_mm_ss(seg['start'])} - {_format_mm_ss(seg['end'])}]"
            lines.append(f"{ts} {seg['text']}")
    else:
        lines.append(full_text)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_spike(
    media_path: str | Path,
    terms_path: str | Path | None = None,
    output_dir: str | Path = "data/tmp_audio",
    catalog_path: str | Path = DEFAULT_CATALOG_PATH,
) -> list[dict[str, Any]]:
    """Run the 2-model Groq Whisper STT comparison on a single media file."""
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY environment variable is not set. "
            "Please set it before running the STT spike:\n"
            "  PowerShell: $env:GROQ_API_KEY='gsk_...'\n"
            "  Bash:       export GROQ_API_KEY='gsk_...'"
        )

    terms = _load_terms(terms_path)
    audio_path = prepare_audio_for_stt(media_path, output_dir=output_dir)
    prompt = build_whisper_prompt(catalog_path=catalog_path)

    client = OpenAI(api_key=api_key, base_url=GROQ_BASE_URL)
    results: list[dict[str, Any]] = []

    print(f"Normalized audio : {audio_path} ({audio_path.stat().st_size / (1024 * 1024):.2f} MB)")
    print(f"Prompt length    : {len(prompt)} chars")
    print(f"Evaluation terms : {len(terms)} terms")
    print("-" * 72)

    for model in SPIKE_MODELS:
        t0 = time.perf_counter()
        with audio_path.open("rb") as audio_file:
            response = client.audio.transcriptions.create(
                model=model,
                file=audio_file,
                language="en",
                response_format="verbose_json",
                timestamp_granularities=["segment"],
                prompt=prompt,
            )
        elapsed = time.perf_counter() - t0

        full_text, segments = _extract_segments(response)
        matched, missed = _evaluate_terms(full_text, terms)
        accuracy = (len(matched) / len(terms) * 100.0) if terms else 100.0

        transcript_file = Path(output_dir) / f"{audio_path.stem}_{model}.txt"
        _save_timestamped_transcript(segments, full_text, transcript_file)

        results.append(
            {
                "model": model,
                "elapsed_sec": elapsed,
                "segment_count": len(segments),
                "matched_count": len(matched),
                "total_terms": len(terms),
                "accuracy_pct": accuracy,
                "missed_terms": missed,
                "transcript_file": transcript_file,
            }
        )

    print("\n=== Groq Whisper STT Spike Comparison Report ===")
    for res in results:
        print(f"\nModel: {res['model']}")
        print(f"  Runtime        : {res['elapsed_sec']:.2f}s")
        print(f"  Segments       : {res['segment_count']}")
        print(
            f"  Term Accuracy  : {res['accuracy_pct']:.1f}% "
            f"({res['matched_count']}/{res['total_terms']})"
        )
        missed_str = ", ".join(res["missed_terms"]) if res["missed_terms"] else "None"
        print(f"  Missed Terms   : {missed_str}")
        print(f"  Saved To       : {res['transcript_file']}")

    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare Groq Whisper STT models on a meeting audio/video file."
    )
    parser.add_argument("media_path", help="Path to input video/audio file.")
    parser.add_argument(
        "--terms",
        dest="terms_path",
        default=None,
        help="Path to .txt or .json file containing technical terms to verify.",
    )
    parser.add_argument(
        "--output-dir",
        default="data/tmp_audio",
        help="Directory for normalized audio and timestamped transcripts (default: data/tmp_audio).",
    )
    args = parser.parse_args(argv)

    try:
        run_spike(
            media_path=args.media_path,
            terms_path=args.terms_path,
            output_dir=args.output_dir,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
