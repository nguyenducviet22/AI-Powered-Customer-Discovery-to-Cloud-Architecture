"""4-Step Presales Solution Architect Workflow (9router / OpenAI-compatible + Pydantic).

Pipeline:
    1. Extract  -> ExtractedRequirements (requirements + open questions)
    2. Map      -> ProductMappingResult (Pydantic Structured Output grounded in catalog.json)
    3. Mermaid  -> Valid Mermaid flowchart diagram
    4. Draft    -> Pure-Python Markdown proposal saved to outputs/ (0 LLM calls)

No fallback or fake data is used if the LLM call fails or API key is missing for remote endpoints.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any, TypeVar
from urllib.parse import urlparse

import openai
from openai import OpenAI
from pydantic import BaseModel, Field

T = TypeVar("T", bound=BaseModel)

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"


# ---------------------------------------------------------------------------
# Pydantic Schemas (Structured Output)
# ---------------------------------------------------------------------------
class ExtractedRequirements(BaseModel):
    client_summary: str = Field(description="Short summary of the client and meeting context.")
    domain: str = Field(description="Industry or workload domain.")
    scale_metrics: list[str] = Field(default_factory=list, description="Concrete scale/traffic/data metrics mentioned.")
    functional_requirements: list[str] = Field(default_factory=list, description="Core functional requirements.")
    non_functional_requirements: list[str] = Field(default_factory=list, description="HA, security, latency, and scaling requirements.")
    constraints: list[str] = Field(default_factory=list, description="Budget, timeline, compliance, or region constraints.")
    open_questions: list[str] = Field(default_factory=list, description="Clarifying questions for the client.")


class MappedProduct(BaseModel):
    product_id: str = Field(description="Exact 'id' of the product from catalog.json.")
    role: str = Field(description="Role of this product in the proposed architecture.")
    rationale: str = Field(description="Why this product was selected for the client's requirements.")


class UnmappedRequirement(BaseModel):
    requirement: str = Field(description="Client requirement that has no matching product in catalog.json.")
    reason: str = Field(description="Why no product in catalog.json satisfies this requirement.")


class ProductMappingResult(BaseModel):
    products: list[MappedProduct] = Field(default_factory=list, description="List of mapped products from catalog.json.")
    unmapped_requirements: list[UnmappedRequirement] = Field(
        default_factory=list,
        description="Requirements that cannot be fulfilled by any product in catalog.json.",
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def load_catalog(catalog_path: str | Path) -> list[dict[str, Any]]:
    """Load product catalog from JSON."""
    with open(catalog_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["products"]


def _get_llm_client() -> tuple[OpenAI, str]:
    """Initialize OpenAI-compatible client (defaults to Groq openai/gpt-oss-120b)."""
    base_url = os.getenv("OPENAI_BASE_URL", "").strip() or DEFAULT_BASE_URL
    model = os.getenv("OPENAI_MODEL", "").strip() or DEFAULT_MODEL
    api_key = os.getenv("OPENAI_API_KEY", "").strip() or os.getenv("GROQ_API_KEY", "").strip()

    hostname = (urlparse(base_url).hostname or "").lower()
    is_local = hostname in {"localhost", "127.0.0.1"}

    if not api_key:
        if is_local:
            api_key = "local-router"
        else:
            raise RuntimeError(
                "GROQ_API_KEY (or OPENAI_API_KEY) environment variable is not set for remote endpoint. "
                "No fallback/fake data is permitted."
            )

    client = OpenAI(api_key=api_key, base_url=base_url)
    return client, model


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


def _call_llm_structured(
    client: OpenAI,
    model: str,
    system_prompt: str,
    user_prompt: str,
    schema_cls: type[T],
) -> T:
    """Call LLM with schema embedded in prompt, json_object fallback on BadRequestError, and Pydantic validation."""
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

    try:
        resp = client.chat.completions.create(
            model=model,
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=messages,
        )
    except openai.BadRequestError:
        resp = client.chat.completions.create(
            model=model,
            temperature=0.1,
            messages=messages,
        )

    content = resp.choices[0].message.content
    if not content:
        raise RuntimeError(f"Empty LLM response for {schema_cls.__name__}.")

    json_str = _extract_json_block(content)
    return schema_cls.model_validate_json(json_str)


# ---------------------------------------------------------------------------
# Step 1: EXTRACT
# ---------------------------------------------------------------------------
def extract_requirements(client: OpenAI, model: str, raw_notes: str) -> ExtractedRequirements:
    """Step 1: Extract structured requirements and open questions from messy meeting notes."""
    system_prompt = (
        "You are a Cloud Presales Solution Architect. "
        "Analyze messy discovery meeting notes in English and extract "
        "structured requirements, constraints, scale metrics, and at least 3 sharp, "
        "context-relevant open questions in English."
    )
    return _call_llm_structured(client, model, system_prompt, raw_notes, ExtractedRequirements)


# ---------------------------------------------------------------------------
# Step 2: MAP TO CATALOG (Structured Output + Anti-Hallucination Guardrail)
# ---------------------------------------------------------------------------
def map_to_catalog(
    client: OpenAI,
    model: str,
    extracted: ExtractedRequirements,
    catalog: list[dict[str, Any]],
) -> ProductMappingResult:
    """Step 2: Map extracted requirements to exact product_ids in catalog.json."""
    compact_catalog = [
        {
            "id": p["id"],
            "name": p["name"],
            "category": p["category"],
            "description": p["description"],
            "use_cases": p.get("use_cases", []),
        }
        for p in catalog
    ]

    user_prompt = (
        "Extracted Requirements:\n"
        f"{extracted.model_dump_json(indent=2)}\n\n"
        "Available Product Catalog (ONLY use 'id' values from this list):\n"
        f"{json.dumps(compact_catalog, ensure_ascii=False, indent=2)}"
    )

    system_prompt = (
        "You are a Cloud Presales Solution Architect. "
        "Map the client's requirements ONLY to exact 'id' values from the provided catalog.json. "
        "CRITICAL ANTI-HALLUCINATION RULE: "
        "If a client requirement has NO suitable product in catalog.json (for example, out-of-catalog "
        "hardware, unsupported legacy mainframe, or capabilities absent from the catalog), "
        "you MUST record it in 'unmapped_requirements' with a clear reason instead of guessing "
        "or forcing a vaguely similar product. "
        "Never invent or alter product IDs."
    )

    result = _call_llm_structured(client, model, system_prompt, user_prompt, ProductMappingResult)

    # Programmatic post-generation verification against catalog.json
    valid_ids = {p["id"] for p in catalog}
    invalid_ids = [m.product_id for m in result.products if m.product_id not in valid_ids]
    if invalid_ids:
        raise RuntimeError(
            f"Hallucinated product_id(s) outside catalog.json detected: {invalid_ids}"
        )

    return result


# ---------------------------------------------------------------------------
# Step 3: MERMAID ARCHITECTURE DIAGRAM
# ---------------------------------------------------------------------------
def generate_mermaid(
    client: OpenAI,
    model: str,
    extracted: ExtractedRequirements,
    mapping: ProductMappingResult,
    catalog: list[dict[str, Any]],
) -> str:
    """Step 3: Generate a syntactically valid Mermaid flowchart diagram."""
    if not mapping.products:
        return "\n".join([
            "flowchart TB",
            '    REQ["Client Requirements"] --> GAP["Out-of-Catalog Capability Gap"]',
            '    GAP --> CLARIFY["Follow-up & Clarification Needed"]',
        ])

    catalog_by_id = {p["id"]: p for p in catalog}
    selected = [
        {
            "id": m.product_id,
            "name": catalog_by_id.get(m.product_id, {}).get("name", m.product_id),
            "category": catalog_by_id.get(m.product_id, {}).get("category", "Unknown"),
            "role": m.role,
        }
        for m in mapping.products
    ]

    resp = client.chat.completions.create(
        model=model,
        temperature=0.1,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a Cloud Presales Solution Architect. "
                    "Generate ONLY valid Mermaid flowchart syntax starting with 'flowchart TB'. "
                    "STRICT SYNTAX RULES:\n"
                    "1. Node IDs MUST contain ONLY letters, digits, and underscores ([A-Za-z0-9_]).\n"
                    "2. NEVER use the reserved keyword 'end' (or 'END') as a node ID.\n"
                    "3. ALWAYS wrap every node label in double quotes: NODE_ID[\"Label\"].\n"
                    "4. NEVER use parentheses () or square brackets [] inside any node label text.\n"
                    "5. Group components into subgraphs using 'subgraph SG_ID[\"Group Name\"]' and close with 'end'.\n"
                    "6. Do NOT include markdown fences or extra explanation."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Domain: {extracted.domain}\n"
                    f"Selected Services:\n{json.dumps(selected, ensure_ascii=False, indent=2)}"
                ),
            },
        ],
    )
    content = (resp.choices[0].message.content or "").strip()
    if not content:
        raise RuntimeError("Empty LLM response in generate_mermaid.")

    fence_match = re.search(r"```(?:mermaid)?\s*\n(.*?)```", content, re.DOTALL)
    if fence_match:
        content = fence_match.group(1).strip()
    return content


# ---------------------------------------------------------------------------
# Step 4: DRAFT PROPOSAL (100% Pure Python, 0 LLM Calls)
# ---------------------------------------------------------------------------
def _escape_md_cell(text: str) -> str:
    """Escape pipe characters and newlines so Markdown table columns stay intact."""
    return str(text).replace("|", r"\|").replace("\r\n", " ").replace("\n", " ")


def draft_proposal(
    scenario_id: str,
    extracted: ExtractedRequirements,
    mapping: ProductMappingResult,
    catalog: list[dict[str, Any]],
    mermaid_code: str,
) -> str:
    """Step 4: Deterministically assemble the Markdown proposal in pure Python."""
    catalog_by_id = {p["id"]: p for p in catalog}

    if mapping.products:
        product_rows = [
            f"| `{_escape_md_cell(m.product_id)}` | {_escape_md_cell(catalog_by_id[m.product_id]['name'])} | "
            f"{_escape_md_cell(catalog_by_id[m.product_id]['category'])} | "
            f"{_escape_md_cell(m.role)} — {_escape_md_cell(m.rationale)} |"
            for m in mapping.products
        ]
        table_block = (
            "| Product ID | Cloud Service | Category | Role & Rationale |\n"
            "|---|---|---|---|\n"
            + "\n".join(product_rows)
        )
    else:
        table_block = "_No catalog products matched the submitted requirements._"

    if mapping.unmapped_requirements:
        gap_lines = "\n".join(
            f"- **{u.requirement}**: {u.reason}" for u in mapping.unmapped_requirements
        )
    else:
        gap_lines = "- None identified; all extracted requirements map to catalog capabilities."

    req_bullets = "\n".join(f"- {r}" for r in extracted.functional_requirements) or "- None specified"
    nfr_bullets = "\n".join(f"- {n}" for n in extracted.non_functional_requirements) or "- None specified"
    const_bullets = "\n".join(f"- {c}" for c in extracted.constraints) or "- None specified"
    q_bullets = "\n".join(f"- {q}" for q in extracted.open_questions) or "- None specified"
    scale_str = ", ".join(extracted.scale_metrics) if extracted.scale_metrics else "To be sized"

    mapped_ids = {m.product_id for m in mapping.products}
    sec_bullets: list[str] = []
    if "vpc" in mapped_ids:
        sec_bullets.append(
            "- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets."
        )
    if mapped_ids & {"waf", "antiddos", "edgeone"}:
        sec_bullets.append(
            "- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic."
        )
    if mapped_ids & {"kms", "cam"}:
        sec_bullets.append(
            "- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`)."
        )
    if mapped_ids & {"cls", "monitor"}:
        sec_bullets.append(
            "- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting."
        )
    if not sec_bullets:
        if mapped_ids:
            sec_bullets.append(
                "- **Baseline Resilience:** Deploy mapped services across redundant availability zones with least-privilege access."
            )
        else:
            sec_bullets.append(
                "- **Capability Gap Notice:** Security and HA design pending clarification of out-of-catalog requirements."
            )

    exec_summary = (
        f"This proposal outlines a {extracted.domain} architecture for {extracted.client_summary}. "
        f"Based on the discovery notes, {len(mapping.products)} catalog product(s) were mapped "
        f"and {len(mapping.unmapped_requirements)} capability gap(s) were flagged for follow-up."
    )

    return f"""# Solution Architecture Proposal: {scenario_id}

## Executive Summary
- **Client Context:** {extracted.client_summary}
- **Domain:** {extracted.domain}
- **Detected Scale / Metrics:** {scale_str}

{exec_summary}

## Extracted Requirements

### Functional Requirements
{req_bullets}

### Non-Functional Requirements
{nfr_bullets}

### Constraints & Compliance
{const_bullets}

## Recommended Architecture

{table_block}

### Capability Gaps (Out-of-Catalog Requests)
{gap_lines}

## Architecture Diagram

```mermaid
{mermaid_code}
```

## Security & High Availability
{chr(10).join(sec_bullets)}

## Open Questions
{q_bullets}
"""


# ---------------------------------------------------------------------------
# Pipeline Runner
# ---------------------------------------------------------------------------
def run_pipeline(
    notes_path: str | Path,
    catalog_path: str | Path,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Execute the 4-step pipeline on 1 meeting notes file + catalog.json."""
    notes_path = Path(notes_path)
    catalog_path = Path(catalog_path)
    scenario_id = notes_path.stem

    if output_path is None:
        output_path = Path("outputs") / f"{scenario_id}.md"
    else:
        output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    raw_notes = notes_path.read_text(encoding="utf-8")
    catalog = load_catalog(catalog_path)
    client, model = _get_llm_client()

    extracted = extract_requirements(client, model, raw_notes)
    mapping = map_to_catalog(client, model, extracted, catalog)
    mermaid_code = generate_mermaid(client, model, extracted, mapping, catalog)
    proposal_md = draft_proposal(scenario_id, extracted, mapping, catalog, mermaid_code)

    output_path.write_text(proposal_md, encoding="utf-8")
    return {
        "scenario_id": scenario_id,
        "output_path": str(output_path),
        "extracted": extracted.model_dump(),
        "mapped_product_ids": [m.product_id for m in mapping.products],
        "unmapped_count": len(mapping.unmapped_requirements),
        "open_questions_count": len(extracted.open_questions),
        "mermaid_code": mermaid_code,
        "proposal_md": proposal_md,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run 4-step Presales Architect workflow on 1 scenario.")
    parser.add_argument("notes_path", help="Path to meeting notes .txt file")
    parser.add_argument("catalog_path", nargs="?", default="data/catalog.json", help="Path to catalog.json")
    parser.add_argument("-o", "--output", default=None, help="Output Markdown path (defaults to outputs/<stem>.md)")
    args = parser.parse_args()

    result = run_pipeline(args.notes_path, args.catalog_path, args.output)
    print(
        f"Generated: {result['output_path']} | "
        f"Products: {result['mapped_product_ids']} | "
        f"Unmapped: {result['unmapped_count']}"
    )


if __name__ == "__main__":
    main()
