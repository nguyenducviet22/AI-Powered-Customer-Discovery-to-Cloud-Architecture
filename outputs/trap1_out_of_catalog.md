# Solution Architecture Proposal: trap1_out_of_catalog

## Executive Summary
- **Client Context:** InsurTech startup digitizing motor insurance claims in Vietnam, targeting Q4 go-live. Currently prototyping on AWS Lambda/API Gateway and BigQuery, seeking equivalent platform with VMs, object storage, blockchain anchoring, quantum-safe key exchange, and on-premise document scanner servers.
- **Domain:** InsurTech / Motor Insurance Claims Processing
- **Detected Scale / Metrics:** Vietnam motor insurance market, Q4 go-live target, No specific traffic/volume metrics provided

This proposal outlines a InsurTech / Motor Insurance Claims Processing architecture for InsurTech startup digitizing motor insurance claims in Vietnam, targeting Q4 go-live. Currently prototyping on AWS Lambda/API Gateway and BigQuery, seeking equivalent platform with VMs, object storage, blockchain anchoring, quantum-safe key exchange, and on-premise document scanner servers.. Based on the discovery notes, 14 catalog product(s) were mapped and 5 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Serverless compute and API gateway equivalent to AWS Lambda + API Gateway
- BigQuery-compatible analytics workflow for claim fraud reports
- Virtual machines for claims web application
- Object storage for accident photos and PDF policy documents
- Blockchain anchoring for policy certificates (tamper-proof audit)
- Quantum-safe key exchange service for future-proofing
- On-premise document scanner workflow (2 servers in Đà Nẵng office)
- SaaS ERP for finance and HR (requested by business analyst)

### Non-Functional Requirements
- High availability and auto-scaling for serverless components
- Data integrity and tamper-proof audit via blockchain
- Quantum-resistant cryptography for key exchange
- Low-latency access for claims web app and object storage
- Compliance with Vietnamese insurance regulations and data residency

### Constraints & Compliance
- Go-live by Q4 (hard deadline)
- Vietnam-only deployment (data residency)
- On-premise hardware requirement: 2 servers in Đà Nẵng office
- Proposal due next Wednesday
- Legal mandate for blockchain-anchored policy certificates

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `scf` | Serverless Cloud Function (SCF) | Compute / Serverless | Serverless compute for event-driven claim processing — Equivalent to AWS Lambda for running serverless functions without provisioning servers, billed per execution. |
| `apigw` | API Gateway | Networking / API | API Gateway for managing claim APIs — Equivalent to AWS API Gateway for routing, rate limiting, authentication, and throttling of APIs. |
| `cvm` | Cloud Virtual Machine (CVM) | Compute | Virtual machines for claims web application hosting — Scalable virtual servers with flexible CPU/memory configurations and Auto Scaling support for web application deployment. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for accident photos and policy documents — Highly durable, scalable object storage for unstructured data like images and PDFs. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network isolation for Vietnam data residency — Private virtual network with subnets, route tables, and VPN/Direct Connect for compliance segmentation and data residency. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancing for high availability of claims web app — High-availability Layer 4/7 load balancer distributing traffic across CVM instances for HA and SSL termination. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Content delivery for low-latency access to accident photos — Global edge caching network accelerating static assets like images and documents for faster user access. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Edge security and acceleration for global access — Unified edge platform combining anycast acceleration, WAF, and DDoS mitigation for web app security and performance. |
| `waf` | Web Application Firewall (WAF) | Security | Web application firewall for OWASP protection — Protects web apps and APIs against OWASP Top 10, SQL injection, XSS, and credential stuffing. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS protection for service availability — High-capacity DDoS scrubbing against volumetric, SYN flood, and CC attacks for fintech availability. |
| `kms` | Key Management Service (KMS) | Security | Key management for encryption of sensitive data — Managed cryptographic key lifecycle service for envelope encryption, BYOK, and compliance (though not quantum-safe). |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management for least privilege — Fine-grained RBAC, MFA, and least-privilege policies for audit compliance and governance. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized logging for audit trails — Centralized log collection, indexing, real-time search, and audit trail retention for compliance. |
| `monitor` | Cloud Monitor | Observability | Monitoring and alerting for infrastructure — Real-time metrics, dashboards, and alerting for infrastructure, databases, and applications, including autoscaling triggers. |

### Capability Gaps (Out-of-Catalog Requests)
- **BigQuery-compatible analytics workflow for claim fraud reports**: No data warehouse or columnar OLAP analytics service (like BigQuery) exists in the catalog; available databases are OLTP/NoSQL, not analytics-focused.
- **Blockchain anchoring for policy certificates (tamper-proof audit)**: No blockchain, distributed ledger, or tamper-proof anchoring service in the catalog.
- **Quantum-safe key exchange service for future-proofing**: KMS provides key management but not quantum-resistant key exchange; no post-quantum cryptography service in catalog.
- **On-premise document scanner workflow (2 servers in Đà Nẵng office)**: Catalog only contains cloud services; on-premise hardware provisioning is not offered.
- **SaaS ERP for finance and HR (requested by business analyst)**: No ERP, finance, or HR SaaS application in the catalog.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph Compute["Compute"]
        SCF["Serverless Cloud Function"]
        CVM["Cloud Virtual Machine"]
    end

    subgraph Storage["Storage"]
        COS["Cloud Object Storage"]
    end

    subgraph Networking["Networking"]
        VPC["Virtual Private Cloud"]
        CLB["Cloud Load Balancer"]
    end

    subgraph APIManagement["API Management"]
        APIGW["API Gateway"]
    end

    subgraph EdgeCDN["Edge & CDN"]
        CDN["Content Delivery Network"]
        EdgeOne["Tencent Cloud EdgeOne"]
    end

    subgraph Security["Security"]
        WAF["Web Application Firewall"]
        AntiDDoS["Anti-DDoS Pro Advanced"]
        KMS["Key Management Service"]
    end

    subgraph Identity["Identity & Access"]
        CAM["Cloud Access Management"]
    end

    subgraph Observability["Observability"]
        CLS["Cloud Log Service"]
        Monitor["Cloud Monitor"]
    end

    %% Connections
    EdgeOne --> CDN
    EdgeOne --> WAF
    WAF --> AntiDDoS
    AntiDDoS --> CLB
    CLB --> CVM
    AntiDDoS --> APIGW
    APIGW --> SCF
    SCF --> COS
    SCF --> KMS
    CVM --> COS
    CVM --> KMS
    SCF --> CLS
    CVM --> CLS
    APIGW --> CLS
    CLB --> CLS
    CDN --> CLS
    EdgeOne --> CLS
    WAF --> CLS
    AntiDDoS --> CLS
    KMS --> CLS
    CAM --> SCF
    CAM --> CVM
    CAM --> COS
    CAM --> APIGW
    CAM --> KMS
    SCF --> Monitor
    CVM --> Monitor
    APIGW --> Monitor
    CLB --> Monitor
    CDN --> Monitor
    EdgeOne --> Monitor
    WAF --> Monitor
    AntiDDoS --> Monitor
    KMS --> Monitor
    CAM --> Monitor
    VPC -.-> SCF
    VPC -.-> CVM
    VPC -.-> COS
    VPC -.-> APIGW
    VPC -.-> CLB
    VPC -.-> KMS
    VPC -.-> CAM
    VPC -.-> CLS
    VPC -.-> Monitor
```
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected daily/monthly claim volume and peak concurrency for capacity planning?
- What are the specific Vietnamese regulatory requirements for blockchain-anchored policy certificates and data residency?
- What is the current data volume and query pattern in BigQuery for fraud reports to size the analytics equivalent?
- What are the integration points with existing policy administration, payment, and reinsurance systems?
- What is the budget allocation for cloud infrastructure versus on-premise hardware?
