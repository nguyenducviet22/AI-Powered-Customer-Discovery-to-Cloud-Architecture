# Solution Architecture Proposal: scenario_02_fintech_compliance

## Executive Summary
- **Client Context:** PayFast Fintech, an e‑wallet and micro‑lending platform, held a discovery call on 20 Nov with CISO Tuan, Head of Engineering Linh and a compliance auditor to discuss building a secure, PCI‑DSS‑compliant cloud solution for their payment APIs and core ledger.
- **Domain:** Fintech / Payments
- **Detected Scale / Metrics:** To be sized

This proposal outlines a Fintech / Payments architecture for PayFast Fintech, an e‑wallet and micro‑lending platform, held a discovery call on 20 Nov with CISO Tuan, Head of Engineering Linh and a compliance auditor to discuss building a secure, PCI‑DSS‑compliant cloud solution for their payment APIs and core ledger.. Based on the discovery notes, 9 catalog product(s) were mapped and 3 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Containerised services written in Go and Java deployed on Kubernetes
- High‑throughput relational database with strong consistency for the core ledger (potentially distributed MySQL)
- Private network (VPC) with isolated DMZ, application and database subnets
- API gateway with rate‑limiting for login/OTP endpoints
- DDoS protection and Web Application Firewall for all payment APIs
- Customer‑managed KMS keys with periodic rotation for encrypting national ID and card numbers
- IAM/RBAC with least‑privilege access and mandatory MFA for operations engineers
- Centralised log collection and retention for at least 1 year for audit (SIEM/log service)

### Non-Functional Requirements
- PCI‑DSS compliance
- Data residency in Vietnam or Singapore (DB never exposed to public internet)
- Financial‑grade high availability with zero transaction data loss (RPO = 0)
- Horizontal scalability of the relational database
- Secure network isolation between tiers
- Audit‑ready logging and change tracking
- Cost transparency and clear pricing breakdown

### Constraints & Compliance
- Must run in a VN or Singapore region (closest to customers)
- Database must never be reachable from the public internet
- Strict budget consideration (cost is secondary to security but requires detailed pricing)
- Compliance with central bank data residency rules and PCI‑DSS

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for deploying containerised Go and Java microservices — Provides a fully managed, autoscaling K8s environment that meets the requirement for containerised services on Kubernetes. |
| `tdsql` | TDSQL (Distributed MySQL) | Database | Distributed MySQL database for the core ledger with strong consistency and zero data loss — TDSQL offers financial‑grade HA, synchronous replication, horizontal sharding and RPO = 0, matching the high‑throughput, strongly consistent ledger requirement. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Private network with isolated DMZ, application and database subnets — Creates a VPC with separate subnets and routing tables, enabling network isolation between tiers as specified. |
| `apigw` | API Gateway | Networking / API | API Gateway with rate‑limiting for login/OTP endpoints — Managed API gateway supports request throttling, authentication and routing, fulfilling the rate‑limiting need. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS protection for all payment APIs — Provides high‑capacity DDoS scrubbing to ensure availability of the payment APIs against volumetric attacks. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall for API security and PCI‑DSS compliance — Protects APIs from OWASP Top 10 threats and is listed as supporting PCI‑DSS compliance. |
| `kms` | Key Management Service (KMS) | Security | Customer‑managed key management with periodic rotation — Enables BYOK and automated key rotation for encrypting national ID and card numbers. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | IAM/RBAC with least‑privilege access and mandatory MFA for engineers — Provides fine‑grained role‑based access control, MFA enforcement and audit logging. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralised log collection with 1‑year retention for audit purposes — Collects, indexes and retains logs for compliance and SIEM use cases. |

### Capability Gaps (Out-of-Catalog Requests)
- **Data residency in Vietnam or Singapore (DB never exposed to public internet)**: Residency is achieved by selecting the appropriate cloud region, which is a deployment choice rather than a cataloged product.
- **Cost transparency and clear pricing breakdown**: The catalog does not contain a product that provides pricing breakdown or cost‑transparency features.
- **Strict budget consideration (cost is secondary to security but requires detailed pricing)**: Budget planning and detailed pricing analysis are consulting activities, not represented by any catalog item.

## Architecture Diagram

```mermaid
flowchart TB
    client_app["Client Application"]
    api_gw["API Gateway"]
    waf["Web Application Firewall"]
    antiddos["Anti DDoS Pro Advanced"]
    vpc["Virtual Private Cloud"]
    tke["Tencent Kubernetes Engine TKE"]
    tdsql["TDSQL Distributed MySQL"]
    kms["Key Management Service"]
    cam["Cloud Access Management"]
    cls["Cloud Log Service"]

    client_app --> api_gw
    api_gw --> waf
    waf --> antiddos
    antiddos --> vpc
    vpc --> tke
    tke --> tdsql

    cam --> tke
    kms --> tke
    cls --> tke
    cls --> tdsql

    subgraph SG_Network["Networking"]
        api_gw
        waf
        antiddos
        vpc
    end

    subgraph SG_Compute["Compute / Containers"]
        tke
    end

    subgraph SG_Database["Database"]
        tdsql
    end

    subgraph SG_Security["Security"]
        kms
        cam
    end

    subgraph SG_Observability["Observability"]
        cls
    end
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected daily/peak transaction volume and API request rate (QPS) to size the database and ingress layer?
- Do you have a preferred cloud provider or existing contracts that would influence region and service choices?
- What are your RTO (Recovery Time Objective) expectations for the ledger database in addition to the RPO=0 requirement?
- Are there any existing CI/CD pipelines, container registries, or monitoring tools that need to be integrated?
- Do you require multi‑region active‑active deployment for disaster recovery, or is a single‑region active‑passive model acceptable?
