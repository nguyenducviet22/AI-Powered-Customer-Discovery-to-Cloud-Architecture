# PoC 2 Brief: Media-to-Requirements Pipeline (Video/Audio Meeting Ingestion)

## 1. Problem Statement & Core Hypothesis

### Problem Statement
In real-world Pre-Sales engagements, Solution Architects (SAs) and Sales Representatives often record audio or video of client discovery meetings rather than having clean written notes ready. Re-listening to full recordings to extract technical requirements, verify context, and cross-check details during architecture reviews is time-consuming and prone to missing critical information.

PoC 1 (`src/workflow.py`, `eval.py`) addressed converting clean text meeting notes into structured requirements, product mappings grounded in `data/catalog.json`, and Mermaid architecture diagrams. PoC 2 extends the input layer to ingest **English-language meeting media files** directly, supporting:
* **Video:** `.mp4`, `.mkv`, `.mov`
* **Audio:** `.wav`, `.mp3`, `.m4a`

### Core Hypothesis
A deterministic pipeline that sequentially performs:
1. Lightweight audio normalization (`ffmpeg` mono 16kHz MP3 at 64kbps),
2. Speech-to-Text (STT) transcription guided by domain vocabulary from `data/catalog.json`,
3. Bounded terminology correction (with a `needs_confirmation` flag for low-confidence terms), and
4. Timestamp-grounded requirement extraction (with verbatim transcript quotes) conforming to PoC 1's Pydantic input schema

can produce a requirements specification accurate enough to pass directly into `src/workflow.py` without degrading output quality beyond an acceptable threshold and without fabricating requirements outside the meeting recording.

---

## 2. Pass / Fail Criteria (Evaluation Benchmarks)

Evaluated across **5 synthetic discovery meetings** (approximately **10 minutes each**, in English) against a pre-written ground-truth checklist:

### Pass Conditions (All must be met)
1. **Technical Term Accuracy in Transcript:** $\ge 85\%$ of technical terms (Tencent Cloud service names, cloud acronyms, compliance standards, and metrics) are transcribed accurately.
2. **Requirement Recall:** $\ge 80\%$ of ground-truth requirements are extracted, with a drop of **no more than 10 percentage points** compared to running PoC 1 on clean written notes.
3. **Zero Hallucinated Requirements:** Every extracted requirement must include a **timestamp** (`[MM:SS - MM:SS]`) and a **verbatim source quote** from the transcript; no requirement may be inferred or fabricated outside the recording.
4. **Pydantic Schema & PoC 1 Compatibility:** All outputs strictly conform to the Pydantic schema and can be passed directly into `src/workflow.py` to generate Product Mapping, Mermaid diagrams, and Markdown proposals.
5. **Processing Latency:** End-to-end runtime $< 5\text{ minutes}$ per ~10-minute meeting (from media ingestion to final output).

### Fail Conditions
* Missing any threshold defined in the 5 Pass Conditions above.
* The pipeline fabricates requirements or attaches timestamp evidence that does not match the actual transcript content.

---

## 3. Scope Boundaries (Out-of-Scope)

To keep PoC 2 lean and focused on validating the core hypothesis, the following items are **explicitly excluded**:
* Vietnamese speech and Vietnamese-English code-switching (deferred to a later phase).
* User interface (Web UI / Desktop UI).
* User authentication, login, or role-based access control (RBAC), and multi-user concurrency.
* Accurate speaker diarization.
* Video or audio recordings longer than $> 30\text{ minutes}$.
* Email, Slack, or external notification integrations.
* Real customer data (synthetic/simulated meetings only).

---

## 4. Workflow Architecture

PoC 2 uses a **fixed, deterministic workflow architecture**, employing an agent with a **bounded loop** only at the terminology correction step:

```text
[Media Input: .mp4/.mkv/.mov/.wav/.mp3/.m4a]
        │
        ▼
(1) Media Normalization (`ffmpeg`)
    - Mono, 16kHz, MP3 64kbps (< 15 MB for 10–30 min recordings)
        │
        ▼
(2) Speech-to-Text (`Groq Whisper API`)
    - Prompted with vocabulary from `data/catalog.json` + cloud glossary
    - Output: segments with timestamps [MM:SS - MM:SS]
        │
        ▼
(3) Bounded Terminology Correction Agent (capped loop, e.g., max 1–2 passes)
    - Normalizes misheard cloud/Tencent Cloud terms using surrounding context
    - Sets `needs_confirmation = True` for ambiguous terms or segments
        │
        ▼
(4) Timestamp-Grounded Requirement Extraction (Pydantic Schema)
    - Extracts requirements with timestamps + verbatim quotes
    - Converts output into the format compatible with `src/workflow.py`
        │
        ▼
(5) PoC 1 Downstream (`src/workflow.py` - untouched, no modifications)
    - Catalog product mapping (`catalog.json`) -> Mermaid diagram -> Draft Proposal
```

**Control Principles:**
* No open-ended multi-agent loops or unbounded retries.
* Any uncertain terminology correction must preserve traceability and raise `needs_confirmation` for SA review.
* PoC 1 code (`src/workflow.py`, `eval.py`) must remain strictly untouched.

---

## 5. STT Selection Notes & Spike Plan

* **STT Provider Choice:** Uses **Groq Whisper API** (via the OpenAI-compatible endpoint `https://api.groq.com/openai/v1`) because direct access to Tencent Cloud ASR is not available within this PoC's scope.
* **File Size Constraint:** Groq API enforces a 25 MB upload limit. Converting input media to mono 16kHz MP3 at 64kbps (`-vn -ac 1 -ar 16000 -b:a 64k`) keeps 10–30 minute recordings at ~4.8–14.4 MB (always under 15 MB).
* **Pre-Pipeline Spike Plan:**
  * Run an evaluation spike (`src/media_ingest/spike_stt.py`) comparing `whisper-large-v3` and `whisper-large-v3-turbo` across **2–3 test media files**.
  * Measure actual runtime, technical term recognition accuracy against `--terms`, and segment timestamp quality (`[MM:SS - MM:SS]`) before locking the default STT model for the main pipeline.
