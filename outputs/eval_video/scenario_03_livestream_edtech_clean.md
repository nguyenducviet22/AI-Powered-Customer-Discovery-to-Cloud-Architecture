# Solution Architecture Proposal: scenario_03_livestream_edtech

## Executive Summary
- **Client Context:** EduLive is a K-12 online learning platform offering two classroom models: small group live classes with ultra‑low latency audio/video, and mass lecture livestreams for up to 5,000+ students with Q&A. Sessions are recorded for VOD with DRM, assets stored in object storage, and the portal/backend runs on Kubernetes with MySQL.
- **Domain:** Education / K-12 Online Learning
- **Detected Scale / Metrics:** 5,000+ concurrent students per lecture, 200+ concurrent small‑group rooms cause failures on current Jitsi, Peak usage 19:30‑21:30 daily, Sat/Sun traffic 3x weekday levels, Continuous recording storage for each session

This proposal outlines a Education / K-12 Online Learning architecture for EduLive is a K-12 online learning platform offering two classroom models: small group live classes with ultra‑low latency audio/video, and mass lecture livestreams for up to 5,000+ students with Q&A. Sessions are recorded for VOD with DRM, assets stored in object storage, and the portal/backend runs on Kubernetes with MySQL.. Based on the discovery notes, 12 catalog product(s) were mapped and 1 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Real‑time audio/video for small groups with latency <300 ms and no jitter
- Mass lecture livestream with multi‑bitrate (360p/720p/1080p) transcoding
- CDN delivery for livestream to minimise lag and bandwidth
- Automatic post‑session recording saved to VOD with DRM protection
- Object storage for PDFs, avatars, raw video files
- Containerized student portal, scheduling, and payment services on Kubernetes
- MySQL database for student profiles and order management

### Non-Functional Requirements
- Ultra‑low latency (<300 ms) and jitter‑free experience for live interaction
- High availability and auto‑scaling to handle peak load and 3x weekend traffic
- Secure DRM to prevent unauthorized download of course videos
- Data protection for minors (COPPA/GDPR compliance) and encryption at rest/in transit
- Low operational overhead compared to self‑hosted Jitsi

### Constraints & Compliance
- Existing self‑hosted Jitsi cannot support >200 concurrent rooms
- Must integrate with current object storage (COS) and MySQL schema
- Potential regional data residency requirements for student data

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `trtc` | Tencent Real-Time Communication (TRTC) | Media & RTC | Ultra‑low‑latency real‑time audio/video for small‑group classrooms — Provides <300 ms latency and jitter‑free communication, matching the requirement for interactive 1‑on‑6 sessions. |
| `css` | Cloud Streaming Services (CSS) | Media & RTC | Mass lecture live streaming with multi‑bitrate transcoding — Handles live video ingestion and real‑time transcoding to 360p/720p/1080p for audiences of 5,000+ students. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge delivery of live streams and VOD content — Caches both live broadcast and recorded video at global edge nodes, reducing latency and bandwidth consumption. |
| `vod` | Video on Demand (VOD) | Media & RTC | Post‑session recording, DRM encryption and on‑demand playback — Automatically records sessions, applies DRM protection, stores assets and serves them as VOD. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for PDFs, avatars, raw video files and VOD assets — Highly durable, scalable storage for all unstructured media and document assets. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for containerized portal, scheduling and payment services — Provides auto‑scaling, multi‑AZ high availability and native integration with other cloud services. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL database for student profiles and order management — Fully managed, HA MySQL service compatible with the existing schema. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancing and high availability for web and API traffic — Distributes incoming requests across TKE pods or CVMs, supports SSL termination and ensures HA. |
| `monitor` | Cloud Monitor | Observability | Observability, metrics and autoscaling triggers — Collects real‑time metrics and alerts to drive auto‑scaling during peak loads and weekend traffic spikes. |
| `kms` | Key Management Service (KMS) | Security | Key management for DRM and data‑at‑rest encryption — Manages cryptographic keys used by VOD DRM and encrypts objects stored in COS, supporting COPPA/GDPR compliance. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management for compliance governance — Provides fine‑grained RBAC, MFA and audit logging to meet minor‑data protection requirements. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Network isolation and regional data residency — Creates private subnets and isolates resources in the required geographic region. |

### Capability Gaps (Out-of-Catalog Requests)
- **Interactive Q&A feature for mass lecture livestream**: The catalog does not contain a dedicated product for real‑time Q&A; it would need to be built using custom application logic on top of existing services.

## Architecture Diagram

```mermaid
flowchart TB
    user["Student/Teacher"]
    
    subgraph SG_MediaRTC["Media & RTC"]
        trtc["Tencent Real-Time Communication"]
        css["Cloud Streaming Services"]
        vod["Video on Demand"]
    end
    
    subgraph SG_NetworkingEdge["Networking / Edge"]
        cdn["Content Delivery Network"]
        vpc["Virtual Private Cloud"]
        clb["Cloud Load Balancer"]
    end
    
    subgraph SG_Storage["Storage"]
        cos["Cloud Object Storage"]
    end
    
    subgraph SG_Compute["Compute / Containers"]
        tke["Tencent Kubernetes Engine"]
    end
    
    subgraph SG_Database["Database"]
        mysql["TencentDB for MySQL"]
    end
    
    subgraph SG_Observability["Observability"]
        monitor["Cloud Monitor"]
    end
    
    subgraph SG_Security["Security"]
        kms["Key Management Service"]
        cam["Cloud Access Management"]
    end
    
    user --> clb
    vpc --> clb
    vpc --> tke
    clb --> tke
    tke --> trtc
    tke --> css
    tke --> vod
    tke --> cos
    tke --> mysql
    css --> cdn
    vod --> cdn
    vod --> kms
    cos --> kms
    cam --> tke
    cam --> monitor
    tke --> monitor
    trtc --> monitor
    css --> monitor
    vod --> monitor
    clb --> monitor
    cdn --> monitor
    kms --> monitor
    mysql --> monitor
    cos --> monitor
    vpc --> monitor
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected maximum number of simultaneous small‑group (1‑on‑6) sessions during peak hours?
- How much video storage (TB/month) do you anticipate for recordings and raw assets?
- Which DRM technology or licensing model do you prefer (e.g., Widevine, PlayReady, custom)?
- Are there specific compliance standards (COPPA, GDPR, local education regulations) that must be met?
- Do you have a preferred cloud region or latency target for CDN edge locations?
