# Solution Architecture Proposal: scenario_05_ai_rag_enterprise

## Executive Summary
- **Client Context:** Enterprise Group B is building an internal AI assistant for 3,000 employees to search across ~50,000 HR policies, engineering documents, and contracts using a RAG architecture. The meeting with IT Director Binh and Data Lead Trang defined a strict private VPC deployment with VPN/Direct Connect, object storage (COS) with KMS encryption, TI-ONE GPU platform for embeddings and LLM serving, PostgreSQL with pgvector for unified metadata and vectors, and an API Gateway layer for internal apps.
- **Domain:** Enterprise Internal AI Assistant / RAG Knowledge Base
- **Detected Scale / Metrics:** 3,000 employees, ~50,000 documents (PDF, DOCX, Excel)

This proposal outlines a Enterprise Internal AI Assistant / RAG Knowledge Base architecture for Enterprise Group B is building an internal AI assistant for 3,000 employees to search across ~50,000 HR policies, engineering documents, and contracts using a RAG architecture. The meeting with IT Director Binh and Data Lead Trang defined a strict private VPC deployment with VPN/Direct Connect, object storage (COS) with KMS encryption, TI-ONE GPU platform for embeddings and LLM serving, PostgreSQL with pgvector for unified metadata and vectors, and an API Gateway layer for internal apps.. Based on the discovery notes, 11 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Ingest and index PDF, DOCX, Excel documents into a searchable knowledge base
- Generate embeddings for document chunks using open-weight models
- Fine-tune and serve internal LLMs for question answering
- Provide RAG-based search across HR policies, engineering docs, and contracts
- Expose functionality via API for Teams/Slack bot and intranet portal
- Manage API quota, rate limiting, and authentication

### Non-Functional Requirements
- Zero data egress to public internet; entire system inside private VPC
- Office connectivity only via VPN/Direct Connect
- Encryption at rest using KMS-managed keys
- Strict IAM/CAM resource access control
- API Gateway for quota management, rate limiting, and auth
- High availability for internal production workload (implied)

### Constraints & Compliance
- Deployment restricted to private VPC with no public internet access
- Data must remain encrypted with customer-managed KMS keys
- Access control enforced via IAM/CAM policies
- Model size (7B vs 70B) and peak GPU count undecided

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `vpc` | Virtual Private Cloud (VPC) | Networking | Private network isolation and hybrid connectivity — Client requires zero data egress to public internet with entire system deployed in a private VPC; office connectivity must be via VPN/Direct Connect, which is a core capability of VPC. |
| `cos` | Cloud Object Storage (COS) | Storage | Document lake for unstructured data storage — Client needs to store ~50,000 PDF, DOCX, and Excel documents in object storage with encryption at rest using KMS-managed keys; COS provides highly durable, scalable object storage for this purpose. |
| `kms` | Key Management Service (KMS) | Security | Customer-managed key management for encryption at rest — Client mandates encryption at rest using customer-managed KMS keys for COS, databases, and other storage; KMS provides managed cryptographic key lifecycle, envelope encryption, and BYOK support. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management for least-privilege policies — Client requires strict IAM/CAM resource access control across all resources; CAM provides fine-grained RBAC, MFA, and audit compliance. |
| `apigw` | API Gateway | Networking / API | API management layer for internal applications — Client needs to expose RAG functionality via API for Teams/Slack bot and intranet portal with quota management, rate limiting, and authentication; API Gateway provides managed API routing, throttling, and auth. |
| `tione` | TI-ONE (AI Platform) | AI & Machine Learning | GPU-accelerated AI platform for embeddings and LLM serving — Client explicitly requires TI-ONE for generating embeddings using open-weight models and for fine-tuning/serving internal LLMs (7B or 70B) for question answering. |
| `postgresql` | TencentDB for PostgreSQL | Database | Vector database for RAG metadata and embeddings — Client requires PostgreSQL with pgvector extension to store unified metadata and vector embeddings for RAG-based search across HR policies, engineering docs, and contracts. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Container orchestration for RAG microservices and API backend — Client needs scalable, highly available compute for document ingestion, chunking, indexing, and search API services; TKE provides managed Kubernetes with multi-AZ clusters and autoscaling within the private VPC. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancing for high availability of backend services — Implied high availability for internal production workload; CLB provides Layer 4/7 load balancing across TKE/CVM instances with SSL termination. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized logging for audit and debugging — Production workload requires centralized log collection, real-time search, and audit trail retention for security and compliance. |
| `monitor` | Cloud Monitor | Observability | Infrastructure and application monitoring and alerting — High availability implies need for real-time metrics, dashboards, and alerting on CVM/TKE, databases, and API Gateway to ensure SLA compliance. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph Networking["Networking"]
        vpc["Virtual Private Cloud VPC"]
        clb["Cloud Load Balancer CLB"]
        apigw["API Gateway"]
    end
    subgraph Storage["Storage"]
        cos["Cloud Object Storage COS"]
    end
    subgraph Security["Security"]
        kms["Key Management Service KMS"]
        cam["Cloud Access Management CAM"]
    end
    subgraph AI_ML["AI & Machine Learning"]
        tione["TI-ONE AI Platform"]
    end
    subgraph Database["Database"]
        postgresql["TencentDB for PostgreSQL"]
    end
    subgraph Compute["Compute / Containers"]
        tke["Tencent Kubernetes Engine TKE"]
    end
    subgraph Observability["Observability"]
        cls["Cloud Log Service CLS"]
        monitor["Cloud Monitor"]
    end

    clb --> apigw
    apigw --> tke
    tke --> cos
    tke --> postgresql
    tke --> tione
    tione --> postgresql
    cos --> tke
    postgresql --> tke
    tke --> apigw
    apigw --> clb

    tke --> cls
    tke --> monitor
    apigw --> cls
    apigw --> monitor
    cos --> cls
    cos --> monitor
    postgresql --> cls
    postgresql --> monitor
    tione --> cls
    tione --> monitor

    kms --> cos
    kms --> postgresql
    cam --> apigw
    cam --> tke
    cam --> cos
    cam --> postgresql

    vpc --> clb
    vpc --> apigw
    vpc --> tke
    vpc --> cos
    vpc --> postgresql
    vpc --> tione
    vpc --> cls
    vpc --> monitor
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the target LLM model size (7B vs 70B) and what are the latency/throughput requirements for inference?
- What is the expected peak concurrent query volume to size GPU capacity and API Gateway limits?
- Are there specific compliance or data residency regulations (e.g., GDPR, local laws) that dictate region or encryption standards?
