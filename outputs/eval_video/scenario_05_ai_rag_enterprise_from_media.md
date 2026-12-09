# Solution Architecture Proposal: scenario_05_ai_rag_enterprise_notes

## Executive Summary
- **Client Context:** Enterprise Group B is planning an internal AI assistant that provides a Retrieval Augmented Generation (RAG) knowledge base for roughly 3,000 employees, indexing about 50,000 PDF, .docx and Excel files. The solution must run entirely within a private VPC with VPN/Direct Connect access, enforce strict IAM/CAM controls, and prevent any data leakage to the public internet.
- **Domain:** Enterprise Knowledge Management / AI Assistants
- **Detected Scale / Metrics:** ~50,000 documents (PDF, .docx, Excel), ~3,000 employee users, Peak GPU count for concurrent queries – pending confirmation, Target LLM model size (7B or 70B) – pending confirmation

This proposal outlines a Enterprise Knowledge Management / AI Assistants architecture for Enterprise Group B is planning an internal AI assistant that provides a Retrieval Augmented Generation (RAG) knowledge base for roughly 3,000 employees, indexing about 50,000 PDF, .docx and Excel files. The solution must run entirely within a private VPC with VPN/Direct Connect access, enforce strict IAM/CAM controls, and prevent any data leakage to the public internet.. Based on the discovery notes, 8 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- RAG knowledge base searchable across HR policies, engineering documentation, and contracts
- Store raw documents in encrypted object storage (COS) using KMS
- AI/GPU platform (e.g., TI‑ONE) to run embedding models, fine‑tune and serve internal open‑weight LLMs
- Use PostgreSQL with PG vector extension as the vector database
- Expose internal clients (Teams/Slack bot, intranet portal) via an API gateway with authentication, rate limiting, and quota management
- Deploy the entire platform inside a private VPC with connectivity via VPN or Direct Connect
- Enforce strict IAM and CAM permissions for all cloud resources

### Non-Functional Requirements
- Zero data leakage to the public internet
- Full VPC isolation with no public endpoints
- Strict CAM permission model
- Data at rest encrypted with KMS
- High availability and fault tolerance within the private VPC
- Latency and throughput requirements to be defined based on model size and GPU capacity

### Constraints & Compliance
- No public internet exposure – VPC‑only deployment
- All resources must reside in a private VPC with VPN/Direct Connect access
- Compliance with internal data‑security policies (encryption, IAM/CAM)
- GPU specifications and model size are still pending
- Budget and timeline not yet disclosed

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network isolation; provides private subnets, VPN/Direct Connect connectivity, and ensures no public internet exposure for all components. — Meets the requirement to deploy the entire solution inside a private VPC with VPN/Direct Connect access and zero data leakage. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management; enforces strict IAM/CAM permissions across all cloud resources. — Satisfies the need for fine‑grained RBAC, least‑privilege access, and compliance with internal security policies. |
| `kms` | Key Management Service (KMS) | Security | Key management service for envelope encryption of data at rest. — Used by COS and PostgreSQL to encrypt stored documents and vector data, fulfilling the data‑at‑rest encryption requirement. |
| `cos` | Cloud Object Storage (COS) | Storage | Encrypted object storage for raw PDF, .docx, and Excel files. — Provides durable, scalable storage for the 50,000 documents with integration to KMS for encryption. |
| `postgresql` | TencentDB for PostgreSQL | Database | Managed PostgreSQL with pgvector extension serving as the vector database for RAG embeddings. — Enables storage and similarity search of document embeddings required for the knowledge‑base retrieval. |
| `tione` | TI-ONE (AI Platform) | AI & Machine Learning | Managed AI/ML platform with GPU resources for embedding generation, fine‑tuning, and inference of internal open‑weight LLMs. — Provides the required GPU‑accelerated compute to run embedding models and serve the LLM, covering the AI/GPU platform requirement. |
| `apigw` | API Gateway | Networking / API | API Gateway exposing internal services (Teams/Slack bot, intranet portal) with authentication, rate limiting, and quota management. — Handles secure API access without public endpoints, meeting the API exposure and traffic‑control needs. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes for hosting containerized API services, embedding services, and other micro‑components with multi‑AZ high availability. — Delivers scalable, fault‑tolerant compute within the VPC, satisfying HA/fault‑tolerance and container orchestration requirements. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph net["Networking"]
        vpc["Virtual Private Cloud"]
        apigw["API Gateway"]
    end

    subgraph sec["Security & Governance"]
        cam["Cloud Access Management"]
        kms["Key Management Service"]
    end

    subgraph storage["Storage"]
        cos["Cloud Object Storage"]
    end

    subgraph db["Database"]
        postgresql["PostgreSQL with Vector Extension"]
    end

    subgraph ai["AI & Machine Learning"]
        tione["TI-ONE AI Platform"]
    end

    subgraph compute["Compute"]
        tke["Tencent Kubernetes Engine"]
    end

    %% Relationships
    cam --> vpc
    vpc --> apigw
    apigw --> tke
    tke --> postgresql
    tke --> cos
    tke --> tione
    postgresql --> kms
    cos --> kms
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).

## Open Questions
- What is the expected concurrent query volume (e.g., queries per second) and latency SLA for the RAG service?
- Which specific open‑weight LLM (e.g., Llama 2, Mistral) and parameter size (7B vs 70B) do you intend to deploy?
- What GPU type(s) (e.g., NVIDIA A100, H100) and maximum GPU count per node are acceptable for your workload?
- Are there any regulatory or compliance certifications (e.g., ISO 27001, SOC 2) that the solution must meet?
- Do you require multi‑AZ deployment for HA, and if so, what RTO/RPO targets apply?
