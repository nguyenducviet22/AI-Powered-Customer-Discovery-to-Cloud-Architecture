# Solution Architecture Proposal: scenario_05_ai_rag_enterprise

## Executive Summary
- **Client Context:** Enterprise Group B is planning an internal AI assistant/RAG knowledge base for about 3,000 employees to search across HR policies, engineering documents, and contracts (~50,000 files). The meeting involved the IT Director and Data Lead.
- **Domain:** Enterprise Internal Knowledge Management / AI Assistant
- **Detected Scale / Metrics:** 3,000 active users (employees), ~50,000 source documents (PDF, DOCX, Excel), Potential GPU fleet size pending (model 7B or 70B), Document lake stored in object storage

This proposal outlines a Enterprise Internal Knowledge Management / AI Assistant architecture for Enterprise Group B is planning an internal AI assistant/RAG knowledge base for about 3,000 employees to search across HR policies, engineering documents, and contracts (~50,000 files). The meeting involved the IT Director and Data Lead.. Based on the discovery notes, 13 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Ingest and store raw documents (PDF, DOCX, Excel) in encrypted object storage
- Generate embeddings and fine‑tune internal open‑weight LLMs
- Serve LLM inference via a GPU‑accelerated platform (TI‑ONE)
- Persist vectors and metadata in PostgreSQL with pgvector
- Expose search/assistant capabilities through an API Gateway for Teams/Slack bot and intranet portal
- Implement quota management, rate limiting, and authentication on the API layer

### Non-Functional Requirements
- All components must reside in a private VPC with no internet egress
- Data at rest encrypted with KMS; strict IAM/CAM access controls
- Zero‑trust network connectivity via VPN or Direct Connect
- High availability within the VPC for API and database services
- Low latency response for interactive assistant queries

### Constraints & Compliance
- System must never expose internal data to the public internet
- Deployment limited to private VPC and on‑prem connectivity
- Compliance with internal data protection policies (no external data transfer)
- Model size and GPU count not yet defined; must be clarified with data team

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `vpc` | Virtual Private Cloud (VPC) | Networking | Private network isolation and secure connectivity — Provides an isolated VPC with subnets, VPN/Direct Connect, and no internet egress, satisfying the private‑VPC and zero‑trust requirements. |
| `kms` | Key Management Service (KMS) | Security | Encryption‑at‑rest key management — Manages customer‑managed keys used to encrypt object storage (COS) and database volumes, meeting data‑at‑rest encryption requirements. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access governance — Enforces fine‑grained IAM/CAM policies for users and services, enabling authentication and strict access controls on the API layer. |
| `cos` | Cloud Object Storage (COS) | Storage | Document lake storage — Highly durable object storage for raw PDFs, DOCX, and Excel files; integrates with KMS for encryption. |
| `scf` | Serverless Cloud Function (SCF) | Compute / Serverless | Serverless ingestion pipeline — Event‑driven functions ingest new documents and write them to COS without managing servers. |
| `postgresql` | TencentDB for PostgreSQL | Database | Vector and metadata store — Managed PostgreSQL with pgvector support stores embeddings and related metadata for RAG retrieval. |
| `tione` | TI-ONE (AI Platform) | AI & Machine Learning | GPU‑accelerated LLM training, fine‑tuning, and inference — Managed AI platform handles embedding generation, open‑weight LLM fine‑tuning, and low‑latency GPU inference for the assistant. |
| `apigw` | API Gateway | Networking / API | API exposure, rate limiting, and authentication — Provides a managed API gateway for Teams/Slack bots and intranet portal, with built‑in quota management, throttling, and auth integration. |
| `redis` | TencentDB for Redis | Database / Cache | Quota‑management counters — In‑memory datastore used by the API layer to track per‑user request quotas and support fast rate‑limit checks. |
| `clb` | Cloud Load Balancer (CLB) | Networking | High‑availability load balancing — Distributes incoming API traffic across backend instances (e.g., TKE pods) across multiple AZs, ensuring HA and low latency. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Containerized API backend hosting — Managed Kubernetes runs the assistant service, API handlers, and supporting microservices with auto‑scaling. |
| `monitor` | Cloud Monitor | Observability | Observability and SLA monitoring — Collects metrics and alerts on latency, CPU/GPU utilization, and service health to meet performance SLAs. |
| `cls` | Cloud Log Service (CLS) | Observability | Audit logging and compliance records — Centralized log service captures API, database, and security logs for audit trails and compliance reporting. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph net["Networking"]
        vpc["Virtual Private Cloud"]
        clb["Cloud Load Balancer"]
        apigw["API Gateway"]
    end

    subgraph sec["Security & Governance"]
        kms["Key Management Service"]
        cam["Cloud Access Management"]
    end

    subgraph storage["Storage"]
        cos["Cloud Object Storage"]
    end

    subgraph compute["Compute & Serverless"]
        scf["Serverless Cloud Function"]
        tke["Tencent Kubernetes Engine"]
    end

    subgraph db["Database & Cache"]
        postgresql["TencentDB for PostgreSQL"]
        redis["TencentDB for Redis"]
    end

    subgraph ai["AI & Machine Learning"]
        tione["TI-ONE AI Platform"]
    end

    subgraph obs["Observability"]
        monitor["Cloud Monitor"]
        cls["Cloud Log Service"]
    end

    user["User"] --> apigw
    apigw --> clb
    clb --> tke
    clb --> scf
    tke --> postgresql
    tke --> redis
    scf --> cos
    scf --> postgresql
    tione --> postgresql
    tione --> cos
    tione --> redis
    monitor --> vpc
    monitor --> kms
    monitor --> cam
    monitor --> cos
    monitor --> scf
    monitor --> tke
    monitor --> postgresql
    monitor --> redis
    monitor --> tione
    monitor --> cls
    cls --> vpc
    cls --> kms
    cls --> cam
    cls --> cos
    cls --> scf
    cls --> tke
    cls --> postgresql
    cls --> redis
    cls --> tione
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the final LLM model size (e.g., 7B, 13B, 70B) and expected inference throughput per second?
- What are the expected concurrent query volume and latency SLA for the assistant?
- Are there specific compliance certifications or audit logging requirements (e.g., ISO, SOC2, GDPR) for the private VPC deployment?
- What is the anticipated frequency of document ingestion and re‑indexing (daily, weekly, real‑time)?
- Which identity provider will be used for API authentication and does it support SSO integration?
