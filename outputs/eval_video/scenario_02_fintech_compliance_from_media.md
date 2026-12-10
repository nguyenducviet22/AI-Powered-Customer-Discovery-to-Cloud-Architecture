# Solution Architecture Proposal: scenario_02_fintech_compliance_notes

## Executive Summary
- **Client Context:** PayFast is a fintech company operating an e‑wallet and micro‑lending platform. The meeting captured their need for a fully PCI‑DSS compliant, highly available, zero‑data‑loss architecture hosted in a region that satisfies Vietnam or Singapore central‑bank residency rules.
- **Domain:** Fintech / Payments
- **Detected Scale / Metrics:** Recovery Point Objective (RPO) = 0 (zero transaction data loss), Log retention period >= 1 year

This proposal outlines a Fintech / Payments architecture for PayFast is a fintech company operating an e‑wallet and micro‑lending platform. The meeting captured their need for a fully PCI‑DSS compliant, highly available, zero‑data‑loss architecture hosted in a region that satisfies Vietnam or Singapore central‑bank residency rules.. Based on the discovery notes, 9 catalog product(s) were mapped and 4 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Achieve full PCI‑DSS compliance for the platform
- Data residency in Vietnam or Singapore, with the closest region prioritized
- Deploy a VPC that strictly isolates DMZ, application, and database subnets
- All payment APIs protected by DDoS mitigation and a Web Application Firewall (WAF)
- Encrypt national IDs and card numbers using KMS with customer‑managed keys and periodic rotation
- Enforce least‑privilege access for ops engineers via IAM, RBAC, and mandatory MFA
- Centralize access logs and system changes in a SIEM or log service for at least one year
- Run backend services written in Go and Java in containers on Kubernetes
- Use a high‑throughput relational database with strong consistency and financial‑grade high availability
- Implement distributed MySQL to enable horizontal scaling as transaction volume grows
- Enforce strict rate limiting at the API gateway and WAF layers for login and OTP APIs

### Non-Functional Requirements
- Zero data loss (RPO = 0) and strong consistency for financial transactions
- Financial‑grade high availability and disaster recovery
- Never expose the database to the public internet
- Comprehensive security posture: DDoS protection, WAF, encryption, MFA, least‑privilege IAM
- Cost optimization with a clear, itemized pricing breakdown

### Constraints & Compliance
- Data must reside in a region complying with central‑bank residency rules (Vietnam or Singapore)
- Database must remain private, not reachable from the public internet
- Provide detailed, itemized cost estimates for budgeting and optimization

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network isolation for DMZ, application, and database subnets; ensures database remains private and supports compliance segmentation. — VPC provides isolated subnets and routing controls required to separate tiers and keep the database unreachable from the public internet. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS protection for all payment APIs. — Anti-DDoS Pro scrubs volumetric attacks, meeting the availability and PCI‑DSS requirements for external API endpoints. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall for API security and rate‑limiting. — WAF protects against OWASP Top 10 threats, enforces PCI‑DSS controls, and can implement strict rate limits at the application layer. |
| `kms` | Key Management Service (KMS) | Security | Customer‑managed key encryption for national IDs and card numbers. — KMS offers envelope encryption, key rotation, and BYOK, satisfying encryption and key‑management mandates. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management with least‑privilege RBAC and MFA. — CAM provides fine‑grained permissions, mandatory MFA, and audit capabilities for ops engineers. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log collection and retention for one year. — CLS aggregates access logs and system changes, enabling SIEM‑style analysis and compliance‑required retention. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes for containerized Go and Java backend services. — TKE delivers a fully managed K8s environment with auto‑scaling and multi‑AZ support, ideal for micro‑services workloads. |
| `apigw` | API Gateway | Networking / API | API management, routing, authentication, and strict rate limiting. — API Gateway handles request routing, throttling, and can enforce per‑endpoint rate limits for login and OTP APIs. |
| `tdsql` | TDSQL (Distributed MySQL) | Database | Distributed MySQL providing strong consistency, zero RPO, high‑throughput, and financial‑grade HA. — TDSQL offers horizontal sharding, multi‑AZ replication, and guarantees zero data loss, meeting the core banking database requirements. |

### Capability Gaps (Out-of-Catalog Requests)
- **Data residency in Vietnam or Singapore, with the closest region prioritized**: Region selection is a deployment configuration parameter, not represented by a specific catalog product.
- **Cost optimization with a clear, itemized pricing breakdown**: Itemized cost estimation is a consulting/service activity and not a distinct product in the catalog.
- **Data must reside in a region complying with central‑bank residency rules (Vietnam or Singapore)**: Compliance with regional residency is handled by choosing the appropriate cloud region, which is not a separate catalog item.
- **Provide detailed, itemized cost estimates for budgeting and optimization**: Generating detailed cost estimates is outside the scope of cataloged services; it requires external tooling or consultancy.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph net["Networking"]
        vpc["Virtual Private Cloud"]
        apigw["API Gateway"]
    end

    subgraph sec["Security"]
        antiddos["Anti DDoS Pro"]
        waf["Web Application Firewall"]
        kms["Key Management Service"]
        cam["Cloud Access Management"]
    end

    subgraph obs["Observability"]
        cls["Cloud Log Service"]
    end

    subgraph compute["Compute"]
        tke["Tencent Kubernetes Engine"]
    end

    subgraph db["Database"]
        tdsql["TDSQL Distributed MySQL"]
    end

    antiddos --> apigw
    waf --> apigw
    apigw --> tke
    tke --> tdsql
    kms --> tdsql
    cam --> tke
    cam --> tdsql
    cls --> apigw
    cls --> tke
    cls --> tdsql
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected peak transaction volume (TPS) and average daily transaction count?
- Do you require multi‑region active‑active failover or is a single‑region active‑passive setup sufficient?
- What is the target SLA for service availability and latency for end‑user API calls?
- Are there any existing identity providers or SSO solutions that need to be integrated with IAM/RBAC?
- What is the anticipated data growth rate (GB/month) for storing encrypted national IDs and card numbers?
