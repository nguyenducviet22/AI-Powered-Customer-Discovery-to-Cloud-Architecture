# Solution Architecture Proposal: scenario_03_livestream_edtech

## Executive Summary
- **Client Context:** EduLive is a K‑12 online learning platform that runs small‑group interactive classes and large‑scale lecture livestreams. They need ultra‑low‑latency real‑time video for small groups and high‑capacity, multi‑bitrate streaming with CDN for mass lectures, plus automatic VOD with DRM, object storage for assets, and a Kubernetes‑based portal with MySQL backend.
- **Domain:** Education Technology
- **Detected Scale / Metrics:** <300ms latency requirement for real‑time classes, Up to 5,000+ concurrent viewers per lecture, >200 concurrent classroom rooms during peak, Peak usage 19:30‑21:30 daily, weekends 3x weekday traffic

This proposal outlines a Education Technology architecture for EduLive is a K‑12 online learning platform that runs small‑group interactive classes and large‑scale lecture livestreams. They need ultra‑low‑latency real‑time video for small groups and high‑capacity, multi‑bitrate streaming with CDN for mass lectures, plus automatic VOD with DRM, object storage for assets, and a Kubernetes‑based portal with MySQL backend.. Based on the discovery notes, 14 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Ultra‑low‑latency (<300ms) audio/video for 1‑on‑1 to 1‑on‑6 classes (WebRTC/TRTC)
- Mass lecture livestream with multi‑bitrate transcoding (360p/720p/1080p)
- CDN delivery to minimise lag and bandwidth usage
- Automatic recording of each session with VOD playback
- DRM protection for recorded videos
- Object storage for PDFs, avatars, raw video files
- Containerised student portal, scheduling and payment system on Kubernetes
- MySQL database for student profiles and orders

### Non-Functional Requirements
- No jitter even on rural broadband connections
- High availability and automatic scaling for peak evenings and weekends
- Security and DRM to prevent unauthorized downloads
- Operational simplicity compared to self‑hosted Jitsi
- Compliance with education data privacy regulations

### Constraints & Compliance
- Must operate reliably over low‑bandwidth rural networks
- Solution should integrate with existing Kubernetes and MySQL stack
- Prefer cloud regions that minimise latency to target provinces
- Budget and timeline not yet defined but ops burden must be reduced

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `trtc` | Tencent Real-Time Communication (TRTC) | Media & RTC | Ultra‑low‑latency real‑time audio/video for 1‑on‑1 to 1‑on‑6 interactive classes — Provides <300ms latency RTC SDK and global network required for small‑group classrooms. |
| `css` | Cloud Streaming Services (CSS) | Media & RTC | Mass lecture livestream with multi‑bitrate transcoding (360p/720p/1080p) — Handles live video ingestion, real‑time transcoding and broadcast to large audiences. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge caching and delivery for live streams and VOD content — Accelerates video distribution, reduces bandwidth and latency for viewers worldwide. |
| `vod` | Video on Demand (VOD) | Media & RTC | Automatic recording of sessions, VOD playback, and DRM protection — Records live streams, transcodes to on‑demand formats and applies DRM encryption. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for PDFs, avatars, raw video files and other assets — Highly durable, scalable storage for unstructured educational content. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for the containerised student portal, scheduling and payment system — Provides autoscaling, multi‑AZ high availability and native integration with existing MySQL. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL database for student profiles, orders and transactional data — Offers HA, automated backups and read replicas suitable for the portal’s workload. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | Global anycast acceleration to minimise jitter and latency on low‑bandwidth rural networks — Edge acceleration, DDoS mitigation and network optimisation improve experience for remote users. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Load balancing across TKE nodes and any auxiliary services — Ensures high availability and distributes traffic during peak lecture periods. |
| `monitor` | Cloud Monitor | Observability | Real‑time metrics, alerting and autoscaling triggers for peak evenings and weekends — Monitors CPU, network, and viewer counts to drive automatic scaling policies. |
| `kms` | Key Management Service (KMS) | Security | Key management for DRM encryption and data‑at‑rest protection — Manages cryptographic keys used by VOD DRM and protects sensitive educational data. |
| `waf` | Web Application Firewall (WAF) | Security | Web Application Firewall protecting portal APIs and streaming services — Defends against OWASP attacks, bots and unauthorized access to video assets. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Identity and access management for compliance with education data‑privacy regulations — Provides fine‑grained RBAC, MFA and audit capabilities required for regulatory compliance. |
| `cls` | Cloud Log Service (CLS) | Observability | Centralized logging for audit trails and compliance reporting — Collects and retains logs from all services, supporting security audits and data‑privacy mandates. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    user["Student Teacher"]
    
    subgraph media_rtc["Media & RTC"]
        trtc["Tencent Real-Time Communication"]
        css["Cloud Streaming Services"]
        vod["Video on Demand"]
    end
    
    subgraph storage["Storage"]
        cos["Cloud Object Storage"]
    end
    
    subgraph compute_containers["Compute & Containers"]
        tke["Tencent Kubernetes Engine"]
    end
    
    subgraph database["Database"]
        mysql["TencentDB for MySQL"]
    end
    
    subgraph networking_edge["Networking & Edge"]
        cdn["Content Delivery Network"]
        edgeone["Tencent Cloud EdgeOne"]
    end
    
    subgraph networking["Networking"]
        clb["Cloud Load Balancer"]
    end
    
    subgraph security["Security"]
        kms["Key Management Service"]
        waf["Web Application Firewall"]
    end
    
    subgraph security_governance["Security & Governance"]
        cam["Cloud Access Management"]
    end
    
    subgraph observability["Observability"]
        monitor["Cloud Monitor"]
        cls["Cloud Log Service"]
    end
    
    %% User access path
    user --> edgeone
    edgeone --> cdn
    cdn --> css
    cdn --> vod
    user --> trtc
    user --> vod
    
    %% Application access
    user --> clb
    clb --> tke
    tke --> mysql
    tke --> cos
    tke --> trtc
    tke --> css
    tke --> vod
    
    %% Security controls
    cam --> tke
    cam --> mysql
    cam --> cos
    waf --> clb
    waf --> edgeone
    kms --> vod
    kms --> cos
    
    %% Observability
    monitor --> tke
    monitor --> mysql
    monitor --> clb
    monitor --> edgeone
    monitor --> css
    monitor --> trtc
    monitor --> vod
    cls --> tke
    cls --> mysql
    cls --> clb
    cls --> edgeone
    cls --> css
    cls --> trtc
    cls --> vod
```

## Security & High Availability
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the maximum number of simultaneous lecture streams you anticipate, and the total concurrent viewer count across all streams?
- Do you have specific data residency or compliance requirements (e.g., local education regulations, GDPR) for student data and recorded videos?
- Which cloud regions or edge locations are preferred to achieve the <300ms latency for rural provinces?
- What is the desired retention period for recorded videos and associated storage cost expectations?
- Do you need integration with existing authentication providers (SSO, LDAP) for the portal and streaming services?
