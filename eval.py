"""Automated Evaluation Script for POC Presales Architect.

Runs all .txt scenarios in data/scenarios/, measures execution time (< 180s),
checks that no product_id lies outside data/catalog.json (supporting trap scenarios),
validates Mermaid syntax, computes Requirement Recall against data/ground_truth.json
(>= 85%), and tracks clarifying question counts.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path
from typing import Any

from src.workflow import load_catalog, run_pipeline

MAX_LATENCY_SECONDS = 180.0
MIN_RECALL = 0.85

REQUIRED_SECTIONS = [
    "Executive Summary",
    "Extracted Requirements",
    "Recommended Architecture",
    "Architecture Diagram",
    "Security & High Availability",
    "Open Questions",
]


def check_mermaid_syntax(md_text: str) -> tuple[bool, str]:
    """Validate that a Mermaid code block exists and has valid flowchart syntax."""
    match = re.search(r"```mermaid\s*\n(.*?)```", md_text, re.DOTALL)
    if not match:
        return False, "Missing ```mermaid code block"
    code = match.group(1).strip()
    if not re.match(r"^(flowchart|graph)\s+(TB|TD|BT|RL|LR)\b", code):
        return False, "Invalid Mermaid flowchart/graph header"
    if "-->" not in code and "-.->" not in code:
        return False, "No edges (--> or -.->) found"
    if code.count("[") != code.count("]") or code.count("(") != code.count(")"):
        return False, "Unbalanced brackets/parentheses"
    if code.count('"') % 2 != 0:
        return False, "Unbalanced double quotes"

    sub_cnt = len(re.findall(r"^\s*subgraph\b", code, re.MULTILINE))
    end_cnt = len(re.findall(r"^\s*end\s*$", code, re.MULTILINE))
    if sub_cnt != end_cnt:
        return False, f"Unbalanced subgraph/end ({sub_cnt} vs {end_cnt})"

    # Catch unquoted parentheses inside [...] labels, e.g. A[Text (Note)]
    for line in code.splitlines():
        if re.search(r'\[(?!")[^\]\n]*[()]', line):
            return False, "Unquoted parentheses inside [...] label"

    # Catch reserved keyword 'end' used as a node ID (excluding standalone subgraph 'end')
    if re.search(
        r"(?:^\s*end\s*[\[\(\{]|\bend\s*(?:-->|-.->|==>)|(?:-->|-.->|==>)\s*end\b)",
        code,
        re.MULTILINE | re.IGNORECASE,
    ):
        return False, "Reserved keyword 'end' used as node ID"

    return True, "OK"


def extract_table_product_ids(md_text: str) -> list[str]:
    """Extract product_id values from the Markdown Recommended Architecture table."""
    return re.findall(r"^\|\s*`([^`]+)`\s*\|", md_text, re.MULTILINE)


def compute_ground_truth_recall(
    gt_entry: dict[str, Any],
    all_used_ids: set[str],
    extracted: dict[str, Any],
) -> tuple[float, list[str], list[str]]:
    """Compute combined recall over required_products and key_constraints."""
    required_products: list[str] = gt_entry.get("required_products", [])
    key_constraints: list[str] = gt_entry.get("key_constraints", [])

    matched_products = set(required_products) & all_used_ids
    missing_products = [p for p in required_products if p not in all_used_ids]

    extracted_parts: list[str] = []
    for field in (
        "functional_requirements",
        "non_functional_requirements",
        "constraints",
        "scale_metrics",
    ):
        vals = extracted.get(field, [])
        if isinstance(vals, list):
            extracted_parts.extend(str(v) for v in vals)
    extracted_blob = " ".join(extracted_parts).lower()

    matched_constraints_count = 0
    missing_constraints: list[str] = []
    for constraint in key_constraints:
        raw_tokens = re.findall(r"[a-z0-9]+", constraint.lower())
        tokens = [t for t in raw_tokens if len(t) >= 2 or t.isdigit()]
        if not tokens:
            tokens = raw_tokens
        if not tokens:
            matched_constraints_count += 1
            continue
        hits = sum(1 for tok in tokens if tok in extracted_blob)
        if hits / len(tokens) >= 0.5:
            matched_constraints_count += 1
        else:
            missing_constraints.append(constraint)

    total_items = len(required_products) + len(key_constraints)
    recall = (
        (len(matched_products) + matched_constraints_count) / total_items
        if total_items > 0
        else 1.0
    )
    return recall, missing_products, missing_constraints


def evaluate() -> int:
    root = Path(__file__).resolve().parent
    catalog_path = root / "data" / "catalog.json"
    gt_path = root / "data" / "ground_truth.json"
    scenarios_dir = root / "data" / "scenarios"
    outputs_dir = root / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    catalog = load_catalog(catalog_path)
    valid_ids = {p["id"] for p in catalog}

    gt_by_id: dict[str, dict[str, Any]] = {}
    if gt_path.exists():
        with open(gt_path, "r", encoding="utf-8") as f:
            gt_data = json.load(f)
        gt_by_id = {item["id"]: item for item in gt_data.get("scenarios", [])}

    scenario_files = sorted(scenarios_dir.glob("*.txt"))
    if not scenario_files:
        print(f"ERROR: No .txt scenario files found in {scenarios_dir}")
        return 1

    print("=" * 112)
    print("POC PRESALES ARCHITECT - AUTOMATED EVALUATION")
    print("=" * 112)

    all_passed = True
    scenarios_with_3plus_qs = 0
    gt_recalls: list[float] = []
    total_start = time.perf_counter()

    for sc_file in scenario_files:
        sc_id = sc_file.stem
        out_file = outputs_dir / f"{sc_id}.md"
        t0 = time.perf_counter()

        try:
            res = run_pipeline(sc_file, catalog_path, out_file)
            elapsed = time.perf_counter() - t0
        except Exception as exc:
            elapsed = time.perf_counter() - t0
            all_passed = False
            print(f"[FAIL] {sc_id:<34} | Time: {elapsed:5.2f}s | Error: {exc}")
            continue

        md_text = res["proposal_md"]
        mapped_ids = set(res["mapped_product_ids"])
        table_ids = set(extract_table_product_ids(md_text))
        all_used_ids = mapped_ids | table_ids
        unmapped_cnt = res.get("unmapped_count", 0)
        q_cnt = res.get("open_questions_count", 0)
        if q_cnt >= 3:
            scenarios_with_3plus_qs += 1

        # 1. Check out-of-catalog product_ids (supports trap scenarios with 0 mapped + >=1 unmapped)
        invalid_ids = sorted(all_used_ids - valid_ids)
        catalog_ok = len(invalid_ids) == 0 and (len(all_used_ids) > 0 or unmapped_cnt > 0)

        # 2. Check Mermaid syntax
        mermaid_ok, mermaid_msg = check_mermaid_syntax(md_text)

        # 3. Check required Markdown sections
        missing_sections = [s for s in REQUIRED_SECTIONS if f"## {s}" not in md_text]
        struct_ok = len(missing_sections) == 0

        # 4. Check execution latency (< 3 minutes)
        latency_ok = elapsed < MAX_LATENCY_SECONDS

        # 5. Check Ground Truth Recall (>= 85% when present in ground_truth.json)
        missing_products: list[str] = []
        missing_constraints: list[str] = []
        if sc_id in gt_by_id:
            recall, missing_products, missing_constraints = compute_ground_truth_recall(
                gt_by_id[sc_id],
                all_used_ids,
                res.get("extracted", {}),
            )
            gt_recalls.append(recall)
            recall_ok = recall >= MIN_RECALL
            recall_str = f"{recall * 100:5.1f}%"
        else:
            recall_ok = True
            recall_str = "  N/A "

        sc_pass = catalog_ok and mermaid_ok and struct_ok and latency_ok and recall_ok
        if not sc_pass:
            all_passed = False

        status = "PASS" if sc_pass else "FAIL"
        print(
            f"[{status}] {sc_id:<34} | "
            f"Time: {elapsed:5.2f}s | "
            f"Recall: {recall_str} | "
            f"Mapped: {len(all_used_ids):2d} | "
            f"Gaps: {unmapped_cnt:2d} | "
            f"Qs: {q_cnt:2d} | "
            f"OutOfCatalog: {len(invalid_ids)} | "
            f"Mermaid: {mermaid_msg} | "
            f"Struct: {'OK' if struct_ok else f'Missing {missing_sections}'}"
        )
        if invalid_ids:
            print(f"       -> Invalid product_ids outside catalog.json: {invalid_ids}")
        if not latency_ok:
            print(f"       -> Latency exceeded {MAX_LATENCY_SECONDS}s limit: {elapsed:.2f}s")
        if not recall_ok:
            if missing_products:
                print(f"       -> missing_products: {missing_products}")
            if missing_constraints:
                print(f"       -> missing_constraints: {missing_constraints}")

    total_elapsed = time.perf_counter() - total_start
    avg_recall_str = (
        f"{(sum(gt_recalls) / len(gt_recalls)) * 100:.1f}%"
        if gt_recalls
        else "N/A"
    )
    print("-" * 112)
    print(
        f"Total Time: {total_elapsed:.2f}s | "
        f"Scenarios >=3 Qs: {scenarios_with_3plus_qs}/{len(scenario_files)} | "
        f"Avg Recall (Ground Truth): {avg_recall_str} | "
        f"OVERALL VERDICT: {'PASS' if all_passed else 'FAIL'}"
    )
    print("=" * 112)
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(evaluate())
