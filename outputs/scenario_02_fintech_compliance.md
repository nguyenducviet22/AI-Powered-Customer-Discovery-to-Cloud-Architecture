# Solution Architecture Proposal: scenario_02_fintech_compliance

## Executive Summary
- **Client Context:** PayFast is a fintech offering e‑wallet and micro‑lending services. The discovery call on 20 Nov involved the CISO, head of engineering and a compliance auditor to define security, compliance and architectural needs for their payment APIs and core ledger.
- **Domain:** Fintech – Payments & Micro‑Lending
- **Detected Scale / Metrics:** high‑throughput transaction processing (exact TPS not disclosed), need for horizontal scaling of MySQL cluster, rate‑limited login/OTP APIs due to frequent brute‑force attempts

This proposal outlines a Fintech – Payments & Micro‑Lending architecture for PayFast is a fintech offering e‑wallet and micro‑lending services. The discovery call on 20 Nov involved the CISO, head of engineering and a compliance auditor to define security, compliance and architectural needs for their payment APIs and core ledger.. Based on the discovery notes, 9 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- process payment authorizations and settlements via APIs
- maintain a financial‑grade ledger with strong consistency
- support micro‑lending loan origination and repayment workflows
- run Go and Java services in containers on Kubernetes

### Non-Functional Requirements
- PCI‑DSS compliance and VN/Singapore data residency
- private VPC with isolated DMZ, application and database subnets
- DDoS protection and WAF for all payment APIs
- customer‑managed KMS keys with periodic rotation for sensitive data
- least‑privilege IAM/RBAC with mandatory MFA for ops engineers
- centralised log retention ≥1 year for audit (SIEM)
- zero data loss (RPO=0) and financial‑grade HA for the ledger
- rate limiting on login/OTP APIs

### Constraints & Compliance
- DB must never be exposed to the public internet
- must reside in VN or Singapore region (closest to customers)
- strict budget focus – cost transparency required
- compliance auditor presence implies audit schedule constraints

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Container orchestration for Go and Java microservices handling payment APIs, loan workflows, and high‑throughput processing. — Provides managed Kubernetes with autoscaling, multi‑AZ, and supports containerized services required by the fintech. |
| `apigw` | API Gateway | Networking / API | API management layer for payment authorization, settlement APIs, and login/OTP endpoints. — Offers routing, authentication, rate limiting, and throttling needed for PCI‑DSS compliant APIs. |
| `tdsql` | TDSQL (Distributed MySQL) | Database | Distributed MySQL ledger database with strong consistency and financial‑grade HA. — Meets requirement for a zero‑data‑loss, strongly consistent ledger and horizontal scaling of MySQL clusters. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Isolated private network with DMZ, application and database subnets. — Ensures DB is not exposed to the public internet and satisfies network isolation and data residency constraints. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS protection for all public‑facing API endpoints. — Provides high‑capacity scrubbing to protect fintech services against volumetric attacks. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall for PCI‑DSS API protection. — Blocks OWASP Top 10 attacks, credential stuffing, and helps achieve PCI‑DSS compliance. |
| `kms` | Key Management Service (KMS) | Security | Customer‑managed encryption keys with rotation for sensitive payment data. — Supports BYOK and periodic rotation required for PCI‑DSS key management. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management with least‑privilege RBAC and MFA for operations engineers. — Provides fine‑grained IAM policies and mandatory MFA to satisfy security governance. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log collection and retention for ≥1 year audit logs. — Enables SIEM‑style log storage, search, and compliance‑grade retention. |

### Capability Gaps (Out-of-Catalog Requests)
- **strict budget focus – cost transparency required**: Catalog does not contain a cost management or budgeting service.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph SG_Compute["Compute / Containers"]
        tke["Tencent Kubernetes Engine"]
    end
    subgraph SG_Network["Networking"]
        vpc["Virtual Private Cloud"]
        apigw["API Gateway"]
    end
    subgraph SG_DB["Database"]
        tdsql["TDSQL Distributed MySQL"]
    end
    subgraph SG_Security["Security"]
        antiddos["Anti-DDoS Pro Advanced"]
        waf["Web Application Firewall"]
        kms["Key Management Service"]
        cam["Cloud Access Management"]
    end
    subgraph SG_Observability["Observability"]
        cls["Cloud Log Service"]
    end

    antiddos --> waf
    waf --> apigw
    apigw --> tke
    tke --> tdsql
    tke --> kms
    tke --> cam
    tke --> cls
    apigw --> cls
    waf --> cls
    antiddos --> cls
    vpc --> tke
    vpc --> tdsql
    vpc --> apigw
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected peak transactions‑per‑second (TPS) and monthly transaction volume for the payment APIs?
- Do you have a target latency SLA for API responses and ledger commit times?
- Which cloud provider or region (Vietnam vs Singapore) is preferred for primary data residency, and is a secondary disaster‑recovery region required?
- Do you plan to use a managed MySQL service (e.g., Aurora) or self‑managed clusters, and what horizontal scaling limits are anticipated?
- Are there any additional regulatory requirements beyond PCI‑DSS and central‑bank data residency (e.g., GDPR, local privacy laws)?
