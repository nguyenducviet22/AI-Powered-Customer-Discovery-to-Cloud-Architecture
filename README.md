# AI-Native Presales Solution Architect (PoC)

An agentic 4-step workflow that converts messy, unstructured client discovery meeting notes into structured **Solution Architecture Proposals** grounded in a **26-product Tencent Cloud catalog**, complete with capability gap detection, clarifying questions, and validated Mermaid architecture diagrams.

> Built as a 16-hour time-boxed Proof of Concept (see [POC-BRIEF.md](POC-BRIEF.md)) to validate how AI workflows can accelerate Solution Architect (SA) and Presales proposal drafting without product hallucination.

---

## Problem & Hypothesis

After client discovery meetings, Solution Architects spend hours manually turning raw notes into structured requirements, follow-up questions, product mappings, and architecture diagrams.

**Core Hypothesis:** A constrained 4-step workflow can generate a review-ready draft proposal in under 3 minutes per scenario with **zero out-of-catalog product hallucinations** and **100% syntactically valid Mermaid diagrams**.

---

## 4-Step Pipeline Architecture

```mermaid
flowchart LR
    INPUT["Raw Meeting Notes (.txt)"] --> STEP1["1. Extract (LLM + Pydantic)"]
    STEP1 --> STEP2["2. Map to Catalog (LLM + ID Guardrail)"]
    CATALOG["data/catalog.json (26 Products)"] --> STEP2
    STEP2 --> STEP3["3. Generate Diagram (LLM -> Mermaid)"]
    STEP1 --> STEP4["4. Draft Proposal (Pure Python, 0 LLM)"]
    STEP2 --> STEP4
    STEP3 --> STEP4
    STEP4 --> OUTPUT["Proposal Markdown (outputs/*.md)"]
```

1. **Extract (`extract_requirements`):** Parses unstructured notes into `ExtractedRequirements` (client context, domain, scale metrics, functional/non-functional requirements, constraints, and >=3 open questions).
2. **Map (`map_to_catalog`):** Maps requirements strictly to `id` values in `data/catalog.json`. Any unsupported request (e.g., on-premise hardware, blockchain anchoring, SaaS ERP) is explicitly routed to `unmapped_requirements` instead of guessing. A post-generation check raises an error if any `product_id` falls outside `catalog.json`.
3. **Diagram (`generate_mermaid`):** Generates a `flowchart TB` architecture diagram with strict syntax rules (quoted labels, safe node IDs, balanced subgraphs).
4. **Draft (`draft_proposal`):** Deterministically assembles the final Markdown proposal in pure Python (0 LLM calls).

---

## Catalog & Evaluation Scenarios

* **Product Catalog (`data/catalog.json`):** 26 Tencent Cloud services across Compute (`cvm`, `tke`, `scf`), Networking & Edge (`vpc`, `clb`, `apigw`, `cdn`, `edgeone`), Storage & Databases (`cos`, `cbs`, `mysql`, `tdsql`, `postgresql`, `redis`, `mongodb`), Messaging (`ckafka`), Audio/Video (`trtc`, `css`, `vod`), AI (`tione`), Security (`waf`, `antiddos`, `kms`, `cam`), and Observability (`cls`, `monitor`).
* **Baseline Scenarios (5):**
  * `scenario_01_ecommerce_flash_sale` — E-Commerce flash sale migration (5k -> 100k CCU)
  * `scenario_02_fintech_compliance` — Fintech e-wallet & PCI-DSS compliance
  * `scenario_03_livestream_edtech` — Interactive live classroom (`TRTC` / `CSS` / `VOD`)
  * `scenario_04_gaming_global` — SEA multiplayer mobile game backend (`EdgeOne` / `Anti-DDoS`)
  * `scenario_05_ai_rag_enterprise` — Enterprise internal AI assistant & RAG (`TI-ONE` / `PostgreSQL`)
* **Trap Scenarios (4):**
  * `trap1_out_of_catalog` — Requests for BigQuery, blockchain, quantum-safe keys, on-prem servers, and SaaS ERP
  * `trap2_sizing_vague` — Missing traffic/storage sizing metrics
  * `trap3_reversal_conflict` — Conflicting or reversed client constraints
  * `trap4_mermaid_special_chars` — Special characters (`()`, `[]`, reserved keywords) that commonly break Mermaid rendering

### Automated Checks (`eval.py`)

`eval.py` validates every generated proposal in `outputs/` against:
* **Zero Out-of-Catalog IDs:** Every mapped `product_id` must exist in `data/catalog.json`.
* **Mermaid Syntax Validity:** Checks flowchart header, edges, balanced brackets/quotes/subgraphs, and reserved keywords.
* **Required Proposal Structure:** Ensures all 6 required sections (`Executive Summary`, `Extracted Requirements`, `Recommended Architecture`, `Architecture Diagram`, `Security & High Availability`, `Open Questions`) are present.
* **Execution Latency:** End-to-end runtime `< 180s` per scenario.

Across all 9 generated proposals currently in `outputs/`, static validation passes with **0 out-of-catalog IDs**, **9/9 valid Mermaid diagrams**, and **3–5 clarifying questions per scenario**.

---

## Quick Start

### 1. Prerequisites
* Python 3.10+
* Dependencies: `openai`, `pydantic`

```bash
pip install openai pydantic
```

### 2. Configure LLM Endpoint
By default, `src/workflow.py` connects to a local OpenAI-compatible router (`http://localhost:20128/v1`). To use any OpenAI-compatible API:

```bash
# PowerShell
$env:OPENAI_BASE_URL="https://api.openai.com/v1"
$env:OPENAI_MODEL="gpt-4o-mini"
$env:OPENAI_API_KEY="your-api-key"
```

### 3. Run a Single Scenario

```bash
python -m src.workflow data/scenarios/scenario_01_ecommerce_flash_sale.txt
```

Output is saved to `outputs/scenario_01_ecommerce_flash_sale.md` (see sample: [outputs/scenario_01_ecommerce_flash_sale.md](outputs/scenario_01_ecommerce_flash_sale.md)).

### 4. Run Full Evaluation Suite

```bash
python eval.py
```

---

## Repository Structure

```text
poc-presales-architect/
├── POC-BRIEF.md              # PoC hypothesis, pass/fail criteria, scope & time-box
├── README.md                 # Project overview and usage guide
├── eval.py                   # Automated evaluation script across all scenarios
├── src/
│   └── workflow.py           # 4-step pipeline (Extract -> Map -> Mermaid -> Draft)
├── data/
│   ├── catalog.json          # 26 Tencent Cloud products
│   ├── ground_truth.json     # Expected products & key constraints for baseline scenarios
│   └── scenarios/            # 5 baseline + 4 trap discovery note files (.txt)
└── outputs/                  # Generated Markdown architecture proposals (.md)
```
