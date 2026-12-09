"""Glossary extraction and concise Whisper prompt builder from catalog.json."""

from __future__ import annotations

import json
import re
from pathlib import Path

DEFAULT_CATALOG_PATH = Path(__file__).resolve().parents[2] / "data" / "catalog.json"
DEFAULT_WHISPER_PROMPT_MAX_CHARS = 450

STANDARD_CLOUD_TERMS: list[str] = [
    "Kubernetes",
    "MySQL",
    "Redis",
    "Kafka",
    "Multi-AZ",
    "VPC",
    "CDN",
    "WAF",
    "Load Balancer",
    "Object Storage",
    "COS",
    "TKE",
    "TDSQL",
    "CKafka",
    "RTO",
    "RPO",
    "PCI-DSS",
    "autoscaling",
    "failover",
    "microservices",
    "Tencent Cloud",
    "latency",
]


def _dedupe_preserve_order(terms: list[str]) -> list[str]:
    """Deduplicate terms case-insensitively while preserving order."""
    seen: set[str] = set()
    unique: list[str] = []
    for raw in terms:
        term = raw.strip()
        if not term:
            continue
        key = term.lower()
        if key not in seen:
            seen.add(key)
            unique.append(term)
    return unique


def extract_catalog_terms(
    catalog_path: str | Path = DEFAULT_CATALOG_PATH,
    include_keywords: bool = True,
) -> list[str]:
    """Extract service names, product IDs, and technical keywords from catalog.json."""
    path = Path(catalog_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Catalog file not found: '{path}'")

    data = json.loads(path.read_text(encoding="utf-8"))
    products = data.get("products", [])

    primary_terms: list[str] = list(STANDARD_CLOUD_TERMS)
    keyword_terms: list[str] = []

    for product in products:
        name = str(product.get("name", "")).strip()
        prod_id = str(product.get("id", "")).strip()
        if name:
            primary_terms.append(name)
        if prod_id:
            primary_terms.append(prod_id.upper() if len(prod_id) <= 5 else prod_id)
        if include_keywords:
            for kw in product.get("keywords", []):
                keyword_terms.append(str(kw).strip())

    return _dedupe_preserve_order(primary_terms + keyword_terms)


def _extract_core_whisper_terms(catalog_path: str | Path = DEFAULT_CATALOG_PATH) -> list[str]:
    """Build a compact ordered list of core terms/acronyms for Whisper prompting."""
    path = Path(catalog_path)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Catalog file not found: '{path}'")

    data = json.loads(path.read_text(encoding="utf-8"))
    products = data.get("products", [])

    core: list[str] = list(STANDARD_CLOUD_TERMS)
    for product in products:
        name = str(product.get("name", "")).strip()
        prod_id = str(product.get("id", "")).strip()
        # Prefer short acronym in parentheses if present (e.g. CVM, TKE, SCF, CLB, COS, WAF, TRTC)
        paren_match = re.search(r"\(([^)]+)\)", name)
        if paren_match:
            core.append(paren_match.group(1).strip())
        elif prod_id:
            core.append(prod_id.upper() if len(prod_id) <= 5 else prod_id)
        elif name:
            core.append(name)

    return _dedupe_preserve_order(core)


DEFAULT_WHISPER_PROMPT = (
    "Cloud architecture meeting discussing Kubernetes, TKE, MySQL, TDSQL, Redis, "
    "Kafka, CKafka, VPC, Multi-AZ, CDN, WAF, object storage, COS, RTO, RPO, "
    "PCI-DSS, autoscaling, and failover."
)


def build_whisper_prompt(
    catalog_path: str | Path = DEFAULT_CATALOG_PATH,
    max_chars: int = 220,
) -> str:
    """Return a short natural-language context prompt (< 220 chars) for Whisper.

    A concise natural sentence avoids Whisper word-repetition and segment-skipping
    artifacts caused by dense keyword lists.
    """
    _ = catalog_path  # Kept for signature compatibility; catalog terms remain in extract_catalog_terms()
    if max_chars <= 0:
        return ""
    if len(DEFAULT_WHISPER_PROMPT) <= max_chars:
        return DEFAULT_WHISPER_PROMPT
    return DEFAULT_WHISPER_PROMPT[:max_chars].rsplit(" ", 1)[0].rstrip(",.") + "."
