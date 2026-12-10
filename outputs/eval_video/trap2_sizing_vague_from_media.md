# Solution Architecture Proposal: trap2_sizing_vague_notes

## Executive Summary
- **Client Context:** The client operates a fast‑growing live‑commerce platform in Southeast Asia, aiming to expand across the region. They need to support live shopping streams, store replay videos long‑term, and protect customer data while handling traffic spikes from major sales events and popular KOL broadcasts.
- **Domain:** Live commerce / e‑commerce video streaming
- **Detected Scale / Metrics:** Peak concurrent viewers during KOL live events (to be defined), Orders per second during peak KOL drops (to be defined), Total video storage volume for long‑term replay archive (to be defined), Traffic surge magnitude during major sales campaigns (qualitative)

This proposal outlines a Live commerce / e‑commerce video streaming architecture for The client operates a fast‑growing live‑commerce platform in Southeast Asia, aiming to expand across the region. They need to support live shopping streams, store replay videos long‑term, and protect customer data while handling traffic spikes from major sales events and popular KOL broadcasts.. Based on the discovery notes, 10 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Scalable video storage for live stream content and long‑term replay archives
- Reliable CDN to deliver smooth streaming of live commerce videos
- Load balancing to handle traffic bursts and KOL spikes
- Robust, modern database to support platform operations

### Non-Functional Requirements
- Ability to absorb massive traffic surges during sales campaigns without degradation
- Support sudden KOL traffic spikes with high availability
- Strong security posture; customer data must never be leaked
- Data durability and long‑term retention for video replays

### Constraints & Compliance
- Architecture documentation must be provided by next week
- Timeline for detailed sizing and design pending receipt of architecture doc
- No explicit budget disclosed yet
- Compliance with strict data protection requirements

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `css` | Cloud Streaming Services (CSS) | Media & RTC | Live video ingestion, transcoding, and broadcast — Provides low-latency live streaming capabilities required for live commerce broadcasts to massive audiences. |
| `cos` | Cloud Object Storage (COS) | Storage | Scalable object storage for live stream recordings and replay archives — Highly durable, scalable storage suitable for storing large volumes of video files and retaining them long‑term. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge content delivery for smooth video playback — Accelerates delivery of live and on‑demand video to viewers across Southeast Asia, reducing latency and offloading origin traffic. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancing for web and API traffic — Distributes incoming traffic across compute nodes, handling flash‑sale spikes and KOL broadcast surges with high availability. |
| `mysql` | TencentDB for MySQL | Database | Transactional database for e‑commerce operations — Managed MySQL offers strong consistency, multi‑AZ HA, and read replicas, fitting order processing and user data needs. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Edge security and acceleration — Provides global anycast acceleration, WAF, and DDoS mitigation at the edge, protecting against traffic floods and attacks during sales events. |
| `antiddos` | Anti-DDoS Pro / Advanced | Security | Network‑level DDoS protection — Ensures the platform can absorb massive volumetric attacks without service degradation, complementing EdgeOne. |
| `kms` | Key Management Service (KMS) | Security | Encryption key management — Enables envelope encryption of customer data at rest (COS, MySQL) and in transit, meeting strict data‑protection requirements. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management — Provides fine‑grained RBAC, MFA, and audit capabilities to enforce least‑privilege access to all resources. |
| `waf` | Web Application Firewall (WAF) | Security | Web application firewall — Protects APIs and web front‑ends from OWASP Top 10 attacks, enhancing overall security posture. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    subgraph Media_RTC["Media & RTC"]
        css["Cloud Streaming Services"]
    end
    subgraph Storage["Storage"]
        cos["Cloud Object Storage"]
    end
    subgraph Networking_Edge["Networking / Edge"]
        cdn["Content Delivery Network"]
        edgeone["Tencent Cloud EdgeOne"]
    end
    subgraph Networking["Networking"]
        clb["Cloud Load Balancer"]
    end
    subgraph Database["Database"]
        mysql["TencentDB for MySQL"]
    end
    subgraph Security["Security"]
        antiddos["Anti-DDoS Pro / Advanced"]
        kms["Key Management Service"]
        waf["Web Application Firewall"]
    end
    subgraph Governance["Security / Governance"]
        cam["Cloud Access Management"]
    end

    css --> cos
    css --> cdn
    cdn --> edgeone
    edgeone --> clb
    clb --> waf
    waf --> antiddos
    antiddos --> mysql
    mysql --> cam
    kms --> css
    kms --> cos
    kms --> cdn
    cam --> css
    cam --> cos
    cam --> cdn
    cam --> clb
    cam --> mysql
    cam --> antiddos
    cam --> waf
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).

## Open Questions
- What are the target numbers for peak concurrent viewers, orders per second, and total storage volume you anticipate for the next 12‑18 months?
- Which regulatory frameworks (e.g., GDPR, PDPA, local data residency) must the solution comply with, and are there any specific encryption or audit requirements?
- Do you have preferred cloud regions or latency constraints for serving Southeast Asian users, and are there any existing vendor lock‑ins or technology stacks that must be retained?
