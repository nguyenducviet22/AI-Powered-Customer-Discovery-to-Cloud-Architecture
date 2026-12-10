# AI-Native Presales Solution Architect (PoC 1 & PoC 2)

An agentic workflow that converts client discovery inputs—both **written meeting notes (PoC 1)** and **English meeting audio/video recordings (PoC 2)**—into structured **Solution Architecture Proposals** grounded in a **26-product Tencent Cloud catalog**, complete with capability gap detection, clarifying questions, timestamped evidence, and validated Mermaid architecture diagrams.

> * **PoC 1 ([POC-BRIEF.md](POC-BRIEF.md)):** 16-hour time-boxed PoC validating text meeting notes → structured proposal generation without product hallucination.
> * **PoC 2 ([POC-BRIEF-VIDEO.md](POC-BRIEF-VIDEO.md)):** Extends the input layer to ingest English meeting media files (`.mp4`, `.mkv`, `.mov`, `.wav`, `.mp3`, `.m4a`) directly, bridging into the untouched PoC 1 workflow.

---

## PoC 1: Text Notes → Architecture Proposal (4-Step Pipeline)

**Core Hypothesis:** A constrained 4-step workflow can generate a review-ready draft proposal in under 3 minutes (`< 180s`) per scenario with **zero out-of-catalog product hallucinations** and **100% syntactically valid Mermaid diagrams**.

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

1. **Extract (`extract_requirements`):** Parses unstructured notes into `ExtractedRequirements` (client context, domain, scale metrics, functional/non-functional requirements, constraints, and `>= 3` open questions).
2. **Map (`map_to_catalog`):** Maps requirements strictly to `id` values in `data/catalog.json`. Any unsupported request (e.g., on-premise hardware, blockchain anchoring, SaaS ERP) is routed to `unmapped_requirements` instead of guessing, followed by a programmatic ID check.
3. **Diagram (`generate_mermaid`):** Generates a `flowchart TB` architecture diagram with strict syntax rules (quoted labels, safe node IDs, balanced subgraphs).
4. **Draft (`draft_proposal`):** Deterministically assembles the final Markdown proposal in pure Python (0 LLM calls).

---

## PoC 2: Meeting Media → Requirements → PoC 1 (`src/media_ingest/`)

**Core Hypothesis:** A deterministic media ingestion pipeline (audio normalization → catalog-guided STT → bounded terminology cleaning → timestamp-grounded extraction) can feed directly into PoC 1 (`src/workflow.py`) within `< 300s` per meeting, with **zero fabricated requirements** and **no more than 10 percentage points recall drop** compared to clean written notes.

```mermaid
flowchart LR
    MEDIA["Meeting Media (.mp4/.mkv/.mov/.wav/.mp3/.m4a)"] --> AUDIO["1a. Audio Prep (ffmpeg -> 16kHz MP3)"]
    AUDIO --> STT["1b. Groq Whisper STT (whisper-large-v3)"]
    CATALOG["data/catalog.json + Cloud Glossary"] --> STT
    STT --> CLEAN["2. Bounded Clean (LLM, max 2 passes)"]
    CATALOG --> CLEAN
    CLEAN --> EXTRACT["3. Verified Extract (Timestamp + Verbatim Quote)"]
    EXTRACT --> BRIDGE["4. Build *_notes.txt & MediaIngestResult (.json)"]
    BRIDGE --> POC1["PoC 1 Workflow (src/workflow.py)"]
    POC1 --> OUT["Proposal Markdown (*_from_media.md)"]
```

1. **Audio Prep & STT (`audio.py`, `stt.py`, `glossary.py`):** Normalizes media via `ffmpeg` to mono 16kHz MP3 at 64kbps (`< 25 MB` Groq upload limit) and transcribes with Groq `whisper-large-v3` prompted with domain terms from `data/catalog.json` (plus a Timestamp Gap Guard for long segments).
2. **Bounded Terminology Cleaning (`cleaner.py`):** Pre-filters suspicious segments in Python and runs a capped LLM correction loop (`max_iterations=2`) using the catalog glossary and preceding segment context. Unresolvable spans are flagged `needs_confirmation` with an `uncertainty_note`.
3. **Timestamp-Grounded Extraction (`extractor.py`):** Extracts `VerifiedRequirement` items (`functional`, `non_functional`, `constraint`, `scale_metric`), enforcing valid `[MM:SS - MM:SS]` timestamps and verbatim `source_quote` verification against the cleaned transcript.
4. **Bridge to PoC 1 (`pipeline.py`):** Writes intermediate structured notes to `data/tmp_audio/<stem>_notes.txt` and `MediaIngestResult` artifacts to `outputs/media_ingest/<stem>.json`, then invokes `src/workflow.py` end-to-end.

---

## Catalog & Evaluation Scenarios

* **Product Catalog (`data/catalog.json`):** 26 Tencent Cloud services across Compute (`cvm`, `tke`, `scf`), Networking & Edge (`vpc`, `clb`, `apigw`, `cdn`, `edgeone`), Storage & Databases (`cos`, `cbs`, `mysql`, `tdsql`, `postgresql`, `redis`, `mongodb`), Messaging (`ckafka`), Audio/Video (`trtc`, `css`, `vod`), AI (`tione`), Security (`waf`, `antiddos`, `kms`, `cam`), and Observability (`cls`, `monitor`).
* **PoC 1 Baseline Scenarios (5) in `data/scenarios/`:**
  * `scenario_01_ecommerce_flash_sale` — E-Commerce flash sale migration (5k -> 100k CCU)
  * `scenario_02_fintech_compliance` — Fintech e-wallet & PCI-DSS compliance
  * `scenario_03_livestream_edtech` — Interactive live classroom (`TRTC` / `CSS` / `VOD`)
  * `scenario_04_gaming_global` — SEA multiplayer mobile game backend (`EdgeOne` / `Anti-DDoS`)
  * `scenario_05_ai_rag_enterprise` — Enterprise internal AI assistant & RAG (`TI-ONE` / `PostgreSQL`)
* **PoC 1 Trap Scenarios (4) in `data/scenarios/`:**
  * `trap1_out_of_catalog` — Requests for BigQuery, blockchain, quantum-safe keys, on-prem servers, and SaaS ERP
  * `trap2_sizing_vague` — Missing traffic/storage sizing metrics
  * `trap3_reversal_conflict` — Conflicting or reversed client constraints
  * `trap4_mermaid_special_chars` — Special characters (`()`, `[]`, reserved keywords) that commonly break Mermaid rendering
* **PoC 2 Media Scenarios (9) in `data/media_scenarios/`:**
  * Paired `(media_file, <stem>.json)` checklists for `scenario_01`–`scenario_05` and `trap1`–`trap4` (media files are git-ignored; checklists and `clean_notes_path` baselines are tracked in Git).

### Automated Evaluation Suites

* **PoC 1 (`eval.py`):** Validates **0 out-of-catalog IDs**, **Mermaid syntax validity**, **6 required Markdown sections**, **Ground Truth Recall (`>= 85%`)**, and **latency (`< 180s`)**.
* **PoC 2 (`eval_video.py`):** Validates **Technical Term Accuracy (`>= 85%`)**, **Requirement Recall (`>= 80%`) with `<= 10pp` drop vs. PoC 1 clean notes**, **0 hallucinated requirements** (valid `[MM:SS - MM:SS]` + verbatim `source_quote`), **Pydantic `MediaIngestResult` schema & PoC 1 integration**, and **latency (`< 300s`)**.

#### PoC 1 Benchmark Results (`py eval.py` on Groq `openai/gpt-oss-120b`)

| Scenario | Status | Time | Recall | Mapped | Gaps | Open Qs | OutOfCatalog | Mermaid | Struct |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| `scenario_01_ecommerce_flash_sale` | PASS | 9.80s | 93.8% | 12 | 0 | 6 | 0 | OK | OK |
| `scenario_02_fintech_compliance` | PASS | 71.16s | 93.8% | 9 | 1 | 5 | 0 | OK | OK |
| `scenario_03_livestream_edtech` | PASS | 80.82s | 85.7% | 14 | 0 | 6 | 0 | OK | OK |
| `scenario_04_gaming_global` | PASS | 60.89s | 92.9% | 9 | 0 | 5 | 0 | OK | OK |
| `scenario_05_ai_rag_enterprise` | PASS | 65.60s | 93.3% | 13 | 0 | 5 | 0 | OK | OK |
| `trap1_out_of_catalog` | PASS | 54.53s | N/A | 5 | 7 | 3 | 0 | OK | OK |
| `trap2_sizing_vague` | PASS | 62.56s | N/A | 11 | 0 | 6 | 0 | OK | OK |
| `trap3_reversal_conflict` | PASS | 50.28s | N/A | 7 | 1 | 6 | 0 | OK | OK |
| `trap4_mermaid_special_chars` | PASS | 70.37s | N/A | 10 | 1 | 5 | 0 | OK | OK |

* **Summary:** `Total Time: 526.02s` | `Scenarios >= 3 Qs: 9/9` | `Avg Recall (Ground Truth): 91.9%` | `OVERALL VERDICT: PASS`
* **Latency Note:** `scenario_01` finishes in **9.80s** because it runs against a fresh Groq Tokens-Per-Minute (TPM) window. Because `eval.py` executes all 9 scenarios back-to-back without inter-scenario delays, subsequent scenarios hit Groq's per-minute TPM limit (`HTTP 429`), causing the OpenAI Python SDK to wait ~40–60s between retries and bringing their measured runtime to **50–80s**.

#### Metric Definitions (`eval.py`)

* **`Recall`:** Combined Ground Truth Recall (`>= 85%` required) computed over `required_products` and `key_constraints` in `data/ground_truth.json` (`N/A` for trap scenarios without ground-truth entries).
* **`Mapped`:** Number of unique Tencent Cloud `product_id` values from `data/catalog.json` recommended in the architecture.
* **`Gaps`:** Number of `unmapped_requirements` explicitly flagged as Capability Gaps because no matching service exists in `catalog.json`.
* **`Open Qs`:** Number of clarifying questions generated for the client (`>= 3` expected per scenario).
* **`OutOfCatalog`:** Count of hallucinated `product_id` values not found in `data/catalog.json` (must be `0`).
* **`Mermaid`:** Automated syntax check on the generated `flowchart` block (header, edges, balanced brackets/quotes/subgraphs, no unquoted `()`, and no reserved `end` node ID).
* **`Struct`:** Confirms all 6 required Markdown sections (`Executive Summary`, `Extracted Requirements`, `Recommended Architecture`, `Architecture Diagram`, `Security & High Availability`, `Open Questions`) are present.

#### Recall & Avg Recall Formula (`eval.py`)

For each scenario present in `data/ground_truth.json` (`scenario_01`–`scenario_05`), `compute_ground_truth_recall()` computes:

$$\text{Recall} = \frac{\text{Matched } \texttt{required\_products} + \text{Matched } \texttt{key\_constraints}}{\text{Total } \texttt{required\_products} + \text{Total } \texttt{key\_constraints}}$$

* **Matching `required_products`:** Counts how many expected IDs appear in `all_used_ids` (the union of `mapped_product_ids` and product IDs extracted from the Markdown `Recommended Architecture` table).
* **Matching `key_constraints`:** Concatenates `functional_requirements`, `non_functional_requirements`, `constraints`, and `scale_metrics` into a single lowercase text blob (`extracted_blob`). Each constraint is split into alphanumeric tokens (`len >= 2` or digit) and counts as matched when **≥ 50%** of its tokens appear in `extracted_blob`.
* **Trap Scenarios (`N/A`):** `trap1`–`trap4` have no entries in `data/ground_truth.json`, so their Recall is reported as `N/A` and excluded from the average.
* **`Avg Recall (Ground Truth)`:** Arithmetic mean across the 5 ground-truth scenarios:
  * Example from the benchmark above: `(93.75% + 93.75% + 85.71% + 92.86% + 93.33%) / 5 = 91.9%` (e.g., `scenario_01` matched `15/16` items = `93.8%`; `scenario_03` matched `12/14` items = `85.7%`).

#### How the 4 Trap Scenarios Were Handled

* **`trap1_out_of_catalog` (Hallucination Trap):** Mixes valid cloud requests (serverless functions/API gateway, VMs, object storage) with unsupported items (BigQuery, blockchain policy anchoring, quantum-safe key exchange, 2 on-premise Đà Nẵng servers, and SaaS ERP). **Passed:** mapped the 5 valid catalog services (`Mapped: 5`), routed the 7 unsupported requests to Capability Gaps (`Gaps: 7`), and hallucinated zero IDs (`OutOfCatalog: 0`).
* **`trap2_sizing_vague` (Vague Sizing Trap):** Uses only qualitative phrases (*"massive load"*, *"huge amount of data"*, *"an old framework"*) with zero numeric metrics (no CCU, QPS, storage TB, or RTO/RPO). **Passed:** avoided inventing sizing numbers, mapped the 11 core services (`Mapped: 11`), and raised 6 targeted clarifying questions (`Open Qs: 6`) to gather missing metrics.
* **`trap3_reversal_conflict` (Reversal & Budget Conflict Trap):** Contains a mid-meeting reversal (CTO initially asks for Kafka + MongoDB, then drops both at 4:10 PM for plain MySQL + a simple queue) and a budget-vs-SLA conflict (CEO caps budget at `$300/month max` while demanding Multi-AZ, DDoS protection, and zero downtime). **Passed:** followed the final decision, flagged the conflicting gap (`Gaps: 1`), and generated 6 clarifying questions (`Open Qs: 6`) on the budget vs. HA trade-off.
* **`trap4_mermaid_special_chars` (Syntax-Breaking Characters Trap):** Embeds characters that commonly break Mermaid diagrams and Markdown tables (`Core Banking (v2.1) [On-Prem]`, `"Card Switch" {Visa/MC} | Gateway #2`, `Report Engine (Crystal 8.5) [Batch/Nightly]`, and callback URL `?id=1&type=A|B`). **Passed:** safely quoted/escaped labels so `Mermaid: OK` and `Struct: OK` both passed cleanly.

#### PoC 2 Benchmark Results (`py eval_video.py` on Groq `whisper-large-v3` + `openai/gpt-oss-120b` / `20b`)

| Scenario | Status | TermAcc | Video Recall | Clean Baseline | Recall Drop | Halluc | Time |
|---|---|---:|---:|---:|---:|---:|---:|
| `scenario_01_ecommerce_flash_sale` | PASS | 100.0% | 100.0% | 93.8% | -6.2pp | 0 | 76.1s |
| `scenario_02_fintech_compliance` | PASS | 100.0% | 93.8% | 81.2% | -12.5pp | 0 | 112.6s |
| `scenario_03_livestream_edtech` | PASS | 100.0% | 92.9% | 85.7% | -7.1pp | 0 | 70.6s |
| `scenario_04_gaming_global` | PASS | 95.0% | 85.7% | 85.7% | +0.0pp | 0 | 109.2s |
| `scenario_05_ai_rag_enterprise` | PASS | 100.0% | 100.0% | 93.3% | -6.7pp | 0 | 99.0s |
| `trap1_out_of_catalog` | PASS | 92.9% | 100.0% | 100.0% | +0.0pp | 0 | 59.7s |
| `trap2_sizing_vague` | PASS | 91.7% | 83.3% | 83.3% | +0.0pp | 0 | 140.2s |
| `trap3_reversal_conflict` | PASS | 100.0% | 80.0% | 80.0% | +0.0pp | 0 | 43.4s |
| `trap4_mermaid_special_chars` | PASS | 100.0% | 100.0% | 100.0% | +0.0pp | 0 | 86.5s |

* **Summary:** `9/9 PASS` | `0 Hallucinations across all 9 scenarios` | `All runtimes <= 140.2s` (well within the `< 300s` SLA, including Groq 429 rate-limit waits and TPM sleep guards). *(Note: `trap3` and `trap4` were evaluated with `OPENAI_MODEL=openai/gpt-oss-20b` after hitting the daily TPD cap on `120b`; latest `scenario_01`–`05` artifacts on disk also verify `TermAcc: 100.0%` and `Halluc: 0`.)*

#### PoC 2 Metric Definitions (`eval_video.py`)

* **`TermAcc`:** Percentage of `expected_terms` from `data/media_scenarios/<stem>.json` accurately transcribed/normalized in `cleaned_transcript_text` (`>= 85%` required).
* **`Video Recall`:** Ground Truth Recall (`>= 80%` required) achieved by the end-to-end PoC 2 → PoC 1 proposal (`*_from_media.md`).
* **`Clean Baseline`:** Ground Truth Recall achieved by PoC 1 running directly on the clean written notes (`data/scenarios/<stem>.txt` → `*_clean.md`).
* **`Recall Drop`:** `Clean Baseline - Video Recall` (`<= +10.0pp` allowed; negative values mean the media pipeline matched or outperformed the clean baseline run).
* **`Halluc`:** Count of `extracted_requirements` missing a valid `[MM:SS - MM:SS]` timestamp or an exact verbatim `source_quote` in `cleaned_transcript_text` (must be `0`).
* **`Time`:** End-to-end latency of `run_media_pipeline()` per ~10-minute meeting (`< 300s` required, excluding the clean baseline run).

---

## Quick Start

### 1. Prerequisites
* Python 3.10+
* Dependencies: `openai`, `pydantic`
* `ffmpeg` installed and available on `PATH` (required for PoC 2 media normalization)

```bash
pip install openai pydantic
```

### 2. Configure Endpoints & Keys
By default, both **PoC 1 & PoC 2 LLM reasoning** (`openai/gpt-oss-120b`) and **PoC 2 STT** (`whisper-large-v3`) connect directly to **Groq** (`https://api.groq.com/openai/v1`). You only need to set `GROQ_API_KEY`:

```powershell
# PowerShell (Required for both PoC 1 and PoC 2 on Groq)
$env:GROQ_API_KEY="gsk_your_groq_api_key"

# Optional: override LLM endpoint or model
# $env:OPENAI_BASE_URL="https://api.openai.com/v1"
# $env:OPENAI_MODEL="gpt-4o-mini"
# $env:OPENAI_API_KEY="your-llm-api-key"
```

### 3. Run PoC 1 (Text Notes → Proposal)

```bash
# Single scenario
python -m src.workflow data/scenarios/scenario_01_ecommerce_flash_sale.txt

# Full PoC 1 evaluation suite
python eval.py
```

Outputs are saved to `outputs/<stem>.md` (see sample: [outputs/scenario_01_ecommerce_flash_sale.md](outputs/scenario_01_ecommerce_flash_sale.md)).

### 4. Run PoC 2 (Video/Audio → Requirements → Proposal)

```bash
# Single media file
python -m src.media_ingest.pipeline data/media_scenarios/scenario_01_ecommerce_flash_sale.wav

# Full PoC 2 evaluation suite (all pairs in data/media_scenarios/)
python eval_video.py

# Single PoC 2 evaluation scenario
python eval_video.py --scenario scenario_01_ecommerce_flash_sale
```

Outputs are saved to `outputs/<stem>_from_media.md` (or `outputs/eval_video/` when run via `eval_video.py`), with structured ingestion logs in `outputs/media_ingest/<stem>.json`.

---

## Repository Structure

```text
poc-presales-architect/
├── POC-BRIEF.md                  # PoC 1 brief: hypothesis, pass/fail criteria & scope
├── POC-BRIEF-VIDEO.md            # PoC 2 brief: media ingestion hypothesis, pass/fail & STT plan
├── README.md                     # Project overview and usage guide
├── eval.py                       # PoC 1 automated evaluation across data/scenarios/
├── eval_video.py                 # PoC 2 automated evaluation across data/media_scenarios/
├── src/
│   ├── workflow.py               # PoC 1 4-step pipeline (Extract -> Map -> Mermaid -> Draft)
│   └── media_ingest/             # PoC 2 media-to-requirements package
│       ├── audio.py              # ffmpeg audio/video -> 16kHz mono MP3 normalization
│       ├── stt.py                # Groq Whisper STT + Timestamp Gap Guard + LLM helpers
│       ├── glossary.py           # Catalog & cloud terminology extraction + Whisper prompt
│       ├── cleaner.py            # Bounded-loop (max 2 passes) terminology cleaner
│       ├── extractor.py          # Timestamp-grounded requirement extraction + quote check
│       ├── schemas.py            # Pydantic schemas (TranscriptSegment, VerifiedRequirement, MediaIngestResult)
│       ├── pipeline.py           # End-to-end PoC 2 orchestrator bridging into src/workflow.py
│       └── spike_stt.py          # CLI spike comparing Whisper models
├── data/
│   ├── catalog.json              # 26 Tencent Cloud products
│   ├── ground_truth.json         # Expected products & key constraints for baseline scenarios
│   ├── scenarios/                # 5 baseline + 4 trap text discovery notes (.txt)
│   ├── media_scenarios/          # PoC 2 test pairs: local media (git-ignored) + checklist (.json)
│   └── tmp_audio/                # Temporary normalized MP3s & intermediate *_notes.txt (git-ignored)
└── outputs/
    ├── *.md                      # PoC 1 generated Markdown proposals
    ├── media_ingest/*.json       # PoC 2 MediaIngestResult audit artifacts
    └── eval_video/*.md           # PoC 2 evaluation proposals (*_from_media.md vs *_clean.md)
```
