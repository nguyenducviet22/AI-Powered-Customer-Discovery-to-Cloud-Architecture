# Solution Architecture Proposal: trap2_sizing_vague

## Executive Summary
- **Client Context:** The client operates a livestream shopping platform and wants to expand across Southeast Asia. They experience massive traffic spikes during live sales events and need long‑term video replay storage, high security for customer data, and a modernized architecture to replace an old framework.
- **Domain:** Live commerce / e‑commerce streaming
- **Detected Scale / Metrics:** Concurrent viewers during peak events: not specified, Orders per second during sales spikes: not specified, Video storage volume (TB): not specified, Recovery time objective (RTO): not specified

This proposal outlines a Live commerce / e‑commerce streaming architecture for The client operates a livestream shopping platform and wants to expand across Southeast Asia. They experience massive traffic spikes during live sales events and need long‑term video replay storage, high security for customer data, and a modernized architecture to replace an old framework.. Based on the discovery notes, 11 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Implement a scalable database solution for transactional data
- Provide durable, long‑term video storage
- Deploy a CDN for low‑latency video streaming across SEA
- Set up load balancing to distribute traffic during peak events

### Non-Functional Requirements
- High security and data protection for customer information
- Ability to handle massive traffic spikes with high availability
- Scalable architecture to support regional expansion across Southeast Asia
- Long‑term retention of video replays
- Compliance with regional data privacy regulations

### Constraints & Compliance
- Current system built on an undocumented legacy framework
- No concrete metrics provided for traffic, storage, or recovery targets
- Architecture documentation to be delivered next week

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `tdsql` | TDSQL (Distributed MySQL) | Database | Transactional relational database for order processing — Provides distributed MySQL with strong consistency, horizontal sharding and HA, meeting scalable database requirement for e‑commerce transactions. |
| `cos` | Cloud Object Storage (COS) | Storage | Durable object storage for video recordings and long‑term replay retention — Highly durable, scalable object storage suitable for storing large volumes of video files with long‑term retention. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge CDN for low‑latency video streaming across Southeast Asia — Global edge caching accelerates video delivery to viewers in SEA, reducing latency. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Cloud Load Balancer to distribute traffic during peak live events — Layer 7 load balancer provides high‑availability traffic distribution and SSL termination for flash‑sale spikes. |
| `kms` | Key Management Service (KMS) | Security | Key Management Service for encryption of customer data at rest and in transit — Ensures data protection and compliance with regional privacy regulations. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall to protect web APIs and prevent OWASP attacks — Adds security layer for customer data and e‑commerce APIs. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | Anti‑DDoS protection to maintain availability during traffic spikes — Mitigates volumetric attacks ensuring service continuity during high‑traffic events. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes for scalable microservices architecture — Provides auto‑scaling, multi‑AZ deployment to handle massive traffic spikes and support regional expansion. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | EdgeOne for global acceleration and integrated WAF/DDoS at edge — Combines acceleration with edge security, improving latency and protection across SEA. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Cloud Access Management for fine‑grained IAM and compliance — Enables RBAC, MFA, and audit trails to meet data privacy regulations. |
| `cls` | Cloud Log Service (CLS) | Observability | Cloud Log Service for audit log retention and compliance reporting — Collects and retains logs for security audits and regulatory compliance. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
subgraph DB["Database"]
    tdsql["TDSQL Distributed MySQL"]
end
subgraph ST["Storage"]
    cos["Cloud Object Storage"]
end
subgraph NW["Networking"]
    clb["Cloud Load Balancer"]
    cdn["Content Delivery Network"]
end
subgraph SEC["Security"]
    kms["Key Management Service"]
    waf["Web Application Firewall"]
    antiddos["Anti-DDoS Pro Advanced"]
    cam["Cloud Access Management"]
end
subgraph COMP["Compute"]
    tke["Tencent Kubernetes Engine"]
end
subgraph EDGE["Edge"]
    edgeone["Tencent Cloud EdgeOne"]
end
subgraph OBS["Observability"]
    cls["Cloud Log Service"]
end
    user["User"]
    user --> antiddos
    antiddos --> edgeone
    edgeone --> waf
    waf --> cdn
    cdn --> clb
    clb --> tke
    tke --> tdsql
    tke --> cos
    kms --> tdsql
    kms --> cos
    cam --> tke
    cam --> tdsql
    cam --> cos
    cls --> antiddos
    cls --> waf
    cls --> tke
    cls --> tdsql
    cls --> cos
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What are the peak concurrent viewer counts and expected growth over the next 12 months?
- What are the target orders‑per‑second rates and required database transaction throughput?
- What is the expected total video storage volume (current and projected) and retention period?
- What are the desired recovery time objective (RTO) and recovery point objective (RPO) for the platform?
- Which specific security standards or compliance frameworks (e.g., GDPR, PDPA) must be adhered to?
- What is the budget range and timeline for the migration to a new architecture?
