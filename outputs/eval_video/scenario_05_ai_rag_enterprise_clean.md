# Solution Architecture Proposal: scenario_05_ai_rag_enterprise

## Executive Summary
- **Client Context:** Enterprise Group B is planning an internal AI assistant/RAG knowledge base for about 3,000 employees to search HR policies, engineering documents and contracts across ~50,000 PDFs, DOCX and Excel files. The meeting involved the IT Director and Data Lead and focused on architecture, security and resource requirements.
- **Domain:** Enterprise Knowledge Management / Internal AI Assistant
- **Detected Scale / Metrics:** ~3,000 employees, ~50,000 source documents, GPU count TBD (depends on 7B vs 70B model)

This proposal outlines a Enterprise Knowledge Management / Internal AI Assistant architecture for Enterprise Group B is planning an internal AI assistant/RAG knowledge base for about 3,000 employees to search HR policies, engineering documents and contracts across ~50,000 PDFs, DOCX and Excel files. The meeting involved the IT Director and Data Lead and focused on architecture, security and resource requirements.. Based on the discovery notes, 9 catalog product(s) were mapped and 2 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Ingest and store PDF/DOCX/Excel documents in encrypted object storage
- Generate embeddings and fine‑tune internal open‑weight LLMs
- Serve LLM inference on a GPU‑accelerated platform (TI‑ONE)
- Persist vectors and metadata in PostgreSQL with pgvector
- Expose search via internal API gateway for Teams/Slack bot and intranet portal
- Implement quota management, rate limiting and authentication at the API layer

### Non-Functional Requirements
- All components must reside in a private VPC with no public internet egress
- Data at rest encrypted with KMS; strict IAM/CAM controls
- Connectivity from offices via VPN or Direct Connect
- Zero‑trust security posture to prevent data leakage
- High availability within the VPC (multi‑AZ)
- Low latency response for interactive chat use‑cases

### Constraints & Compliance
- System must never expose internal data to the public internet
- Deployment limited to private VPC and on‑prem connectivity
- Compliance with internal data protection policies (no external data transfer)
- Potential budget/timeline constraints not yet defined

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `cos` | Cloud Object Storage (COS) | Storage | Encrypted object storage for ingesting and storing PDFs, DOCX, and Excel files — Provides durable, scalable object storage; can be encrypted at rest using KMS to satisfy data protection requirements. |
| `tione` | TI-ONE (AI Platform) | AI & Machine Learning | GPU‑accelerated AI platform for embedding generation, LLM fine‑tuning, and inference serving — TI‑ONE is the managed AI/ML service that supports training, fine‑tuning of open‑weight models and high‑performance GPU inference, matching the core AI workload. |
| `postgresql` | TencentDB for PostgreSQL | Database | Managed PostgreSQL with pgvector for persisting embeddings and metadata — PostgreSQL service includes the pgvector extension, enabling efficient vector similarity search required for RAG. |
| `apigw` | API Gateway | Networking / API | Internal API Gateway exposing search endpoints and handling rate limiting, quota management, and authentication — API Gateway provides request routing, throttling, and integrates with CAM for authentication, fulfilling the API‑layer functional and non‑functional needs. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Isolated private network ensuring no public internet egress and supporting VPN/Direct Connect connectivity — VPC creates private subnets, route tables, and VPN/Direct Connect links, satisfying network isolation and hybrid connectivity constraints. |
| `kms` | Key Management Service (KMS) | Security | Key Management Service for encrypting data at rest in COS, CVM disks, and PostgreSQL — KMS supplies envelope‑encryption keys, meeting the requirement for KMS‑based data‑at‑rest encryption. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Fine‑grained IAM/zero‑trust access control for all services — CAM provides RBAC, MFA, and policy enforcement to implement zero‑trust and strict access controls. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes cluster to host API services and inference containers with multi‑AZ high availability — TKE offers container orchestration, auto‑scaling, and multi‑AZ deployment, delivering HA and low‑latency response for internal APIs. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Internal load balancer distributing traffic to TKE pods and CVM instances — Provides high‑availability Layer 4/7 load balancing within the VPC, ensuring reliable request routing. |

### Capability Gaps (Out-of-Catalog Requests)
- **Backup/DR strategy for the PostgreSQL vector store and object storage**: Catalog does not contain a dedicated backup or disaster‑recovery service; existing products (COS, PostgreSQL) have built‑in backup features but no separate product is listed.
- **Potential budget/timeline constraints not yet defined**: These are planning considerations rather than a technical capability covered by any catalog product.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph SG_VPC["Virtual Private Cloud"]
        vpc["Virtual Private Cloud"]
        subgraph SG_Security["Security"]
            kms["Key Management Service"]
            cam["Cloud Access Management"]
        end
        subgraph SG_Storage["Storage"]
            cos["Cloud Object Storage"]
        end
        subgraph SG_DB["Database"]
            postgresql["TencentDB for PostgreSQL"]
        end
        subgraph SG_AI["AI & Machine Learning"]
            tione["TI-ONE AI Platform"]
        end
        subgraph SG_Compute["Compute / Containers"]
            tke["Tencent Kubernetes Engine"]
            clb["Cloud Load Balancer"]
        end
        subgraph SG_Network["Networking / API"]
            apigw["API Gateway"]
        end
    end

    cos -->|encrypted by| kms
    cos -->|source for| tione
    tione -->|stores embeddings in| postgresql
    apigw -->|queries| postgresql
    apigw -->|routes to| clb
    clb -->|balances to| tke
    cam -->|governs access to| vpc
    cam -->|governs access to| cos
    cam -->|governs access to| postgresql
    cam -->|governs access to| tione
    cam -->|governs access to| tke
    cam -->|governs access to| clb
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).

## Open Questions
- What is the final LLM model size (e.g., 7B, 13B, 70B) and associated GPU memory requirements?
- What is the expected peak concurrent query load and latency SLA for the assistant?
- Which identity provider or SSO solution should the API gateway integrate with for authentication?
- Do you have a preferred backup/DR strategy for the PostgreSQL vector store and object storage?
- Are there any cost or timeline targets that will influence the choice of GPU instances or model size?
