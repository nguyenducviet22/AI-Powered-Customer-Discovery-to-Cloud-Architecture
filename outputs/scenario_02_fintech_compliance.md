# Solution Architecture Proposal: scenario_02_fintech_compliance

## Executive Summary
- **Client Context:** PayFast Fintech operates an e-wallet and micro-lending platform. The discovery meeting included the CISO, Head of Engineering, and an external compliance auditor. Security and compliance (PCI-DSS, central bank data residency) are the top priority, with cost as a secondary concern but requiring transparent pricing.
- **Domain:** Fintech (E-wallet & Micro-lending)
- **Detected Scale / Metrics:** High-throughput relational DB for core ledger with strong consistency, Horizontal scaling via distributed MySQL anticipated, Frequent brute-force attacks on login/OTP APIs requiring rate limiting

This proposal outlines a Fintech (E-wallet & Micro-lending) architecture for PayFast Fintech operates an e-wallet and micro-lending platform. The discovery meeting included the CISO, Head of Engineering, and an external compliance auditor. Security and compliance (PCI-DSS, central bank data residency) are the top priority, with cost as a secondary concern but requiring transparent pricing.. Based on the discovery notes, 10 catalog product(s) were mapped and 4 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- E-wallet and micro-lending services
- Payment APIs with DDoS protection and WAF
- Login/OTP APIs with rate limiting
- Core ledger with zero transaction data loss (RPO=0)
- Containerized Go and Java services running on Kubernetes

### Non-Functional Requirements
- PCI-DSS compliance
- Central bank data residency in Vietnam/Singapore region (prefer closest region)
- Database never exposed to public internet
- VPC with isolated DMZ, App, and DB subnets
- DDoS protection and WAF for all payment APIs
- Encryption of sensitive data (national ID, card numbers) using KMS with customer-managed keys and periodic rotation
- Least-privilege access for ops engineers via IAM/RBAC with mandatory MFA
- Centralized retention of all access logs and system changes for at least 1 year (SIEM/Log service)
- Financial-grade HA for core ledger (RPO=0)
- Rate limiting at API gateway/WAF to mitigate brute-force attacks

### Constraints & Compliance
- Data residency restricted to Vietnam/Singapore region
- Database must never be publicly accessible
- Security and compliance are priority #1; cost is priority #2 but requires clear pricing breakdown

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for containerized Go/Java microservices — Client runs containerized Go and Java services on Kubernetes; TKE provides managed Kubernetes with multi-AZ HA, autoscaling, and integrates with VPC for network isolation. |
| `tdsql` | TDSQL (Distributed MySQL) | Database | Core ledger database with financial-grade HA and strong consistency — Client requires high-throughput relational DB for core ledger with RPO=0, horizontal scaling via distributed MySQL, and financial-grade HA. TDSQL is a distributed MySQL with strong consistency, horizontal sharding, and financial-grade HA, matching core banking/fintech ledger use case. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network isolation with DMZ, App, and DB subnets — Client requires VPC with isolated DMZ, App, and DB subnets, and database never exposed to public internet. VPC provides isolated private virtual network with subnets, route tables, and NAT Gateway for compliance segmentation. |
| `apigw` | API Gateway | Networking / API | API Gateway for payment and login/OTP APIs with rate limiting — Client needs payment APIs and login/OTP APIs with rate limiting to mitigate brute-force attacks. API Gateway provides managed API management, routing, rate limiting, authentication, and throttling. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall for payment API protection and PCI-DSS compliance — Client requires WAF for all payment APIs to protect against OWASP Top 10, SQL injection, XSS, and credential stuffing, and to support PCI-DSS compliance. WAF provides these protections. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | DDoS protection for payment APIs — Client requires DDoS protection for payment APIs against volumetric, SYN flood, and CC attacks. Anti-DDoS Pro/Advanced provides high-capacity DDoS scrubbing. |
| `kms` | Key Management Service (KMS) | Security | Key Management Service for encryption of sensitive data with customer-managed keys — Client requires encryption of sensitive data (national ID, card numbers) using KMS with customer-managed keys and periodic rotation. KMS provides managed cryptographic key lifecycle, BYOK, and compliance. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management for least-privilege access with MFA — Client requires least-privilege access for ops engineers via IAM/RBAC with mandatory MFA. CAM provides fine-grained RBAC, SSO/MFA, and audit compliance. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized log service for audit log retention and SIEM — Client requires centralized retention of all access logs and system changes for at least 1 year for SIEM/compliance. CLS provides centralized log collection, indexing, real-time search, and audit trail retention. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Cloud Load Balancer for high-availability traffic distribution to Kubernetes services — Client's containerized services on Kubernetes need high-availability Layer 4/7 load balancing for traffic distribution, SSL termination, and flash sale traffic handling. CLB distributes traffic across TKE instances. |

### Capability Gaps (Out-of-Catalog Requests)
- **Central bank data residency in Vietnam/Singapore region (prefer closest region)**: No product in catalog manages data residency or region selection; this is a deployment constraint requiring region-specific deployment.
- **Data residency restricted to Vietnam/Singapore region**: No product in catalog enforces data residency; this is a regulatory constraint on deployment geography.
- **Security and compliance are priority #1; cost is priority #2 but requires clear pricing breakdown**: Pricing breakdown and cost transparency are commercial/contractual matters not addressed by any product in the catalog.
- **E-wallet and micro-lending services**: No product in catalog provides e-wallet or micro-lending application logic; this is a custom application to be built using infrastructure products.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph EdgeSecurity["Edge Security"]
        antiddos["Anti-DDoS Pro Advanced"]
        waf["Web Application Firewall WAF"]
    end
    subgraph APILayer["API Layer"]
        apigw["API Gateway"]
        clb["Cloud Load Balancer CLB"]
    end
    subgraph ComputeLayer["Compute Layer"]
        tke["Tencent Kubernetes Engine TKE"]
    end
    subgraph DataLayer["Data Layer"]
        tdsql["TDSQL Distributed MySQL"]
    end
    subgraph SecurityGovernance["Security Governance"]
        kms["Key Management Service KMS"]
        cam["Cloud Access Management CAM"]
    end
    subgraph Observability["Observability"]
        cls["Cloud Log Service CLS"]
    end
    subgraph NetworkFoundation["Network Foundation"]
        vpc["Virtual Private Cloud VPC"]
    end

    antiddos --> waf
    waf --> apigw
    apigw --> clb
    clb --> tke
    tke --> tdsql

    vpc --> antiddos
    vpc --> waf
    vpc --> apigw
    vpc --> clb
    vpc --> tke
    vpc --> tdsql
    vpc --> kms
    vpc --> cam
    vpc --> cls

    tke --> kms
    tke --> cam
    tke --> cls
    tdsql --> kms
    apigw --> cam
    apigw --> cls
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What are the expected peak transaction volumes (TPS) and data growth rates for the core ledger to properly size the distributed MySQL cluster?
- What is the current Kubernetes platform (managed service like EKS/GKE/AKS or self-managed) and version, and are there any existing cluster security policies?
- What are the specific data residency requirements per data type (e.g., must all PII and transaction data remain in Vietnam, or can some reside in Singapore)?
- What is the existing SIEM/log aggregation solution, or is a new centralized logging service required?
- What is the target timeline for PCI-DSS certification and production go-live?
