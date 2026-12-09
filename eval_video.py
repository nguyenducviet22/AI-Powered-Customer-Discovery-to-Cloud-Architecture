"""Automated Evaluation Script for PoC 2 (Media-to-Requirements Pipeline).

Scans all (media_file, <stem>.json) pairs in data/media_scenarios/ and evaluates
the 5 Pass/Fail criteria defined in POC-BRIEF-VIDEO.md:
  1. Term Accuracy >= 85% on cleaned_transcript_text
  2. Requirement Recall >= 80% and Drop <= 10 percentage points vs PoC 1 clean notes
  3. 0 Hallucinated Requirements (valid [MM:SS - MM:SS] + verbatim source_quote)
  4. Pydantic Schema & PoC 1 Integration OK
  5. Processing Latency < 300s (5 minutes) per meeting
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

from eval import compute_ground_truth_recall, extract_table_product_ids
from src.media_ingest.pipeline import run_media_pipeline
from src.media_ingest.schemas import MediaIngestResult
from src.media_ingest.stt import call_with_rate_limit_retry
from src.workflow import run_pipeline as run_poc1_pipeline

MEDIA_EXTENSIONS = (".mp4", ".mkv", ".mov", ".wav", ".mp3", ".m4a")
MIN_TERM_ACCURACY = 0.85
MIN_VIDEO_RECALL = 0.80
MAX_RECALL_DROP = 0.10
MAX_LATENCY_SECONDS = 300.0

_TIMESTAMP_RE = re.compile(r"^\[\d{2}:\d{2}\s*-\s*\d{2}:\d{2}\]$")


def _normalize_term_text(text: str) -> str:
    """Lowercase and normalize hyphens/whitespace to single spaces."""
    return re.sub(r"[-\s]+", " ", text.lower()).strip()


def _normalize_quote_text(text: str) -> str:
    """Normalize punctuation and whitespace for quote verification."""
    collapsed = re.sub(r"[^\w\s]", " ", text.lower())
    return re.sub(r"\s+", " ", collapsed).strip()


def compute_term_accuracy(
    cleaned_transcript_text: str,
    expected_terms: list[str],
) -> tuple[float, list[str]]:
    """Compute % of expected_terms found in cleaned_transcript_text."""
    if not expected_terms:
        return 1.0, []

    norm_transcript = _normalize_term_text(cleaned_transcript_text)
    spaceless_transcript = norm_transcript.replace(" ", "")
    missed: list[str] = []

    for term in expected_terms:
        norm_term = _normalize_term_text(term)
        if norm_term in norm_transcript or norm_term.replace(" ", "") in spaceless_transcript:
            continue
        missed.append(term)

    matched = len(expected_terms) - len(missed)
    return matched / len(expected_terms), missed


def compute_requirements_list_recall(
    required_requirements: list[str],
    extracted: dict[str, Any],
) -> float:
    """Fallback recall against checklist required_requirements when not in ground_truth.json."""
    if not required_requirements:
        return 1.0

    parts: list[str] = []
    for field in (
        "functional_requirements",
        "non_functional_requirements",
        "constraints",
        "scale_metrics",
    ):
        vals = extracted.get(field, [])
        if isinstance(vals, list):
            parts.extend(str(v) for v in vals)
    blob = " ".join(parts).lower()

    hits = 0
    for req in required_requirements:
        tokens = [t for t in re.findall(r"[a-z0-9]+", req.lower()) if len(t) >= 3 or t.isdigit()]
        if not tokens:
            hits += 1
            continue
        matched_tokens = sum(1 for tok in tokens if tok in blob)
        if matched_tokens / len(tokens) >= 0.4:
            hits += 1
    return hits / len(required_requirements)


def check_zero_hallucinations(ingest_result: MediaIngestResult) -> tuple[bool, list[str]]:
    """Verify 100% of extracted_requirements have valid timestamps and verbatim quotes."""
    issues: list[str] = []
    norm_transcript = _normalize_quote_text(ingest_result.cleaned_transcript_text)

    for idx, req in enumerate(ingest_result.extracted_requirements, start=1):
        if not _TIMESTAMP_RE.match(req.timestamp.strip()):
            issues.append(f"Req #{idx} invalid timestamp '{req.timestamp}'")
        norm_quote = _normalize_quote_text(req.source_quote)
        if not norm_quote or norm_quote not in norm_transcript:
            issues.append(f"Req #{idx} quote not found verbatim: '{req.source_quote[:60]}'")

    return len(issues) == 0, issues


def discover_media_pairs(media_dir: Path) -> list[tuple[Path, Path]]:
    """Find all (media_file, checklist_json) pairs in data/media_scenarios/."""
    pairs: list[tuple[Path, Path]] = []
    for json_file in sorted(media_dir.glob("*.json")):
        stem = json_file.stem
        for ext in MEDIA_EXTENSIONS:
            candidate = media_dir / f"{stem}{ext}"
            if candidate.exists() and candidate.is_file():
                pairs.append((candidate, json_file))
                break
    return pairs


def evaluate(scenario_filter: str | None = None) -> int:
    root = Path(__file__).resolve().parent
    media_dir = root / "data" / "media_scenarios"
    catalog_path = root / "data" / "catalog.json"
    gt_path = root / "data" / "ground_truth.json"
    outputs_dir = root / "outputs" / "eval_video"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    gt_by_id: dict[str, dict[str, Any]] = {}
    if gt_path.exists():
        gt_data = json.loads(gt_path.read_text(encoding="utf-8"))
        gt_by_id = {item["id"]: item for item in gt_data.get("scenarios", [])}

    pairs = discover_media_pairs(media_dir)
    if scenario_filter:
        pairs = [(m, j) for m, j in pairs if j.stem == scenario_filter]
        if not pairs:
            print(f"ERROR: Scenario '{scenario_filter}' not found in {media_dir}")
            return 1
    elif not pairs:
        print(f"ERROR: No (media_file, <stem>.json) pairs found in {media_dir}")
        return 1

    print("=" * 116)
    print("POC 2 MEDIA-TO-REQUIREMENTS - AUTOMATED EVALUATION")
    print("=" * 116)

    all_passed = True

    for pair_idx, (media_file, checklist_file) in enumerate(pairs):
        stem = checklist_file.stem
        print(f"\n>>> Running scenario: {stem} ({media_file.name})", flush=True)
        checklist = json.loads(checklist_file.read_text(encoding="utf-8"))
        expected_terms: list[str] = checklist.get("expected_terms", [])
        required_reqs: list[str] = checklist.get("required_requirements", [])
        clean_notes_rel = checklist.get("clean_notes_path")
        clean_notes_path = (root / clean_notes_rel) if clean_notes_rel else None

        # Measure SLA latency strictly for run_media_pipeline() (excluding clean-notes baseline)
        t0 = time.perf_counter()
        try:
            res = run_media_pipeline(
                media_path=media_file,
                catalog_path=catalog_path,
                output_md_path=outputs_dir / f"{stem}_from_media.md",
                artifacts_dir=root / "outputs" / "media_ingest",
            )
            media_elapsed = time.perf_counter() - t0
        except Exception as exc:
            media_elapsed = time.perf_counter() - t0
            all_passed = False
            print(f"[FAIL] {stem:<34} | Time: {media_elapsed:6.2f}s | Pipeline Error: {exc}", flush=True)
            continue

        # 4. Schema & Integration check
        try:
            ingest_result = MediaIngestResult.model_validate(res["ingest_result"])
            wf_res = res["workflow_result"]
            schema_ok = bool(wf_res.get("proposal_md"))
        except Exception as exc:
            all_passed = False
            print(f"[FAIL] {stem:<34} | Time: {media_elapsed:6.2f}s | Schema/Integration Error: {exc}", flush=True)
            continue

        # 1. Term Accuracy >= 85%
        term_acc, missed_terms = compute_term_accuracy(
            ingest_result.cleaned_transcript_text,
            expected_terms,
        )
        term_ok = term_acc >= MIN_TERM_ACCURACY

        # 2. Requirement Recall >= 80% & Drop <= 10pp vs clean notes
        video_used_ids = set(wf_res["mapped_product_ids"]) | set(
            extract_table_product_ids(wf_res["proposal_md"])
        )
        video_extracted = wf_res.get("extracted", {})

        if stem in gt_by_id:
            video_recall, _, _ = compute_ground_truth_recall(
                gt_by_id[stem],
                video_used_ids,
                video_extracted,
            )
        else:
            video_recall = compute_requirements_list_recall(required_reqs, video_extracted)

        clean_recall: float | None = None
        if clean_notes_path and clean_notes_path.exists():
            print("  [Clean Baseline] Sleeping 8s before running PoC 1 baseline...", flush=True)
            time.sleep(8)
            clean_wf = call_with_rate_limit_retry(
                lambda: run_poc1_pipeline(
                    notes_path=clean_notes_path,
                    catalog_path=catalog_path,
                    output_path=outputs_dir / f"{stem}_clean.md",
                ),
                max_retries=3,
            )
            clean_used_ids = set(clean_wf["mapped_product_ids"]) | set(
                extract_table_product_ids(clean_wf["proposal_md"])
            )
            clean_extracted = clean_wf.get("extracted", {})
            if stem in gt_by_id:
                clean_recall, _, _ = compute_ground_truth_recall(
                    gt_by_id[stem],
                    clean_used_ids,
                    clean_extracted,
                )
            else:
                clean_recall = compute_requirements_list_recall(required_reqs, clean_extracted)

        recall_drop = (clean_recall - video_recall) if clean_recall is not None else 0.0
        recall_ok = video_recall >= MIN_VIDEO_RECALL and recall_drop <= MAX_RECALL_DROP

        # 3. Zero Hallucinated Requirements
        halluc_ok, halluc_issues = check_zero_hallucinations(ingest_result)

        # 5. Latency < 300s (measured strictly on run_media_pipeline)
        latency_ok = media_elapsed < MAX_LATENCY_SECONDS

        passed = term_ok and recall_ok and halluc_ok and schema_ok and latency_ok
        if not passed:
            all_passed = False

        status = "PASS" if passed else "FAIL"
        clean_str = f"{clean_recall * 100:5.1f}%" if clean_recall is not None else "  N/A "
        print(
            f"[{status}] {stem:<34} | TermAcc: {term_acc * 100:5.1f}% | "
            f"Recall: {video_recall * 100:5.1f}% (Clean: {clean_str}, Drop: {recall_drop * 100:+5.1f}pp) | "
            f"Halluc: {'0' if halluc_ok else str(len(halluc_issues))} | "
            f"Time: {media_elapsed:5.1f}s",
            flush=True,
        )
        if missed_terms:
            print(f"       Missed terms: {missed_terms}", flush=True)
        if halluc_issues:
            print(f"       Hallucination issues: {halluc_issues[:3]}", flush=True)

        if scenario_filter is None and pair_idx + 1 < len(pairs):
            print("       [RateLimit Guard] Sleeping 10s before next scenario...", flush=True)
            time.sleep(10)

    print("=" * 116)
    print(f"OVERALL POC 2 RESULT: {'PASS' if all_passed else 'FAIL'}")
    print("=" * 116)
    return 0 if all_passed else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate PoC 2 Media-to-Requirements pipeline.")
    parser.add_argument(
        "--scenario",
        default=None,
        help="Optional scenario stem to run (e.g. scenario_01_ecommerce_flash_sale).",
    )
    args = parser.parse_args(argv)
    return evaluate(scenario_filter=args.scenario)


if __name__ == "__main__":
    raise SystemExit(main())
