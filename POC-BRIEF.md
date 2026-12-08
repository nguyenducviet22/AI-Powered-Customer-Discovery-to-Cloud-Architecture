# PoC Brief: Pre-Sales Assistant (Meeting Notes to Draft Architecture)

## 1. Problem Statement & Target Users
* **Target Users:** Solution Architects (SAs) and Sales Representatives.
* **Problem:** After client discovery meetings, SAs and sales reps spend hours manually converting messy, unstructured meeting notes into structured requirements, lists of missing information/follow-up questions, initial architecture diagrams, and mapped product lists.

## 2. Core Hypothesis
An agentic workflow that sequentially:
1. Extracts functional and technical requirements from unstructured meeting notes,
2. Identifies information gaps and generates clarifying questions,
3. Maps requirements strictly to a predefined product catalog, and
4. Generates a Mermaid architecture diagram

can produce a structured draft of sufficient quality that a Solution Architect only needs to review and refine it rather than build it from scratch.

## 3. Pass / Fail Criteria (Evaluation Benchmarks)
Evaluated across **7-8 synthetic meeting scenarios** against a pre-written ground-truth checklist created prior to running the workflow:

### Pass Conditions (All must be met)
* **Requirement Recall:** $\ge 85\%$ of ground-truth requirements extracted per scenario.
* **Zero Product Hallucination:** `0` products outside the provided catalog (inventing or naming any uncatalogued product results in an automatic fail).
* **Diagram Validity:** `100%` of generated Mermaid diagrams render cleanly without syntax errors.
* **Execution Latency:** End-to-end runtime $< 3\text{ minutes}$ per scenario.
* **Clarifying Question Quality:** At least `3 out of 5` scenarios generate $\ge 3$ reasonable, context-relevant clarifying questions (manually graded against the ground-truth checklist).

### Fail Conditions
* Missing any threshold defined in the Pass Conditions above.
* The agent fabricates products or silently falls back to generic recommendations when a scenario asks for capabilities absent from the catalog.

## 4. Scope Boundaries (Thinnest Slice)
### In-Scope
* Text input of raw/messy meeting notes.
* Structured JSON/Markdown output containing: extracted requirements, clarifying questions, mapped catalog product IDs/names, and valid Mermaid diagram code.
* CLI script or minimal single-page runner + automated evaluation script for programmatic checks (catalog membership, Mermaid syntax validation, runtime).

### Out-of-Scope (Explicitly Excluded)
* Real pricing, discounting, or commercial quote generation.
* User authentication, login, or role-based access control (RBAC).
* Multi-user concurrency or session persistence.
* Audio/video file ingestion or speech-to-text transcription.
* PowerPoint (`.pptx`) deck generation or polished frontend UI.

## 5. Primary Technical Risk & Mitigation
* **Biggest Risk:** Without grounding in a real product catalog, the LLM will hallucinate product names or default to generic answers—reducing the system to a thin "ChatGPT wrapper."
* **Mitigation:**
  * Curate a structured catalog of **20–30 real products/modules** from public documentation (`data/catalog.json`).
  * Enforce strict selection constraints (Structured Outputs / schema validation and post-generation ID verification against `catalog.json`) so the agent can only reference valid catalog entries or explicitly flag a capability gap.

## 6. Test Dataset & Ground Truth
* **Catalog:** 20–30 items derived from public product documentation.
* **Scenarios & Ground Truth:** 7–8 synthetic meeting scenarios (5 baseline + 2–3 custom trap scenarios) plus a pre-written answer checklist (`ground_truth.json`), including deliberate **"trap" scenarios** containing out-of-catalog requests to stress-test hallucination guardrails *(to be supplied by the project owner before evaluation runs)*.

## 7. Time-Box
* **Duration:** **2 days (16 working hours total)**.
* All development, prompt/workflow tuning, and evaluation runs must conclude within this 16-hour window for a Go / Pivot / Stop decision.

## 8. Post-PoC Code Disposition
* **Throwaway / Reference Code:** Code produced during this PoC is strictly for hypothesis validation. No mock fallbacks or hardcoded test bypasses are permitted during evaluation. If the PoC passes, core workflow logic will be redesigned cleanly for MVP development.