# Solution Architecture Proposal: scenario_02_fintech_compliance

## Executive Summary
- **Client Context:** PayFast Fintech, an e‑wallet and micro‑lending platform, held a discovery call on 20 Nov with its CISO, Head of Engineering and a compliance auditor to discuss building a secure, PCI‑DSS‑compliant cloud solution for payment APIs and a high‑throughput ledger.
- **Domain:** Fintech / Payments
- **Detected Scale / Metrics:** To be sized

This proposal outlines a Fintech / Payments architecture for PayFast Fintech, an e‑wallet and micro‑lending platform, held a discovery call on 20 Nov with its CISO, Head of Engineering and a compliance auditor to discuss building a secure, PCI‑DSS‑compliant cloud solution for payment APIs and a high‑throughput ledger.. Based on the discovery notes, 10 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Containerised services written in Go and Java deployed on Kubernetes
- High‑throughput relational ledger database with strong consistency
- Distributed MySQL (or compatible) for horizontal scaling
- Payment APIs protected by API gateway with rate‑limiting and WAF
- Private network architecture with isolated DMZ, application and database subnets
- Customer‑managed KMS keys with periodic rotation for encrypting national ID and card data
- Centralised log collection and retention for at least one year

### Non-Functional Requirements
- PCI‑DSS compliance and central bank data‑residency (Vietnam/Singapore)
- Database never exposed to public internet
- DDoS protection for all public endpoints
- WAF for all payment APIs
- Zero data loss (RPO=0) and financial‑grade high availability
- Least‑privilege IAM with RBAC and mandatory MFA for ops engineers
- Audit‑ready logging and SIEM integration
- Latency constraints for real‑time payment processing (implied low latency)

### Constraints & Compliance
- Must run in a region that satisfies VN/Singapore data residency rules (prefer closest region)
- Strict budget focus – cost is secondary but requires clear pricing breakdown
- Compliance‑driven timeline (no explicit dates provided)
- No public internet exposure for database subnet

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for deploying containerised Go and Java microservices. — Provides autoscaling, multi-AZ clusters, and native integration with VPC, meeting the containerised services requirement. |
| `tdsql` | TDSQL (Distributed MySQL) | Database | Distributed MySQL database for high-throughput ledger with strong consistency. — Offers horizontal sharding, financial-grade HA and zero data loss, satisfying ledger and distributed MySQL needs. |
| `apigw` | API Gateway | Networking / API | API Gateway to expose payment APIs with routing, authentication and rate-limiting. — Manages API traffic, enforces rate limits and integrates with WAF for PCI-DSS protection. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall protecting all payment APIs. — Provides OWASP Top 10 protection and PCI-DSS compliance for API endpoints. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | Anti-DDoS service for all public endpoints. — Mitigates volumetric and protocol-level DDoS attacks, ensuring availability of public APIs. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Isolated virtual network with DMZ, application and database subnets. — Creates private subnets, prevents database exposure to the internet, and enables region-specific deployment for data residency. |
| `kms` | Key Management Service (KMS) | Security | Customer-managed key service for encrypting sensitive card and ID data. — Supports BYOK, periodic rotation and meets PCI-DSS encryption requirements. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralised log collection and long-term retention. — Aggregates logs from all services, retains for ≥1 year, and integrates with SIEM for audit readiness. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and Access Management for least-privilege RBAC and MFA. — Provides fine-grained permissions, mandatory MFA for ops engineers, satisfying governance requirements. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Edge security and acceleration layer. — Adds global anycast acceleration, integrated WAF and DDoS mitigation, helping meet low-latency and security needs at the edge. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
subgraph vpc_sub["Virtual Private Cloud"]
    vpc["Virtual Private Cloud"]
    subgraph dmz["DMZ Subnet"]
        edgeone["EdgeOne"]
        antiddos["Anti-DDoS Pro"]
        waf["Web Application Firewall"]
        apigw["API Gateway"]
    end
    subgraph app["Application Subnet"]
        tke["Tencent Kubernetes Engine"]
        cam["Cloud Access Management"]
        kms["Key Management Service"]
        cls["Cloud Log Service"]
    end
    subgraph db["Database Subnet"]
        tdsql["Distributed MySQL"]
    end
end

edgeone --> antiddos --> waf --> apigw --> tke
tke --> tdsql
cam --> tke
kms --> tke
kms --> tdsql
cls --> tke
cls --> apigw
cls --> tdsql
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected daily/peak transaction volume and API request rate (QPS) to size the ledger database and API gateway?
- Do you have a preferred cloud provider or existing contracts that would influence region and service choices?
- What is the target go‑live or migration timeline and any hard deadlines for compliance certification?
- What backup retention period and disaster‑recovery RTO/RPO expectations beyond the zero‑loss requirement?
- Will the ops team use an existing identity provider (e.g., Azure AD, Okta) for IAM integration?
