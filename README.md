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
* **PoC 2 Media Scenarios (5) in `data/media_scenarios/`:**
  * Paired `(media_file, <stem>.json)` checklists for `scenario_01` through `scenario_05` (media files are git-ignored; checklists and `clean_notes_path` baselines are tracked in Git).

### Automated Evaluation Suites

* **PoC 1 (`eval.py`):** Validates **0 out-of-catalog IDs**, **Mermaid syntax validity**, **6 required Markdown sections**, **Ground Truth Recall (`>= 85%`)**, and **latency (`< 180s`)**.
* **PoC 2 (`eval_video.py`):** Validates **Technical Term Accuracy (`>= 85%`)**, **Requirement Recall (`>= 80%`) with `<= 10pp` drop vs. PoC 1 clean notes**, **0 hallucinated requirements** (valid `[MM:SS - MM:SS]` + verbatim `source_quote`), **Pydantic `MediaIngestResult` schema & PoC 1 integration**, and **latency (`< 300s`)**.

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
By default, LLM calls connect to a local OpenAI-compatible router (`http://localhost:20128/v1`). To use a remote OpenAI-compatible endpoint (and Groq Whisper for PoC 2):

```powershell
# PowerShell
$env:OPENAI_BASE_URL="https://api.openai.com/v1"
$env:OPENAI_MODEL="gpt-4o-mini"
$env:OPENAI_API_KEY="your-llm-api-key"

# Required for PoC 2 (Groq Whisper STT)
$env:GROQ_API_KEY="gsk_your_groq_api_key"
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
