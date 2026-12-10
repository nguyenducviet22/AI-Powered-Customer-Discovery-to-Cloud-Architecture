# Solution Architecture Proposal: scenario_05_ai_rag_enterprise_notes

## Executive Summary
- **Client Context:** Enterprise Group B is planning an internal AI assistant using Retrieval Augmented Generation for about 3,000 employees, covering HR policies, engineering documentation, and contracts, with strict data‑security and VPC isolation requirements.
- **Domain:** Enterprise Knowledge Management
- **Detected Scale / Metrics:** ~50,000 source documents (PDF, DOCX, Excel), ~3,000 employee users, Target LLM size under evaluation (7B or 70B), Peak GPU count for concurrent queries to be determined

This proposal outlines a Enterprise Knowledge Management architecture for Enterprise Group B is planning an internal AI assistant using Retrieval Augmented Generation for about 3,000 employees, covering HR policies, engineering documentation, and contracts, with strict data‑security and VPC isolation requirements.. Based on the discovery notes, 8 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- RAG knowledge base for ~3,000 employees
- Search across HR policies, engineering docs, and contracts
- Store raw documents in COS object storage encrypted with KMS
- AI/GPU platform (e.g., TI‑ONE) for embedding models, fine‑tuning, and serving internal open LLMs
- Use PostgreSQL with pgvector extension as the vector database
- Expose internal clients (Teams/Slack bot, intranet portal) via API gateway with authentication, rate limiting, and quota management

### Non-Functional Requirements
- Zero data leakage to public internet
- Strict IAM and Cloud Access Management (CAM) controls
- Full VPC isolation with no public internet exposure
- All traffic confined to private VPC connected via VPN or Direct Connect

### Constraints & Compliance
- Platform must reside entirely within a private VPC
- Connectivity to corporate offices via VPN or Direct Connect only
- Compliance with internal data‑security policies (no external data egress)

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network isolation – provides a private VPC with subnets, VPN/Direct Connect, and no public internet exposure. — All compute, storage, and services are placed inside this VPC to satisfy zero data leakage, full VPC isolation, and private connectivity requirements. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management – enforces strict IAM, RBAC, MFA, and least‑privilege policies. — Meets the non‑functional requirement for strict IAM/CAM controls and compliance with internal security policies. |
| `kms` | Key Management Service (KMS) | Security | Key management – provides envelope encryption for object storage. — Used to encrypt raw documents stored in COS, satisfying the requirement for encrypted storage with KMS. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for source documents. — Stores ~50,000 PDFs/DOCX/Excel files securely and at scale; integrates with KMS for encryption. |
| `postgresql` | TencentDB for PostgreSQL | Database | Vector database (pgvector) for RAG embeddings. — Managed PostgreSQL instance supports the pgvector extension, enabling storage and similarity search of document embeddings. |
| `tione` | TI-ONE (AI Platform) | AI & Machine Learning | AI/ML platform for embedding generation, fine‑tuning, and GPU‑accelerated inference. — Provides managed GPU resources required to train, fine‑tune, and serve internal open‑source LLMs for the RAG pipeline. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Container orchestration for the search service and any custom RAG components. — Hosts a searchable index (e.g., Elasticsearch or custom search engine) that queries the vector DB and returns results to internal users. |
| `apigw` | API Gateway | Networking / API | Internal API gateway exposing the RAG service to Teams/Slack bots and intranet portal. — Provides routing, authentication, rate limiting, and quota management while remaining inside the private VPC. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph networking["Networking"]
        vpc["Virtual Private Cloud"]
        apigw["API Gateway"]
    end

    subgraph security["Security"]
        cam["Cloud Access Management"]
        kms["Key Management Service"]
    end

    subgraph storage["Storage"]
        cos["Cloud Object Storage"]
    end

    subgraph database["Database"]
        postgresql["PostgreSQL Vector DB"]
    end

    subgraph ai["AI & Machine Learning"]
        tione["TI-ONE AI Platform"]
    end

    subgraph compute["Compute"]
        tke["Tencent Kubernetes Engine"]
    end

    %% Relationships
    vpc --> cam
    vpc --> kms
    vpc --> cos
    vpc --> postgresql
    vpc --> tione
    vpc --> tke
    vpc --> apigw

    cam --> vpc
    kms --> cos
    kms --> postgresql

    apigw --> tke
    tke --> tione
    tione --> postgresql
    tke --> cos
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).

## Open Questions
- What is the final selected LLM model size (7B vs 70B) and associated parameter count?
- What is the expected peak concurrent query volume and required latency SLA for employee interactions?
- What GPU type and quantity are anticipated for embedding, fine‑tuning, and inference workloads?
- Are there specific regulatory compliance frameworks (e.g., GDPR, HIPAA) that the solution must satisfy?
- What is the retention policy for raw documents and vector embeddings (e.g., years to keep, archival requirements)?
