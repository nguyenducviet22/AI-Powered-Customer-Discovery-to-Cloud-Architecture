# Solution Architecture Proposal: trap2_sizing_vague

## Executive Summary
- **Client Context:** The client is a livestream shopping platform founded by Phương, looking to expand across Southeast Asia. They experience traffic spikes during live sales and need long‑term video replay storage, high security, and a modernized architecture.
- **Domain:** E‑commerce / Live streaming
- **Detected Scale / Metrics:** To be sized

This proposal outlines a E‑commerce / Live streaming architecture for The client is a livestream shopping platform founded by Phương, looking to expand across Southeast Asia. They experience traffic spikes during live sales and need long‑term video replay storage, high security, and a modernized architecture.. Based on the discovery notes, 11 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Scalable video streaming with CDN
- Long‑term storage for video replays
- Database for transactional data (orders, user profiles)
- Load balancing across application servers
- Integration with existing (legacy) framework

### Non-Functional Requirements
- High security for customer data (confidentiality, encryption)
- High availability to handle traffic spikes
- Low latency streaming for live viewers
- Ability to scale horizontally across SEA regions

### Constraints & Compliance
- Legacy framework unknown version may limit migration path
- No disclosed budget or timeline yet
- Potential data residency requirements for SEA

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge caching and acceleration for live video streams — Provides a global CDN to cache and deliver video streams, reducing latency and offloading origin servers, satisfying the scalable video streaming requirement. |
| `cos` | Cloud Object Storage (COS) | Storage | Long‑term object storage for video replay files — Highly durable, scalable object storage ideal for storing large video recordings and retaining them for replay. |
| `mysql` | TencentDB for MySQL | Database | Managed relational database for orders and user profiles — Offers ACID transactions, Multi‑AZ HA, automated backups and read replicas, meeting the transactional data needs of an e‑commerce platform. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancer distributing traffic across application servers — Layer 4/7 load balancing with SSL termination ensures high availability and can handle traffic spikes during live sales. |
| `cvm` | Cloud Virtual Machine (CVM) | Compute | Compute hosts for legacy framework components — Provides lift‑and‑shift VMs compatible with existing legacy monolith, enabling integration without immediate refactoring. |
| `kms` | Key Management Service (KMS) | Security | Encryption key management for data at rest and in transit — Manages cryptographic keys for envelope encryption, ensuring confidentiality of customer data. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management for fine‑grained permissions — Enables RBAC, MFA and least‑privilege policies, supporting high security and compliance requirements. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall protecting APIs and web front‑ends — Defends against OWASP Top 10 attacks, SQL injection, XSS, and bot traffic, enhancing overall security posture. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Container orchestration platform for horizontally scalable microservices — Managed Kubernetes with auto‑scaling across multiple AZs/regions fulfills high availability, horizontal scaling across SEA, and modernizes the architecture. |
| `css` | Cloud Streaming Services (CSS) | Media & RTC | Live video ingestion, transcoding, and low‑latency broadcast — Provides ultra‑low latency live streaming (sub‑300 ms) and scalable transcoding, meeting low‑latency live viewer requirements. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Edge security and acceleration (anycast, DDoS protection) — Adds global anycast acceleration, DDoS mitigation and edge‑level security, further reducing latency and ensuring service continuity during spikes. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    user["User"]
    
    subgraph EDGE["Edge Layer"]
        edgeone["Tencent Cloud EdgeOne"]
        waf["Web Application Firewall"]
        cdn["Content Delivery Network"]
    end
    
    subgraph NETWORK["Network"]
        clb["Cloud Load Balancer"]
    end
    
    subgraph COMPUTE["Compute"]
        tke["Tencent Kubernetes Engine"]
        cvm["Cloud Virtual Machine"]
    end
    
    subgraph STORAGE["Storage"]
        cos["Cloud Object Storage"]
    end
    
    subgraph DATABASE["Database"]
        mysql["TencentDB for MySQL"]
    end
    
    subgraph SECURITY["Security & Governance"]
        kms["Key Management Service"]
        cam["Cloud Access Management"]
    end
    
    user --> edgeone
    edgeone --> waf
    edgeone --> cdn
    cdn --> css["Cloud Streaming Services"]
    css --> tke
    tke --> cvm
    tke --> clb
    cvm --> clb
    clb --> mysql
    clb --> cos
    
    cam --> edgeone
    cam --> waf
    cam --> cdn
    cam --> tke
    cam --> cvm
    cam --> clb
    cam --> mysql
    cam --> cos
    
    kms --> mysql
    kms --> cos
    kms --> tke
    kms --> cvm
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).

## Open Questions
- What is the peak concurrent viewer count and orders per second during a major live event?
- What total storage volume (TB) is required for video replay retention and for how many days?
- What are the RPO/RTO targets for database and video assets?
- Which cloud regions are preferred for data residency and latency considerations?
- Do you have a target launch or migration timeline and budget range?
- What version of the current framework is in use, and are there any proprietary components?
