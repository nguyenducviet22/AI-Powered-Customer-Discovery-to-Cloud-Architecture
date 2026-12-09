# Solution Architecture Proposal: scenario_05_ai_rag_enterprise

## Executive Summary
- **Client Context:** Enterprise Group B is planning an internal AI assistant/RAG knowledge base for about 3,000 employees to search across HR policies, engineering documents, and contracts (~50,000 files). Meeting included IT Director and Data Lead to outline architecture, security, and technology choices.
- **Domain:** Enterprise Knowledge Management / AI‑augmented Document Search
- **Detected Scale / Metrics:** ~3,000 internal users, ~50,000 source documents (PDF, DOCX, Excel), Document lake stored in object storage, GPU resources to be determined (model size 7B‑70B)

This proposal outlines a Enterprise Knowledge Management / AI‑augmented Document Search architecture for Enterprise Group B is planning an internal AI assistant/RAG knowledge base for about 3,000 employees to search across HR policies, engineering documents, and contracts (~50,000 files). Meeting included IT Director and Data Lead to outline architecture, security, and technology choices.. Based on the discovery notes, 12 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Ingest and store HR, engineering, and contract documents in encrypted object storage
- Generate embeddings and fine‑tune internal LLMs on a private GPU platform (TI‑ONE)
- Persist vectors and metadata in PostgreSQL with pgvector extension
- Expose search functionality via internal API gateway for Teams/Slack bot and intranet portal
- Implement quota management, rate limiting and authentication at the API layer
- Maintain all components inside a private VPC with VPN/Direct Connect access

### Non-Functional Requirements
- Zero data exfiltration – system must never reach public internet
- At‑rest encryption using KMS for object storage and database
- Strict IAM/CAM policies for least‑privilege access
- High availability within the private VPC
- Low‑latency response for interactive chat queries
- Compliance with internal data protection policies

### Constraints & Compliance
- All services must reside in a private VPC with no internet egress
- Use TI‑ONE GPU platform for model inference and training
- Document storage encrypted with KMS
- Access via VPN or Direct Connect only
- Model size and peak GPU count are undecided pending data‑team input

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `vpc` | Virtual Private Cloud (VPC) | Networking | Private network isolation with subnets, VPN and Direct Connect, ensuring no internet egress — All components must run inside a private VPC per constraints; VPC provides isolated network, VPN/Direct Connect access. |
| `cos` | Cloud Object Storage (COS) | Storage | Encrypted object storage for document lake — Stores HR, engineering, and contract documents (~50,000 files) in durable object storage; integrates with KMS for at‑rest encryption. |
| `kms` | Key Management Service (KMS) | Security | Key management for at‑rest encryption of COS and PostgreSQL — Provides envelope encryption keys to satisfy KMS requirement for data protection across storage and database. |
| `postgresql` | TencentDB for PostgreSQL | Database | Managed PostgreSQL with pgvector for vector embeddings and metadata — Supports pgvector extension needed to store embeddings; managed service offers HA, backups, and compliance features. |
| `tione` | TI-ONE (AI Platform) | AI & Machine Learning | AI platform for embedding generation, LLM fine‑tuning and GPU‑accelerated inference — TI‑ONE is the designated private GPU platform for model training, fine‑tuning, and low‑latency inference. |
| `apigw` | API Gateway | Networking / API | API Gateway exposing search endpoints, handling rate limiting and authentication — Provides internal API management, throttling, and integrates with CAM for authentication and quota enforcement. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Fine‑grained IAM for least‑privilege access to all services — Ensures strict IAM/CAM policies and integrates with API Gateway for authentication and authorization. |
| `redis` | TencentDB for Redis | Database / Cache | In‑memory store for quota and rate‑limit counters — Provides fast counter storage to implement per‑user quota management and real‑time rate limiting. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes for hosting API services and ensuring high availability — Runs stateless API components with auto‑scaling across multiple AZs within the VPC, meeting HA and low‑latency requirements. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancer distributing traffic to API services — Ensures high‑availability and low‑latency routing of internal API requests within the private VPC. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized logging for audit and compliance — Collects logs from all components to satisfy compliance, security audit, and troubleshooting needs. |
| `monitor` | Cloud Monitor | Observability | Metrics and alerting for performance and SLA monitoring — Provides real‑time observability of latency, GPU utilization, and service health to meet SLA and HA goals. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph sg_network["Networking"]
        vpc["Virtual Private Cloud"]
        clb["Cloud Load Balancer"]
        apigw["API Gateway"]
    end

    subgraph sg_security["Security & Governance"]
        cam["Cloud Access Management"]
        kms["Key Management Service"]
    end

    subgraph sg_storage["Storage"]
        cos["Cloud Object Storage"]
    end

    subgraph sg_database["Database"]
        postgresql["TencentDB for PostgreSQL"]
        redis["TencentDB for Redis"]
    end

    subgraph sg_ai["AI & Machine Learning"]
        tione["TI-ONE AI Platform"]
    end

    subgraph sg_compute["Compute"]
        tke["Tencent Kubernetes Engine"]
    end

    subgraph sg_observability["Observability"]
        cls["Cloud Log Service"]
        monitor["Cloud Monitor"]
    end

    vpc --> clb
    clb --> apigw
    apigw --> tke

    tke --> postgresql
    tke --> redis
    tke --> cos
    tke --> tione

    cam --> vpc
    cam --> clb
    cam --> apigw
    cam --> tke
    cam --> postgresql
    cam --> redis
    cam --> cos
    cam --> tione
    cam --> cls
    cam --> monitor

    kms --> cos
    kms --> postgresql

    tke --> cls
    tke --> monitor
    apigw --> cls
    apigw --> monitor
    postgresql --> cls
    redis --> cls
    cos --> cls
    tione --> cls

    postgresql --> monitor
    redis --> monitor
    cos --> monitor
    tione --> monitor
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the target LLM size (e.g., 7B vs 70B) and associated GPU memory/throughput requirements?
- What are the expected concurrent query volume and latency Service Level Objectives for the assistant?
- Will the organization use existing identity providers (e.g., Azure AD, Okta) for API authentication and IAM integration?
- What backup, disaster‑recovery, and data retention policies must be applied to the document lake and vector store?
- Are there any specific compliance certifications (e.g., ISO 27001, SOC 2) that the solution must satisfy?
