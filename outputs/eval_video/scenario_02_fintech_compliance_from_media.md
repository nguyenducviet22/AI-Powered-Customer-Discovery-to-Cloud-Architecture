# Solution Architecture Proposal: scenario_02_fintech_compliance_notes

## Executive Summary
- **Client Context:** PayFast is a fintech e‑wallet and micro‑lending platform seeking a PCI‑DSS compliant, region‑restricted architecture. They require containerized Go and Java services on Kubernetes, a high‑throughput relational database with zero data loss, strict network isolation, and a transparent cost breakdown.
- **Domain:** Fintech / Payments
- **Detected Scale / Metrics:** RPO = 0 (zero transaction data loss), Log retention period = 1 year, Database must handle high‑throughput transaction volume with horizontal scaling

This proposal outlines a Fintech / Payments architecture for PayFast is a fintech e‑wallet and micro‑lending platform seeking a PCI‑DSS compliant, region‑restricted architecture. They require containerized Go and Java services on Kubernetes, a high‑throughput relational database with zero data loss, strict network isolation, and a transparent cost breakdown.. Based on the discovery notes, 9 catalog product(s) were mapped and 2 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Backend services written in Go and Java, packaged as containers, deployed on Kubernetes
- Use a high‑throughput relational database with strong consistency and financial‑grade high availability
- Deploy distributed MySQL to enable horizontal scaling as transaction volume grows

### Non-Functional Requirements
- Full PCI‑DSS compliance
- DDoS mitigation and Web Application Firewall (WAF) for all payment APIs
- Encryption of national IDs and card numbers via KMS with customer‑managed keys and periodic rotation
- Centralized retention of access logs and system changes in a SIEM for at least one year
- Strict rate limiting at API gateway and WAF layers
- Itemized cost breakdown for the proposed architecture
- Zero Recovery Point Objective (RPO) for transaction data
- Least‑privilege IAM and RBAC with mandatory MFA for ops engineers
- VPC isolation separating DMZ, application, and database subnets

### Constraints & Compliance
- Data must reside in a region complying with central bank residency rules in Vietnam or Singapore, preferring the closest region
- Database must never be exposed to the public internet
- VPC must isolate DMZ, application, and database subnets
- Transparent itemized pricing required for cost optimization

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for deploying containerized Go and Java microservices — Provides a fully managed K8s environment that supports autoscaling, multi-AZ clusters, and native container orchestration required by the backend services. |
| `tdsql` | TDSQL (Distributed MySQL) | Database | Distributed MySQL database with strong consistency, horizontal sharding, and financial‑grade HA — Meets the need for a high‑throughput relational database, zero RPO, and horizontal scaling while keeping data private and highly available. |
| `apigw` | API Gateway | Networking / API | API gateway for routing payment APIs, enforcing rate limiting and authentication — Offers built‑in rate‑limiting and can integrate with WAF to protect APIs, satisfying strict rate‑limit and API management requirements. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall for PCI‑DSS compliant API protection — Provides OWASP Top 10 protection, PCI‑DSS compliance checks, and works with the API gateway to enforce security policies. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS mitigation service for all public‑facing endpoints — Protects payment APIs and web front‑ends from volumetric attacks, complementing the WAF. |
| `kms` | Key Management Service (KMS) | Security | Key Management Service for encrypting national IDs and card numbers with customer‑managed keys — Enables envelope encryption, key rotation, and BYOK, fulfilling encryption and key‑management compliance needs. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized Log Service for SIEM‑style log retention and audit — Collects access logs and system changes, retains them for ≥1 year, and supports compliance reporting. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Cloud Access Management for least‑privilege IAM, RBAC, and mandatory MFA — Provides fine‑grained role definitions, MFA enforcement, and audit capabilities for ops engineers. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Isolated Virtual Private Cloud with DMZ, application, and database subnets — Ensures network segmentation, keeps the database non‑public, and satisfies VPC isolation constraints. |

### Capability Gaps (Out-of-Catalog Requests)
- **Transparent itemized cost breakdown for the proposed architecture**: The catalog does not contain a product that directly provides cost‑breakdown or pricing analytics.
- **Data residency in Vietnam or Singapore region to meet central bank residency rules**: Region selection is a deployment configuration, not a distinct product in the provided catalog.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph SG_Network["Network Layer"]
        vpc["Virtual Private Cloud"]
        antiddos["Anti-DDoS Pro Advanced"]
        waf["Web Application Firewall"]
        apigw["API Gateway"]
    end

    subgraph SG_Compute["Compute"]
        tke["Tencent Kubernetes Engine TKE"]
    end

    subgraph SG_Database["Database"]
        tdsql["TDSQL Distributed MySQL"]
    end

    subgraph SG_Security["Security"]
        kms["Key Management Service"]
        cam["Cloud Access Management"]
    end

    subgraph SG_Observability["Observability"]
        cls["Cloud Log Service"]
    end

    vpc --> antiddos
    antiddos --> waf
    waf --> apigw
    apigw --> tke
    tke --> tdsql

    cam --> apigw
    cam --> tke
    cam --> tdsql

    kms --> tdsql
    kms --> tke

    cls --> apigw
    cls --> waf
    cls --> tke
    cls --> tdsql
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected peak transaction rate (TPS) and data growth forecast for the next 12‑24 months?
- Do you have a preferred cloud provider or are you open to a multi‑cloud solution for the Vietnam/Singapore region requirement?
- Is there a budget ceiling for the initial deployment and ongoing operational costs that we should factor into the cost model?
