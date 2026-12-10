# Solution Architecture Proposal: scenario_03_livestream_edtech

## Executive Summary
- **Client Context:** EduLive is a K-12 online learning platform offering small group live classes and large lecture livestreams. They need ultra‑low latency interactive video, high‑scale livestream with CDN, automatic VOD with DRM, and a containerized backend on Kubernetes with MySQL, replacing their self‑hosted Jitsi solution.
- **Domain:** Education Technology / Online Learning
- **Detected Scale / Metrics:** Latency requirement <300ms for small group classes, Live lecture audience up to 5,000+ concurrent students, Peak usage 19:30‑21:30 daily, 7 days a week, Weekend traffic 3x higher than weekdays, Current failure point at >200 concurrent Jitsi rooms

This proposal outlines a Education Technology / Online Learning architecture for EduLive is a K-12 online learning platform offering small group live classes and large lecture livestreams. They need ultra‑low latency interactive video, high‑scale livestream with CDN, automatic VOD with DRM, and a containerized backend on Kubernetes with MySQL, replacing their self‑hosted Jitsi solution.. Based on the discovery notes, 14 catalog product(s) were mapped and 0 capability gap(s) were flagged for follow-up.

## Extracted Requirements

### Functional Requirements
- Real‑time audio/video with ultra‑low latency and no jitter for 1‑on‑1 to 1‑on‑6 classes (WebRTC/TRTC)
- Mass lecture livestream with multi‑bitrate transcoding (360p/720p/1080p)
- CDN delivery for livestream to reduce lag and bandwidth
- Automatic recording of each session and VOD storage
- DRM protection for recorded videos
- Object storage for PDFs, avatars, raw video files
- Containerized student portal, scheduling, and payment services on Kubernetes
- MySQL database for student profiles and orders

### Non-Functional Requirements
- Ultra‑low latency (<300ms) and jitter‑free experience even in rural provinces
- Scalable to handle 5,000+ concurrent viewers and >200 simultaneous classrooms
- High availability and reduced operational overhead compared to self‑hosted Jitsi
- Secure DRM and data protection for K‑12 content
- Compliance with education data privacy regulations (e.g., COPPA, GDPR if applicable)
- Efficient bandwidth usage via adaptive bitrate and CDN

### Constraints & Compliance
- Solution must operate reliably over limited/bandwidth‑constrained rural networks
- Must replace existing self‑hosted Jitsi with a managed service
- Limited ops staff – preference for managed services with minimal maintenance
- Potential regional data residency requirements for student data

## Recommended Architecture

| Product ID | Cloud Service | Category | Role & Rationale |
|---|---|---|---|
| `trtc` | Tencent Real-Time Communication (TRTC) | Media & RTC | Ultra‑low‑latency real‑time audio/video engine for interactive 1‑on‑1 to 1‑on‑6 classes — Provides <300 ms latency and jitter‑free WebRTC communication, directly replacing Jitsi for classroom sessions. |
| `css` | Cloud Streaming Services (CSS) | Media & RTC | Live streaming ingestion and multi‑bitrate transcoding for large lecture broadcasts — Supports one‑to‑many livestream with adaptive bitrate (360p/720p/1080p) and low‑latency broadcast to thousands of viewers. |
| `cdn` | Content Delivery Network (CDN) | Networking / Edge | Edge content delivery network for livestream distribution — Caches live streams at global edge nodes, reducing lag, bandwidth consumption, and improving viewer experience in rural areas. |
| `vod` | Video on Demand (VOD) | Media & RTC | Automatic recording, VOD storage, and DRM protection for session videos — Records each class, stores the media, applies DRM encryption, and provides on‑demand playback. |
| `kms` | Key Management Service (KMS) | Security | Key management for DRM encryption and data‑at‑rest protection — Manages cryptographic keys used by VOD DRM and secures sensitive educational content to meet privacy regulations. |
| `cos` | Cloud Object Storage (COS) | Storage | Object storage for PDFs, avatars, raw video files and other static assets — Highly durable, scalable storage for unstructured media and documents required by the platform. |
| `tke` | Tencent Kubernetes Engine (TKE) | Compute / Containers | Managed Kubernetes platform for containerized student portal, scheduling, and payment services — Runs microservices with autoscaling, high availability, and minimal operational overhead, replacing self‑hosted infrastructure. |
| `mysql` | TencentDB for MySQL | Database | Managed MySQL database for student profiles, orders, and transactional data — Provides a reliable, HA relational database with automated backups and read replicas. |
| `clb` | Cloud Load Balancer (CLB) | Networking | Cloud Load Balancer for high‑availability traffic distribution to TKE services — Distributes incoming requests across Kubernetes nodes, ensuring resilience during peak traffic periods. |
| `vpc` | Virtual Private Cloud (VPC) | Networking | Virtual Private Cloud for network isolation and secure inter‑service communication — Creates a private network boundary, supporting compliance and data‑residency requirements. |
| `cam` | Cloud Access Management (CAM) | Security / Governance | Cloud Access Management for fine‑grained IAM and compliance auditing — Enables role‑based access control, MFA, and audit trails to satisfy COPPA/GDPR governance. |
| `monitor` | Cloud Monitor | Observability | Cloud Monitor for real‑time metrics, latency alerts, and autoscaling triggers — Tracks performance indicators (e.g., <300 ms latency) and drives automatic scaling of services. |
| `cls` | Cloud Log Service (CLS) | Observability | Cloud Log Service for centralized logging and regulatory audit retention — Collects application and security logs, supporting incident investigation and compliance reporting. |
| `edgeone` | Tencent Cloud EdgeOne | Edge / Security & Acceleration | EdgeOne global acceleration and security layer for users on limited/bandwidth‑constrained networks — Improves connectivity and reduces latency for rural provinces while providing DDoS protection. |

### Capability Gaps (Out-of-Catalog Requests)
- None identified; all extracted requirements map to catalog capabilities.

## Architecture Diagram

```mermaid
flowchart TB
    user["Student / Teacher"]
    
    subgraph SG_EDGE["Edge / Acceleration"]
        edgeone["Tencent Cloud EdgeOne"]
    end
    
    subgraph SG_NETWORK["Networking / Edge"]
        cdn["Content Delivery Network"]
        clb["Cloud Load Balancer"]
        vpc["Virtual Private Cloud"]
    end
    
    subgraph SG_MEDIA["Media & RTC"]
        trtc["Tencent Real-Time Communication"]
        css["Cloud Streaming Services"]
        vod["Video on Demand"]
    end
    
    subgraph SG_STORAGE["Storage"]
        cos["Cloud Object Storage"]
    end
    
    subgraph SG_SECURITY["Security"]
        kms["Key Management Service"]
        cam["Cloud Access Management"]
    end
    
    subgraph SG_COMPUTE["Compute / Containers"]
        tke["Tencent Kubernetes Engine"]
    end
    
    subgraph SG_DATABASE["Database"]
        mysql["TencentDB for MySQL"]
    end
    
    subgraph SG_OBSERV["Observability"]
        monitor["Cloud Monitor"]
        cls["Cloud Log Service"]
    end
    
    user --> edgeone
    edgeone --> cdn
    cdn --> trtc
    cdn --> css
    trtc --> vod
    css --> vod
    vod --> cos
    vod --> kms
    
    edgeone --> clb
    clb --> tke
    tke --> mysql
    tke --> cos
    tke --> monitor
    tke --> cls
    
    vpc --> tke
    vpc --> mysql
    vpc --> cos
    
    cam --> edgeone
    cam --> clb
    cam --> tke
    cam --> mysql
    cam --> cos
    cam --> kms
    cam --> monitor
    cam --> cls
```

## Security & High Availability
- **Network Isolation (`vpc`):** Segment public DMZ, private application, and isolated database subnets.
- **Perimeter Defense:** Protect public endpoints against DDoS, OWASP Top 10, and automated bot traffic.
- **Identity & Encryption:** Enforce least-privilege access (`cam`) and cryptographic key management (`kms`).
- **Observability & Audit:** Centralize audit logs and real-time infrastructure alerting.

## Open Questions
- What is the expected growth rate for concurrent classrooms and viewers over the next 12‑24 months?
- Which DRM technology or vendor preferences do you have for protecting VOD content?
- Do you have specific cloud region or data residency mandates for storing student data and recordings?
- What is the retention period for recorded sessions and other media in object storage?
- Are there existing authentication/identity providers that the new video solution must integrate with?
- Do you have a target timeline or budget range for migrating from Jitsi to a managed solution?
